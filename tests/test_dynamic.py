import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.test_policy import task, state, cp, SKILL
from scheduler import schedule


def plan(**jobs):
    s = cp.migrate(state(**{k: task(status="queued", owner=k, writes=["backend/"+k], needs=deps)
                            for k, deps in jobs.items()}))
    s["main"] = "sonnet"
    return s


class Dynamic(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def accept(self, s, key):
        path = self.root/key
        path.write_text(key)
        s["tasks"][key].update(status="accepted", executor="worker", fingerprints={key:cp.digest(path)},
                                evidence=[dict(check="fixture", exit=0, artifact=key)])

    def test_dynamic_width(self):
        for width in range(1, 7):
            s = plan(**{str(i): [] for i in range(width)})
            result = schedule(s)
            self.assertEqual(len(result["ready"]), min(width,4))
            self.assertEqual(result["strategy"], "direct" if width==1 else "hybrid")
            self.assertEqual(len(result["waiting"]), max(0,width-4))
            self.assertTrue(all(t["status"]=="queued" for t in s["tasks"].values()))

    def test_concurrent_scouts(self):
        s = plan(a=[], b=[], c=[])
        s["main"]="opus"
        for t in s["tasks"].values():
            t.update(role="scout", requested="haiku", writes=[], reads=["backend"])
        self.assertEqual(len(schedule(s)["ready"]),3)
        self.assertEqual(len(schedule(s,cap=1)["ready"]),1)

    def test_contract_and_refill(self):
        s=plan(contract=[], accounts=["contract"], audit=["contract"], slow=[], test=["accounts"])
        jobs=s["tasks"]
        self.assertEqual(schedule(s)["critical_path"],["contract","accounts","test"])
        jobs["slow"].update(status="running",executor="worker")
        self.accept(s,"contract")
        self.assertEqual(set(schedule(s,root=self.root)["ready"]),{"accounts","audit"})
        self.accept(s,"accounts")
        jobs["audit"].update(status="failed",executor="worker")
        out=schedule(s,root=self.root)
        self.assertEqual(list(out["ready"]),["test"])
        self.assertIn("audit",out["blocked"])
        (self.root/"contract").write_text("new")
        with self.assertRaisesRegex(ValueError,"stale"):
            schedule(s,root=self.root)

    def test_resource_conflicts_and_priority(self):
        s=plan(a=[], b=[], c=[], d=["b"], e=["b"])
        jobs=s["tasks"]
        jobs["b"]["reads"]=["backend/a/shared"]
        self.assertEqual(set(schedule(s)["ready"]),{"b","c"})
        jobs["b"].update(status="reserved",executor="worker")
        self.assertEqual(set(schedule(s)["ready"]),{"c"})
        jobs["b"].update(status="blocked",executor="worker")
        self.assertEqual(set(schedule(s)["blocked"]),{"b","d","e"})

    def test_nested_and_cycles(self):
        s=plan(a=[], b=[])
        s["tasks"]["a"]["needs"]=["b"]
        s["tasks"]["b"]["needs"]=["a"]
        with self.assertRaises(ValueError):
            schedule(s)
        s=plan(a=[], b=[])
        s["tasks"]["a"].update(status="running",executor="worker")
        s["tasks"]["b"]["parent"]="a"
        self.assertFalse(schedule(s)["ready"])
        s["profile"]="expanded"
        self.assertEqual(schedule(s)["strategy"],"hierarchical")

    def test_migration_cli(self):
        old=state(x=task(attempts={"repair:logic":2}))
        source=self.root/"old"
        cp.save(source,old)
        dest=self.root/"new"
        cmd=[sys.executable,"-B",str(SKILL/"scripts/checkpoint.py"),"migrate",str(source),
             "--output",str(dest)]
        subprocess.run(cmd,check=True)
        self.assertEqual(cp.load(source),old)
        self.assertEqual(cp.load(dest)["tasks"]["x"]["attempts"],{"repair:logic":2})
        self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

    def test_live_reservations_and_capacity_downgrade(self):
        s = plan(a=[], b=[], c=[], d=[], e=[])
        initial = schedule(s)
        for key, patch in initial["ready"].items():
            s["tasks"][key].update(patch)
        self.assertEqual(cp.validate(s), 7)
        self.assertEqual(schedule(s)["remaining_by_tier"], {"engineering":0, "lightweight":7})
        self.assertFalse(schedule(s, cap=1)["ready"])
        self.accept(s, "b")
        self.assertEqual(set(schedule(s,root=self.root)["ready"]), {"e"})

    def test_revised_contract(self):
        s=plan(api=[], client=["api"], tests=["client"], reports=[])
        for key in ["api","client","reports"]:
            self.accept(s,key)
        s["tasks"]["tests"].update(status="running",executor="worker")
        changed=cp.invalidate(s,["api"])
        self.assertEqual(changed["tasks"]["client"]["status"],"stale")
        self.assertEqual(changed["tasks"]["tests"]["status"],"stopping")
        self.assertEqual(changed["tasks"]["reports"]["status"],"accepted")
        self.assertEqual(cp.validate(changed,root=self.root),9)
        self.assertEqual(s["tasks"]["api"]["status"],"accepted")

    def test_weighted_path_and_scope_change(self):
        s=plan(db=[], api=["db"], auth=[], billing=[])
        s["tasks"]["auth"]["weight"]=5
        self.assertEqual(list(schedule(s, cap=0)["ready"]),["auth"])
        s["tasks"]["auth"].update(status="running",executor="main")
        s["tasks"]["db"]["writes"]=["backend/auth"]
        self.assertEqual(list(schedule(s)["ready"]),["billing"])

    def test_no_reassignment_before_stop(self):
        s=plan(db=[])
        s["tasks"]["db"].update(executor="worker",status="running")
        other=plan(db=[])
        other["tasks"]["db"].update(executor="worker",status="running",owner="new")
        with self.assertRaises(ValueError):
            cp.validate(other,previous=s)

    def test_returned_writer_holds_output(self):
        s=plan(db=[], read=[])
        s["tasks"]["db"].update(executor="worker",status="returned")
        s["tasks"]["read"]["reads"]=["backend/db"]
        self.assertFalse(schedule(s)["ready"])

    def test_gemini_role_and_identity(self):
        s=plan(api=[], lookup=[])
        s["main"]="neon"
        model="gemini-4-hydrogen-low"
        s["tasks"]["lookup"].update(executor="worker",role="scout",requested=model,
                                    writes=[],reads=["lib"],effort="low")
        self.assertIn("lookup",schedule(s)["blocked"])
        out=schedule(s,approved=[model])
        self.assertEqual(out["strategy"],"hybrid")
        self.assertEqual(out["ready"]["api"]["requested"],"neon")
        self.assertEqual(out["ready"]["lookup"]["requested"],model)
        s["tasks"]["lookup"].update(status="returned")
        with self.assertRaises(ValueError):
            cp.validate(s,approved=[model])
        s["tasks"]["lookup"].update(observed=model)
        cp.validate(s,approved=[model])

    def test_main_only_and_flexible(self):
        s=plan(a=[], b=[])
        s["tasks"]["b"]["executor"]="main"
        out=schedule(s)
        self.assertEqual(set(out["ready"]),{"a","b"})
        self.assertEqual(out["ready"]["b"]["executor"],"main")

    def test_unavailable_worker_blocks_only_dependents(self):
        s=plan(a=[],b=["a"],c=["b"],d=[])
        s["main"]="neon"
        s["tasks"]["a"].update(executor="worker",requested="missing")
        out=schedule(s)
        self.assertEqual(set(out["blocked"]),{"a","b","c"})
        self.assertEqual(out["critical_path"],["d"])
        self.assertEqual(list(out["ready"]),["d"])

    def test_five_workers_expanded(self):
        s=plan(**{str(i):[] for i in range(5)})
        s.update(profile="expanded",main="opus")
        self.assertEqual(len(schedule(s)["ready"]),5)
        self.assertEqual(len(schedule(s,cap=2)["ready"]),2)

    def test_one_transaction(self):
        s=plan(auth=[],billing=[],ledger=[])
        for t in s["tasks"].values():
            t["writes"].append("resources/transaction")
        out=schedule(s)
        self.assertEqual(len(out["ready"]),1)
        self.assertEqual(out["strategy"],"direct")

    def test_installed_cli_event_loop(self):
        import json
        import shutil
        skill = self.root/"skill"
        shutil.copytree(SKILL, skill)
        session = self.root/"session"
        s = plan(contract=[], reports=[], permissions=["contract"], audit=["contract"],
                 endpoint=["permissions"], integration=["endpoint","audit","reports"])
        for expected in [{"contract","reports"}, {"permissions","audit"}, {"endpoint"}]:
            cp.save(session,s,root=self.root)
            run=subprocess.run([sys.executable,str(skill/"scripts/scheduler.py"),str(session),
                                "--root",str(self.root)],capture_output=True,text=True,check=True)
            updates=json.loads(run.stdout)["ready"]
            self.assertEqual(set(updates),expected)
            for key, patch in updates.items():
                s["tasks"][key].update(patch)
            cp.save(session,s,root=self.root)
            for key in updates:
                s["tasks"][key]["status"]="running"
            cp.save(session,s,root=self.root)
            for key in expected & {"contract","permissions"}:
                path=self.root/key
                path.write_text(key)
                s["tasks"][key].update(status="accepted",fingerprints={key:cp.digest(path)},
                    evidence=[dict(check="fixture",exit=0,artifact=key)])
        self.assertEqual(s["tasks"]["reports"]["status"],"running")
        self.assertEqual(s["tasks"]["audit"]["status"],"running")
        self.assertFalse(list(skill.rglob("*.pyc")))

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1]/"skills"/"agentic-engineering"
sys.path.insert(0, str(SKILL/"scripts"))
import checkpoint as cp


def task(**changes):
    return dict(dict(status="running", parent=None, needs=[], owner="a", reads=[],
                     writes=["src"], role="builder", requested="sonnet", observed=None,
                     attempts={}, effects=[], evidence=[], fingerprints={}), **changes)


def state(**tasks):
    return dict(main="opus", profile="standard", tasks=tasks)


class Policy(unittest.TestCase):
    def test_matrix(self):
        for main in ["opus","sonnet","codex","unknown"]:
            for profile, maximum in [("lean",1),("standard",3),("expanded",7)]:
                s = dict(state(), main=main, profile=profile)
                self.assertEqual(cp.validate(s), maximum)
                s["tasks"]["x"] = task()
                if main in ("unknown","codex"):
                    with self.assertRaises(ValueError):
                        cp.validate(s)
                else:
                    self.assertEqual(cp.validate(s), maximum-1)
        s = dict(state(x=task(requested="local")),main="codex")
        self.assertEqual(cp.validate(s, approved=["local"]), 2)

    def test_identity(self):
        for bad in ("opus","fable","inherit","auto"):
            for key in ("requested","observed"):
                with self.assertRaises(ValueError):
                    cp.validate(state(x=task(**{key:bad})))

    def test_shared(self):
        s = state(x=task(), y=task(owner="b",status="reserved",writes=["src/file"]))
        with self.assertRaises(ValueError):
            cp.validate(s)
        s["tasks"]["y"].update(writes=["tests"],parent="x")
        with self.assertRaises(ValueError):
            cp.validate(s)
        s.update(profile="expanded")
        self.assertEqual(cp.validate(s), 5)
        s["tasks"].update({str(i):task(status="reserved",owner=str(i),writes=[]) for i in range(6)})
        with self.assertRaises(ValueError):
            cp.validate(s)

    def test_resume(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/"session"
            s=state(x=task(attempts={"repair:a":2}))
            cp.save(p,s)
            self.assertEqual(p.stat().st_mode & 0o777,0o600)
            for attempts in [{},{"repair:a":3},{"repair:a":2,"repair:b":2},{"transient:x":3},{"search:x":4}]:
                s["tasks"]["x"]["attempts"]=attempts
                with self.assertRaises(ValueError):
                    cp.save(p,s)
            self.assertEqual(cp.load(p)["tasks"]["x"]["attempts"],{"repair:a":2})

    def test_evidence(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/"input"
            p.write_text("old")
            t=task(status="accepted")
            s=state(x=t)
            with self.assertRaises(ValueError):
                cp.validate(s,root=p.parent)
            t.update(evidence=[dict(check="parser",exit=0,artifact="result")],
                     fingerprints={"input":cp.digest(p)})
            cp.validate(s,root=p.parent)
            p.write_text("changed")
            with self.assertRaises(ValueError):
                cp.validate(s,root=p.parent)
            t.update(status="running", effects=["create-repo"])
            with self.assertRaises(ValueError):
                cp.validate(s)

class Recovery(unittest.TestCase):
    def test_historical_mismatch_cannot_pass(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/"x"
            p.write_text("x")
            t=task(status="accepted",observed="opus",fingerprints={"x":cp.digest(p)},
                   evidence=[dict(check="x",exit=0,artifact="r")])
            with self.assertRaises(ValueError):
                cp.validate(state(x=t),root=p.parent)

    def test_queued_cycles(self):
        with self.assertRaises(ValueError):
            cp.validate(state(x=task(status="queued",parent="x")))

    def test_unresolved_effect(self):
        old=state(x=task(status="stopping",effects=["create"]))
        self.assertEqual(cp.validate(old),2)
        with self.assertRaises(ValueError):
            cp.validate(state(x=task(status="running")),previous=old)

    def test_chain(self):
        s = state(a=task(), b=task(parent="a",owner="b",writes=["b"]),
                  c=task(parent="b",owner="c",writes=["c"]))
        s.update(profile="expanded")
        self.assertEqual(cp.validate(s),4)
        s["tasks"]["d"]=task(parent="c",owner="d",writes=[])
        with self.assertRaises(ValueError):
            cp.validate(s)

    def test_unfinished(self):
        for status in ("failed","returned","blocked","stale","canceled","queued"):
            with self.assertRaises(ValueError):
                cp.validate(state(x=task(status=status),y=task(needs=["x"])))

    def test_read_write(self):
        with self.assertRaises(ValueError):
            cp.validate(state(x=task(),y=task(role="scout",requested="haiku",owner="b",
                                              writes=[],reads=["SRC/a"])))

    def test_blocked_payload(self):
        for field,value in [("requested",{"prompt":"private"}),("observed",["private"]),
                            ("writes",["../escape"])]:
            with self.assertRaises(ValueError):
                cp.validate(state(x=task(status="blocked",**{field:value})))

    def test_returned_read_only(self):
        for role in ("scout","verifier"):
            with self.assertRaises(ValueError):
                cp.validate(state(x=task(status="returned",role=role,requested=cp.MODELS[role])))

    def test_effect_duplicate(self):
        with self.assertRaises(ValueError):
            cp.validate(state(x=task(status="stopping",effects=["create"]),
                              y=task(owner="b",writes=[],status="stopping",effects=["create"])))

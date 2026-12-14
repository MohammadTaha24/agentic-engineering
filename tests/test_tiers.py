import unittest

from tests.test_dynamic import plan, schedule, cp


def team(engineers, scouts, profile="standard"):
    s = plan(**{f"e{i}":[] for i in range(engineers)}, **{f"s{i}":[] for i in range(scouts)})
    s.update(profile=profile,main="opus")
    for k,t in s["tasks"].items():
        t.update(executor="worker")
        if k.startswith("s"):
            t.update(role="scout",requested="haiku",reads=["src"],writes=[])
    return s


class Tiers(unittest.TestCase):
    def test_limits(self):
        for profile, engineers, light, total in (("lean",1,2,2),("standard",3,7,10),("expanded",5,20,25)):
            for e,l,count in ((30,0,engineers),(0,30,light),(8,22,total)):
                s=team(e,l,profile)
                out=schedule(s)
                self.assertEqual(len(out["ready"]),count)
                for k,patch in out["ready"].items():
                    s["tasks"][k].update(patch)
                self.assertEqual(cp.validate(s),total-count)
                self.assertFalse(schedule(s)["ready"])

    def test_main_excluded(self):
        s=team(4,7)
        s["main"]="sonnet"
        s["tasks"]["e0"]["executor"]="auto"
        self.assertEqual(len(schedule(s)["ready"]),11)

    def test_reservation_and_release(self):
        s=team(4,8)
        for k,patch in schedule(s)["ready"].items():
            s["tasks"][k].update(patch)
        s["tasks"]["e0"]["status"]="stopping"
        s["tasks"]["s0"]["status"]="canceled"
        self.assertEqual(list(schedule(s)["ready"]),["s7"])
        self.assertFalse(schedule(s,cap=5)["ready"])
        s["tasks"]["e3"]["status"]="reserved"
        with self.assertRaisesRegex(ValueError,"engineering capacity"):
            cp.validate(s)

    def test_nested(self):
        s=team(2,1)
        s["tasks"]["e0"]["status"]="running"
        for k in ("e1","s0"):
            s["tasks"][k]["parent"]="e0"
        self.assertEqual(list(schedule(s)["ready"]),["s0"])
        s["profile"]="expanded"
        self.assertEqual(len(schedule(s)["ready"]),2)

    def test_budget(self):
        s=team(2,3)
        s["tasks"]["e0"]["effort"]="high"
        self.assertEqual(set(schedule(s,budget=5)["ready"]),{"e0","s0"})
        self.assertEqual(len(schedule(s,budget=0)["ready"]),0)

    def test_promotion(self):
        s=team(0,1)
        t=s["tasks"]["s0"]
        t.update(status="blocked", attempts={"search:code":1})
        updated=cp.promote(s,"s0","debugger","sonnet")
        self.assertEqual(updated["tasks"]["s0"]["attempts"],t["attempts"])
        self.assertIn("s0",schedule(updated)["ready"])
        t["status"]="running"
        with self.assertRaises(ValueError):
            cp.promote(s,"s0","builder","sonnet")

    def test_aging(self):
        s=team(1,1)
        self.assertEqual(schedule(s,cap=1)["aging"],{"s0":1})
        s["tasks"]["s0"]["age"]=3
        self.assertEqual(list(schedule(s,cap=1)["ready"]),["s0"])

    def test_equivalent_teams(self):
        for main,engineer,small in [("codex","gpt-6.1-terra","gpt-6-luna"),
                                    ("neon","gemini-4-neon-medium","gemini-4-hydrogen-low")]:
            s=team(4,8)
            s["main"]=main
            for key,t in s["tasks"].items():
                t["requested"]=engineer if key.startswith("e") else small
            out=schedule(s,approved=[engineer,small])
            self.assertEqual(len(out["ready"]),10)
            self.assertEqual(out["used_weight"],16)
            self.assertEqual(set(out["waiting"]),{"e3","s7"})
            self.assertFalse(cp.providers.allowed(main,"builder",small,[small]))

    def test_independent_tier_capacity(self):
        s=team(3,0)
        for t in s["tasks"].values():
            t["status"]="running"
        self.assertEqual(schedule(s)["remaining_by_tier"],{"engineering":0,"lightweight":7})

    def test_main_rebalances_before_launch(self):
        s=team(4,7)
        s["main"]="sonnet"
        for t in s["tasks"].values():
            t.update(executor="auto")
        s["tasks"]["s0"]["weight"]=10
        out=schedule(s)
        self.assertEqual(len(out["ready"]),11)
        for k, patch in out["ready"].items():
            s["tasks"][k].update(patch)
        self.assertEqual(cp.validate(s),0)

    def test_installer_matches_profile(self):
        import install
        for profile, (total, depth) in cp.PROFILES.items():
            env=install.LIMIT_PROFILES[profile]
            self.assertEqual(int(env["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"]),total)
            self.assertEqual(int(env["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"]),depth)

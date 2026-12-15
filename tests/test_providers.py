import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"skills/agentic-engineering/scripts"
sys.path.insert(0,str(SCRIPTS))
import providers
import compatibility


class Providers(unittest.TestCase):
    def test_role_routing(self):
        for role in providers.ROLES:
            self.assertTrue(providers.allowed("opus",role,providers.MODELS[role]))
            gemini="gemini-4-hydrogen" if role in ("scout","mechanic") else "gemini-4-neon"
            self.assertTrue(providers.allowed("neon",role,gemini+"-medium",[gemini+"-medium"]))
            self.assertFalse(providers.allowed("unknown",role,gemini))
            self.assertFalse(providers.allowed("neon",role,gemini+"-medium",[]))
            self.assertFalse(providers.allowed("neon",role,"gemini-4-carbon-medium",["gemini-4-carbon-medium"]))
        self.assertTrue(providers.allowed("codex","builder","codex-model",["codex-model"]))
        self.assertFalse(providers.allowed("codex","builder","premium",[]))
        self.assertFalse(providers.allowed("codex","builder","opus-model",["opus-model"]))
        self.assertFalse(providers.allowed("hydrogen","builder","gemini-4-neon-medium",["gemini-4-neon-medium"]))
        self.assertTrue(providers.allowed("hydrogen","mechanic","gemini-4-hydrogen-low",["gemini-4-hydrogen-low"]))
        self.assertTrue(providers.can_execute("neon","builder"))
        self.assertFalse(providers.can_execute("opus","builder"))
        self.assertTrue(providers.can_execute("hydrogen","mechanic"))
        self.assertFalse(providers.can_execute("hydrogen","builder"))

    def test_observed_identity_mismatch(self):
        self.assertEqual(providers.identity_matches("gemini-4-neon-medium","gemini-4-neon-high","medium","high"),(False,"model mismatch"))
        self.assertEqual(providers.identity_matches("gemini-4-neon-medium","gemini-4-neon-medium","medium",None),(False,"effort mismatch or unavailable"))
        self.assertEqual(providers.identity_matches("sonnet","sonnet"),(True,"matched"))

    def test_execution_tier_registry(self):
        self.assertEqual(providers.tier("sonnet", "sonnet"), "engineering")
        self.assertEqual(providers.tier("neon", "gemini-4-neon-medium"), "engineering")
        self.assertEqual(providers.tier("hydrogen", "gemini-4-hydrogen-low"), "lightweight")
        self.assertEqual(providers.tier("codex", "gpt-6.1-terra"), "engineering")
        self.assertEqual(providers.tier("codex", "gpt-6-luna"), "lightweight")
        self.assertEqual(providers.tier("codex", "gpt-5.6-luna"), "lightweight")
        self.assertEqual(providers.tier("codex", "account-approved-future-model"), "engineering")
        self.assertEqual(providers.tier("codex", "gpt-6-luna-high"), "engineering")
        self.assertIsNone(providers.tier("unknown", "sonnet"))

    def test_aliases_and_efforts(self):
        self.assertEqual(providers.normalize("gemini","Neon"),"gemini-4-neon")
        self.assertEqual(providers.normalize("gemini","hydrogen"),"gemini-4-hydrogen")
        self.assertEqual(providers.normalize("gemini","gemini-4-carbon"),None)
        self.assertEqual(providers.EFFORTS["Extra High"],"xhigh")

    def test_registry(self):
        data=compatibility.audit()
        self.assertEqual(set(data),{"claude","codex","gemini"})
        self.assertEqual(len(data["gemini"]["models"]),2)
        result=compatibility.compatibility(["gemini-4-neon","gemini-4-carbon"],data)
        self.assertEqual(result["known"],["gemini-4-neon"])
        self.assertEqual(result["unregistered"],["gemini-4-carbon"])

    def test_invalid_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"x.json"
            p.write_text(json.dumps({"source":"https://x","verified":"2026-12-14","models":[
                {"id":"same","aliases":[],"roles":[],"efforts":[],"delegation":False,"eligibility":[],"alternatives":[],"deprecated":False},
                {"id":"same","aliases":[],"roles":[],"efforts":[],"delegation":False,"eligibility":[],"alternatives":[],"deprecated":False}]}))
            with self.assertRaises(ValueError): compatibility.audit(tmp)

    def test_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("claude.json","codex.json"):
                (Path(tmp)/name).write_text((compatibility.ROOT/name).read_text())
            compatibility.audit(compatibility.ROOT)
            text=(compatibility.ROOT/"gemini.json").read_text()
            (Path(tmp)/"gemini.json").write_text(text)
            compatibility.audit(tmp)
            (Path(tmp)/"gemini.json").write_text(text.replace('"tier": "lightweight"','"tier": "lightweight",\n      "tier": "lightweight"',1))
            with self.assertRaises(ValueError): compatibility.audit(tmp)

    @patch("compatibility.subprocess.run")
    def test_discovery_read_only(self,run):
        run.return_value.stdout="gemini-4-neon-high\tNeon\nfuture-model\tFuture\n"
        found=compatibility.installed_models("agy")
        self.assertEqual(found,["gemini-4-neon-high","future-model"])
        run.assert_called_once_with(["agy","models"],capture_output=True,text=True,check=True,timeout=20)


if __name__=="__main__": unittest.main()

class Safety(unittest.TestCase):
    def test_role_restrictions(self):
        self.assertFalse(providers.allowed("sonnet","builder","haiku"))
        self.assertIsNone(providers.normalize("gemini","gemini-4-neon-unreleased"))
        self.assertFalse(providers.allowed("codex","builder","gemini-4-neon-high",["gemini-4-neon-high"]))

    def test_discovery_scope(self):
        report=compatibility.compatibility(["gemini-4-neon-medium","future-model"])
        self.assertNotIn("sonnet",report["unavailable_registered"])
        self.assertIn("future-model",report["unregistered"])
        self.assertEqual(compatibility.compatibility(None)["unavailable_registered"],None)

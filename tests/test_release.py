import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import install

ROOT=Path(__file__).resolve().parents[1]


class Release(unittest.TestCase):
    def test_links_and_package(self):
        skill=install.SOURCE
        for md in ROOT.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)",md.read_text()):
                if link.startswith(("https:","http:","#")):
                    continue
                target=(md.parent/link.split("#")[0]).resolve()
                self.assertTrue(target.is_file(),(md,link))
                if md.is_relative_to(skill):
                    self.assertTrue(target.is_relative_to(skill))
        router=(skill/"SKILL.md").read_text()
        self.assertLess(len(router.split()),800)
        for ref in (skill/"references").glob("*.md"):
            self.assertIn("references/"+ref.name,router)
        self.assertIn("$agentic-engineering",(skill/"agents/openai.yaml").read_text())
        self.assertEqual(len(re.findall(r"^\| \d+ \|",(ROOT/"benchmarks/README.md").read_text(),re.M)),49)
        self.assertFalse(any("third_party" in str(p) for p in install.manifest(skill)))
        self.assertTrue((ROOT/"LICENSE").read_text().startswith("MIT License"))

    def test_personal(self):
        with tempfile.TemporaryDirectory() as folder:
            for host, base in (("claude",".claude"),("codex",".agents"),("gemini",".agents")):
                cmd=[sys.executable,"-B",str(ROOT/"install.py"),"--personal","--host",host]
                env=dict(os.environ,HOME=folder,USERPROFILE=folder)
                dest=Path(folder)/base/"skills"/install.SOURCE.name
                for flags, exists in [([],False),(["--apply"],True),(["--uninstall"],True),
                                      (["--uninstall","--apply"],False)]:
                    subprocess.run(cmd+flags,env=env,capture_output=True,check=True)
                    self.assertEqual(dest.exists(),exists)
                    if exists:
                        self.assertEqual(install.manifest(dest),install.manifest(install.SOURCE))

    def test_tampered_source(self):
        with tempfile.TemporaryDirectory() as folder:
            bad=install.manifest(install.SOURCE)
            bad[Path("SKILL.md")]+=b"tampered"
            with patch.object(install,"manifest",return_value=bad), self.assertRaises(ValueError):
                install.install(Path(folder),"codex",True)
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_checkpoint_example(self):
        path=install.SOURCE/"references/recovery.md"
        snippet=path.read_text().split("```json\n")[1].split("```")[0]
        with tempfile.TemporaryDirectory() as folder:
            for action in ("save","check"):
                cmd=[sys.executable,"-B",str(install.SOURCE/"scripts/checkpoint.py"),action,folder+"/session"]
                output=subprocess.run(cmd,input=snippet,capture_output=True,text=True,check=True)
                self.assertIn("slots: 2",output.stdout)

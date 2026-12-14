"""Exercise Git release updates against a disposable, offline repository."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import install


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root/"upstream"
        self.repo.mkdir()
        self.git("init", "-q")
        self.source = self.repo/"skills"/install.SOURCE.name
        self.source.mkdir(parents=True)
        (self.source/"SKILL.md").write_text("demo")
        self.release("2.0.0")
        with patch.object(install, "SOURCE", self.source):
            install.install(self.root, "codex", True)
        self.target = self.root/".agents/skills"/install.SOURCE.name
        self.remote = patch.object(install, "UPSTREAM", self.repo.as_uri())
        self.remote.start()
        self.addCleanup(self.remote.stop)

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgSign=false", "-c", "tag.gpgSign=false", *args],
                       cwd=self.repo, check=True, capture_output=True)

    def release(self, version, corrupt=False):
        (self.source/"VERSION").write_text(version)
        sums = install.hashes(install.manifest(self.source))
        (self.repo/"package.json.sha256").write_text(json.dumps({} if corrupt else sums))
        self.git("add", ".")
        self.git("commit","-qm",version)
        self.git("tag","v"+version)

    def test_preview_apply_and_rollback(self):
        self.release("2.9.0")
        self.release("2.10.0")
        self.release("3.0.0-beta")
        install.install(self.root,"codex",action="update")
        self.assertEqual((self.target/"VERSION").read_text(),"2.0.0")
        for _ in range(2):
            install.install(self.root,"codex",True,action="update")
            self.assertEqual((self.target/"VERSION").read_text(),"2.10.0")
        install.install(self.root,"codex",True,action="rollback")
        self.assertEqual((self.target/"VERSION").read_text(),"2.0.0")

    def test_corrupt_release(self):
        self.release("2.1.0",corrupt=True)
        with self.assertRaises(ValueError):
            install.install(self.root,"codex",True,action="update")
        self.assertEqual((self.target/"VERSION").read_text(),"2.0.0")

    def test_local_edits(self):
        (self.target/"SKILL.md").write_text("private")
        with self.assertRaises(ValueError):
            install.install(self.root,"codex",True,action="update")
        self.assertEqual((self.target/"SKILL.md").read_text(),"private")

    def test_pinned_release(self):
        self.release("2.1.0")
        self.release("2.2.0")
        self.release("3.0.0-beta")
        with patch.object(install, "UPSTREAM", self.repo.as_uri()):
            install.install(self.root, "codex", True, action="update", version="2.1.0")
        self.assertEqual((self.target/"VERSION").read_text(), "2.1.0")

    def test_download_standalone_preview_and_apply(self):
        project = self.root/"fresh"
        project.mkdir()
        self.release("2.1.0")
        with patch.object(install, "UPSTREAM", self.repo.as_uri()):
            install.install(project,"gemini",action="download",version="2.1.0")
            target = project/".agents/skills"/install.SOURCE.name
            self.assertFalse(target.exists())
            install.install(project,"gemini",True,action="download",version="2.1.0")
            self.assertEqual((target/"VERSION").read_text(), "2.1.0")


class LimitProfiles(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.source = self.project/"skill"
        self.source.mkdir()
        (self.source/"SKILL.md").write_text("v1")
        self.patch = patch.object(install,"SOURCE",self.source)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.base = self.project/".claude"

    def apply(self, profile=None, action="install"):
        return install.install(self.project,"claude",True,action=action,
                               limits_profile=profile)

    @patch("install.preflight")
    def test_owned_profile_update_and_rollback(self, preflight):
        self.apply("lean")
        settings=self.base/"settings.json"
        self.assertEqual(json.loads(settings.read_text())["env"], {
            "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"1",
            "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"2"})
        self.apply("expanded","upgrade")
        self.assertEqual(json.loads(settings.read_text())["env"], {
            "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"3",
            "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"25"})
        self.apply(action="rollback")
        self.assertEqual(json.loads(settings.read_text())["env"], {
            "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"1",
            "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"2"})

    @patch("install.preflight")
    def test_unowned_conflicts_preserved(self, preflight):
        self.base.mkdir()
        settings=self.base/"settings.json"
        original={"env": {
            "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"9",
            "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"8",
            "OTHER":"keep"}}
        settings.write_text(json.dumps(original))
        self.apply("standard")
        self.assertEqual(json.loads(settings.read_text()), original)
        receipt=json.loads((self.base/".agentic-engineering.json").read_text())
        self.assertEqual(receipt["limits"], [])

    @patch("install.preflight")
    def test_legacy_limits_and_user_change(self, preflight):
        self.apply("lean")
        settings=self.base/"settings.json"
        values=json.loads(settings.read_text())
        values["env"]["USER_KEY"]="keep"
        settings.write_text(json.dumps(values))
        install.install(self.project,"claude",True,limits=True,action="upgrade")
        after=json.loads(settings.read_text())
        self.assertEqual(after["env"]["USER_KEY"], "keep")
        after["env"]["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"]="99"
        settings.write_text(json.dumps(after))
        with self.assertRaises(ValueError):
            self.apply("expanded","upgrade")

    @patch("install.preflight")
    def test_rollback_preserves_new_user_setting(self, preflight):
        self.apply("standard")
        self.apply(action="uninstall")
        settings=self.base/"settings.json"
        original={"env":{"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"4"}}
        settings.write_text(json.dumps(original))
        with self.assertRaises(ValueError):
            self.apply(action="rollback")
        self.assertEqual(json.loads(settings.read_text()),original)

    @patch("install.preflight")
    def test_profile_on_current_release(self, preflight):
        (self.source/"VERSION").write_text("2.1.0")
        self.apply("lean")
        with patch.object(install,"latest_release",return_value=install.manifest(self.source)):
            self.apply("standard","update")
        settings=json.loads((self.base/"settings.json").read_text())
        self.assertEqual(settings["env"],install.LIMIT_PROFILES["standard"])

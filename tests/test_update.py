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

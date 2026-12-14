from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import install


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/"agentic-engineering"
        self.src.mkdir()
        self.file = self.src/"SKILL.md"
        self.file.write_text("v1")
        self.base = self.root/".claude"
        self.target = self.base/"skills"/self.src.name/"SKILL.md"
        source = patch.object(install,"SOURCE",self.src)
        source.start()
        self.addCleanup(source.stop)

    def run_install(self, **kwargs):
        install.install(self.root, "claude", True, **kwargs)

    def test_upgrade_rollback_uninstall(self):
        self.run_install()
        self.file.write_text("v2")
        with self.assertRaises(ValueError):
            self.run_install()
        self.run_install(action="upgrade")
        self.assertEqual(self.target.read_text(),"v2")
        self.run_install(action="rollback")
        self.assertEqual(self.target.read_text(),"v1")
        self.run_install(action="uninstall")
        self.assertFalse(self.target.exists())
        self.run_install(action="rollback")
        self.assertEqual(self.target.read_text(),"v1")

    def test_protection(self):
        self.run_install()
        self.target.write_text("user")
        for action in ("upgrade","uninstall","rollback"):
            with self.assertRaises(ValueError):
                self.run_install(action=action)
        self.assertEqual(self.target.read_text(),"user")

    @patch("install.subprocess.run")
    def test_limits(self,run):
        run.return_value.stdout="2.1.219"
        self.base.mkdir()
        settings = self.base/"settings.json"
        original={"env":{"CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH":"3"},"hooks":{}}
        settings.write_text(json.dumps(original))
        self.run_install(limits=True)
        self.run_install(action="uninstall")
        self.assertEqual(json.loads(settings.read_text()),original)

    def test_failure(self):
        self.run_install()
        self.file.write_text("v2")
        with patch.object(install,"write_receipt",side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                self.run_install(action="upgrade")
        self.assertEqual(self.target.read_text(),"v1")

    def test_restore_settings_after_failed_install(self):
        self.base.mkdir()
        settings=self.base/"settings.json"
        settings.write_bytes(b'{"unrelated":42}')
        with patch.object(install,"preflight"), patch.object(
                install,"write_receipt",side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                self.run_install(limits=True)
        self.assertEqual(settings.read_bytes(),b'{"unrelated":42}')
        self.assertFalse(self.target.exists())

    def test_corrupt_backup(self):
        self.run_install()
        self.file.write_text("new")
        self.run_install(action="upgrade")
        receipt=self.base/".agentic-engineering.json"
        data=json.loads(receipt.read_text())
        data["backup"]["files"]["../escape"]="YQ=="
        receipt.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.run_install(action="rollback")
        self.assertEqual(self.target.read_text(),"new")

    def test_receipt_link(self):
        self.base.mkdir()
        (self.base/".agentic-engineering.json").symlink_to(self.file)
        with self.assertRaises(ValueError):
            self.run_install()
        self.assertEqual(self.file.read_text(),"v1")

    def test_unknown_receipt(self):
        self.base.mkdir()
        receipt=self.base/".agentic-engineering.json"
        receipt.write_bytes(b'{}')
        with self.assertRaises(ValueError):
            self.run_install()
        self.assertEqual(receipt.read_bytes(),b'{}')

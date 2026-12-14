"""Shared Codex/Gemini ownership and v1 receipt compatibility."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install


class SharedHostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.source = self.project / "source"
        self.source.mkdir()
        (self.source / "SKILL.md").write_text("v1")
        self.patch = patch.object(install, "SOURCE", self.source)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.target = self.project / ".agents/skills" / self.source.name

    def run_host(self, host, action="install"):
        return install.install(self.project, host, apply=True, action=action)

    def test_codex_gemini_share_one_install_and_receipt(self):
        self.run_host("codex")
        receipt = self.project / ".agents/.agentic-engineering.json"
        original = receipt.read_bytes()
        self.run_host("gemini")
        hosts = json.loads(receipt.read_text())["hosts"]
        self.assertEqual(hosts, ["codex", "gemini"])
        self.assertNotEqual(receipt.read_bytes(), original)
        self.assertEqual(install.manifest(self.target), install.manifest(self.source))
        self.run_host("gemini", "uninstall")
        self.assertTrue(self.target.exists())
        self.assertTrue(receipt.exists())
        self.assertEqual(json.loads(receipt.read_text())["hosts"], ["codex"])
        self.run_host("codex", "uninstall")
        self.assertFalse(self.target.exists())

    def test_shared_upgrade_warns_and_keeps_rollback(self):
        self.run_host("codex")
        self.run_host("gemini")
        (self.source / "SKILL.md").write_text("v2")
        with patch("builtins.print") as output:
            self.run_host("gemini", "upgrade")
        self.assertTrue(any("shared skill" in str(call) for call in output.call_args_list))
        self.assertEqual(json.loads((self.project / ".agents/.agentic-engineering.json").read_text())["hosts"],
                         ["codex", "gemini"])
        self.run_host("codex", "rollback")
        self.assertEqual((self.target / "SKILL.md").read_text(), "v1")

    def test_cross_host_upgrade_and_rollback(self):
        self.run_host("gemini")
        (self.source / "SKILL.md").write_text("v2")
        self.run_host("codex", "upgrade")
        self.assertEqual((self.target / "SKILL.md").read_text(), "v2")
        self.run_host("gemini", "rollback")
        self.assertEqual((self.target / "SKILL.md").read_text(), "v1")

    def test_v1_receipt_remains_usable(self):
        self.run_host("codex")
        receipt = self.project / ".agents/.agentic-engineering.json"
        data = json.loads(receipt.read_text())
        # V1 receipts have hashes, limits, and backup without a schema field.
        del data["hosts"]
        self.assertEqual(set(data), {"hashes", "limits", "backup"})
        receipt.write_text(json.dumps(data))
        self.run_host("gemini", "upgrade")
        migrated = json.loads(receipt.read_text())
        self.assertEqual(migrated["hosts"], ["codex", "gemini"])
        self.assertEqual(migrated["hashes"], data["hashes"])

    def test_gemini_cli_host_choice(self):
        result = __import__("subprocess").run(
            [__import__("sys").executable, str(Path(install.__file__)), "--help"],
            capture_output=True, text=True, check=True)
        self.assertIn("codex,claude,gemini", result.stdout)


if __name__ == "__main__":
    unittest.main()

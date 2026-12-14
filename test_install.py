import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.project = root / "project"
        self.project.mkdir()
        source = root / "agentic-engineering"
        source.mkdir()
        (source / "SKILL.md").write_text("sample")
        override = patch.object(install, "SOURCE", source)
        override.start()
        self.addCleanup(override.stop)

    def test_preview(self):
        install.install(self.project, "codex")
        self.assertEqual(list(self.project.iterdir()), [])

    def test_protect_changes(self):
        install.install(self.project, "codex", True)
        target = self.project / ".agents/skills/agentic-engineering/SKILL.md"
        self.assertEqual(target.read_text(), "sample")
        target.write_text("local")
        with self.assertRaises(ValueError):
            install.install(self.project, "codex", True)
        self.assertEqual(target.read_text(), "local")

    def test_symlink(self):
        (self.project / ".agents").symlink_to(self.project.parent)
        with self.assertRaises(ValueError):
            install.install(self.project, "codex", True)

    @patch("install.subprocess.run")
    def test_merge(self, run):
        run.return_value.stdout = "2.1.219 (Claude Code)"
        settings = self.project / ".claude/settings.json"
        settings.parent.mkdir()
        raw = b'{"hooks": {}, "env": {"X":"Y"}}'
        settings.write_bytes(raw)
        for _ in range(2):
            install.install(self.project, "claude", True, True)
        self.assertEqual(json.loads(settings.read_bytes()),
                         {"hooks": {}, "env": {"X": "Y", **install.LIMITS}})
        self.assertEqual([p.read_bytes() for p in settings.parent.glob("*.bak")], [raw])

    @patch("install.subprocess.run")
    def test_unsupported(self, run):
        for version in ["unknown", "2.1.216", "2.1.217", "2.1.218"]:
            run.return_value.stdout = version
            with self.assertRaises(ValueError):
                install.install(self.project, "claude", True, True)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_invalid_settings(self):
        for raw in [b"[]", b"", b'{"env":null}', b'{"env":{},"env":{}}',
                    b'{"env":{"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS":"1"}}']:
            with self.assertRaises(ValueError):
                install.merge_settings(raw)


class PackageTests(unittest.TestCase):
    def test_real_package(self):
        import re
        with tempfile.TemporaryDirectory() as folder:
            for host, base in [("codex", ".agents"), ("claude", ".claude")]:
                install.install(Path(folder), host, apply=True)
                target = Path(folder) / base / "skills" / install.SOURCE.name
                self.assertEqual(install.manifest(target), install.manifest(install.SOURCE))
                skill = (target / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(skill.startswith("---\nname: agentic-engineering\ndescription: "))
                self.assertIn("\n---\n", skill)
                links = re.findall(r"\]\((references/[^)]+)\)", skill)
                self.assertTrue(links)
                for link in links:
                    self.assertTrue((target / link).is_file(), link)

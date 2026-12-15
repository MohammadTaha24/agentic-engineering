"""Exercise Git release updates against a disposable, offline repository."""
import contextlib
import io
import json
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import install


class Fixture(unittest.TestCase):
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


class Updates(Fixture):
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
        with patch.object(install,"latest_release",return_value=dict(
                files=install.manifest(self.source),version="2.1.0",commit="a"*40,changelog=None)):
            self.apply("standard","update")
        settings=json.loads((self.base/"settings.json").read_text())
        self.assertEqual(settings["env"],install.LIMIT_PROFILES["standard"])


class Pinning(Fixture):
    def receipt(self):
        return json.loads((self.root/".agents/.agentic-engineering.json").read_text())

    def run_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = install.check(self.root, "codex")
        return code, out.getvalue()

    def test_check_states(self):
        self.assertEqual(self.run_check(), (0, "Installed v2.0.0 is current.\n"))
        self.release("2.2.0")
        self.assertEqual(self.run_check(), (10, "Installed v2.0.0, latest v2.2.0. Run --update to preview.\n"))
        self.assertEqual((self.target/"VERSION").read_text(), "2.0.0")
        self.assertFalse((self.root/".agents/.agentic-engineering.json").read_text().count("release"))

    def test_check_not_installed_and_git_failure(self):
        other = self.root/"other"
        other.mkdir()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(install.check(other, "codex"), 1)
        self.assertEqual(out.getvalue(), "Not installed\n")
        with patch.object(install, "UPSTREAM", (self.root/"missing").as_uri()), \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(install.check(self.root, "codex"), 1)
        self.assertIn("Update check failed", err.getvalue())

    def test_preview_summary_and_changelog_range(self):
        (self.repo/"CHANGELOG.md").write_text(
            "# Log\n\n## 2.2.0 - 2026-02-01\nnew thing\n\n## 2.1.0\nmiddle\n\n## 2.0.0 - 2026-01-01\nold\n")
        (self.source/"extra.md").write_text("x")
        self.release("2.1.0")
        (self.source/"SKILL.md").write_text("changed")
        (self.source/"extra.md").unlink()
        (self.source/"added.md").write_text("y")
        self.release("2.2.0")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            install.install(self.root, "codex", action="update")
        text = out.getvalue()
        self.assertIn("~ SKILL.md\n", text)
        self.assertIn("~ VERSION\n", text)
        self.assertIn("+ added.md\n", text)
        self.assertNotIn("extra.md", text)  # added then removed across the two releases
        self.assertIn("new thing", text)
        self.assertIn("middle", text)
        self.assertNotIn("\nold", text)
        self.assertEqual((self.target/"VERSION").read_text(), "2.0.0")

    def test_receipt_records_release_and_moved_tag_refused(self):
        self.release("2.1.0")
        install.install(self.root, "codex", True, action="update")
        commit = subprocess.run(["git", "rev-parse", "v2.1.0^{commit}"], cwd=self.repo, check=True,
                                capture_output=True, text=True).stdout.strip()
        rec = self.receipt()
        self.assertEqual(rec["release"], {"version": "2.1.0", "commit": commit})
        self.assertEqual(rec["seen"], {"2.1.0": commit})
        self.git("commit", "--allow-empty", "-qm", "moved")
        self.git("tag", "-f", "v2.1.0")
        before = (self.target/"VERSION").read_text()
        with self.assertRaisesRegex(ValueError, "moved"):
            install.install(self.root, "codex", True, action="update")
        self.assertEqual((self.target/"VERSION").read_text(), before)
        self.assertEqual(self.receipt(), rec)

    def test_rollback_drops_release_keeps_seen(self):
        self.release("2.1.0")
        install.install(self.root, "codex", True, action="update")
        install.install(self.root, "codex", True, action="rollback")
        rec = self.receipt()
        self.assertNotIn("release", rec)
        self.assertIn("2.1.0", rec["seen"])

    def test_old_and_bad_receipts(self):
        path = self.root/".agents/.agentic-engineering.json"
        rec = json.loads(path.read_text())
        self.assertNotIn("release", rec)
        install.install(self.root, "codex", action="upgrade")  # old shape still loads
        for bad in ({"release": {"version": "2.0.0"}}, {"release": {"version": "2.0.0", "commit": "zz"}},
                    {"seen": {"2.0.0": "short"}}, {"release": []}, {"extra": 1}):
            path.write_text(json.dumps({**rec, **bad}))
            with self.assertRaisesRegex(ValueError, "Unrecognized receipt"):
                install.install(self.root, "codex", action="upgrade")
        path.write_text(json.dumps({**rec, "release": {"version": "2.0.0", "commit": "a"*40}}))
        install.install(self.root, "codex", action="upgrade")

    def test_signers_require_remote_action(self):
        with self.assertRaises(ValueError):
            install.install(self.root, "codex", action="upgrade", allowed_signers="x")


@unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen unavailable")
class Signing(Fixture):
    def test_signed_passes_unsigned_and_lightweight_fail(self):
        key = self.root/"key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        pub = key.with_suffix(".pub").read_text().split()
        signers = self.root/"allowed_signers"
        signers.write_text(f"test@example.invalid {pub[0]} {pub[1]}\n")
        self.release("2.1.0")  # lightweight tag
        with self.assertRaisesRegex(ValueError, "allowed signer"):
            install.latest_release("2.1.0", str(signers))
        self.git("tag", "-d", "v2.1.0")
        self.git("-c", "gpg.format=ssh", "-c", f"user.signingkey={key}", "tag", "-s", "-m", "r", "v2.1.0")
        self.assertEqual(install.latest_release("2.1.0", str(signers))["version"], "2.1.0")
        install.install(self.root, "codex", True, action="update", allowed_signers=str(signers))
        self.assertEqual((self.target/"VERSION").read_text(), "2.1.0")
        other = self.root/"other_signers"
        other.write_text("x@example.invalid ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl\n")
        with self.assertRaises(ValueError):
            install.latest_release("2.1.0", str(other))

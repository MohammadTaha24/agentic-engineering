"""Exercise release_check against a disposable, offline Git repository."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import release_check  # noqa: E402

REAL_ROOT = Path(release_check.ROOT)
SKILL = "skills/agentic-engineering"
EXPECTED_ZIP_NAMES = sorted([
    "LICENSE",
    "install.py",
    "package.json.sha256",
    f"{SKILL}/SKILL.md",
    f"{SKILL}/VERSION",
])
CHANGELOG_V1 = """# Changelog

## 1.0.0 - 2026-12-15

### Behavior changes

- Second release.

## 0.9.0 - 2026-01-01

- First release.
"""
CHANGELOG_V0 = "# Changelog\n\n## 0.9.0 - 2026-01-01\n\n- First release.\n"


class ReleaseCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.write(f"{SKILL}/SKILL.md", "# Agentic Engineering\n")
        self.write(f"{SKILL}/VERSION", "0.9.0\n")
        self.write("LICENSE", "Test license\n")
        self.write("CHANGELOG.md", CHANGELOG_V0)
        self.write(".gitignore", "__pycache__/\n")
        shutil.copyfile(REAL_ROOT / "install.py", self.root / "install.py")
        self.resync()
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Release 0.9.0")
        self.git("tag", "v0.9.0")
        self.write(f"{SKILL}/VERSION", "1.0.0\n")
        self.write("CHANGELOG.md", CHANGELOG_V1)
        self.resync()
        self.commit("Release 1.0.0")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
             "-c", "commit.gpgSign=false", "-c", "tag.gpgSign=false", *args],
            cwd=self.root, check=True, capture_output=True, text=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf8")

    def resync(self):
        """Regenerate package.json.sha256 from the fixture's own install.py."""
        module = release_check.load_install(self.root)
        manifest = module.hashes(module.manifest(module.SOURCE))
        self.write("package.json.sha256", json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    def failing(self):
        return {name for name, ok, _ in release_check.checks(self.root, skip_tests=True) if not ok}

    def reasons(self):
        return {name: reason for name, ok, reason in release_check.checks(self.root, skip_tests=True)}

    def run_main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = release_check.main(argv, root=self.root)
        return code, out.getvalue()

    def test_clean_fixture_passes_every_check(self):
        results = release_check.checks(self.root, skip_tests=True)
        self.assertEqual([name for name, _, _ in results],
                         ["manifest", "version", "changelog", "words", "clean", "whitespace"])
        self.assertEqual(self.failing(), set())

    def test_main_prints_next_steps_and_returns_zero(self):
        code, output = self.run_main(["--skip-tests"])
        self.assertEqual(code, 0)
        self.assertIn("ok  manifest\n", output)
        self.assertIn("skip tests\n", output)
        self.assertIn('git tag -a v1.0.0 -m "Agentic Engineering v1.0.0"\n', output)
        self.assertIn("git push origin v1.0.0\n", output)
        self.assertNotIn("gh release create", output)

    def test_stale_manifest_fails(self):
        self.write(f"{SKILL}/SKILL.md", "# Edited without refreshing the manifest\n")
        self.commit("Edit skill")
        self.assertEqual(self.failing(), {"manifest"})

    def test_version_not_above_latest_tag_fails(self):
        self.write(f"{SKILL}/VERSION", "0.9.0\n")
        self.write("CHANGELOG.md", CHANGELOG_V0)
        self.resync()
        self.commit("Version not bumped")
        self.assertEqual(self.failing(), {"version"})
        self.assertIn("v0.9.0", self.reasons()["version"])

    def test_missing_changelog_heading_fails(self):
        self.write("CHANGELOG.md", CHANGELOG_V0)
        self.resync()
        self.commit("Changelog missing 1.0.0")
        self.assertEqual(self.failing(), {"changelog"})

    def test_word_limit_is_strictly_under_800(self):
        self.write(f"{SKILL}/SKILL.md", " ".join(["word"] * 799) + "\n")
        self.resync()
        self.commit("799 words")
        self.assertEqual(self.failing(), set())
        self.write(f"{SKILL}/SKILL.md", " ".join(["word"] * 800) + "\n")
        self.resync()
        self.commit("800 words")
        self.assertEqual(self.failing(), {"words"})

    def test_dirty_tree_fails_but_ds_store_is_ignored(self):
        self.write("scratch.txt", "not committed\n")
        self.assertEqual(self.failing(), {"clean"})
        (self.root / "scratch.txt").unlink()
        self.write("nested/.DS_Store", "finder\n")
        self.assertEqual(self.failing(), set())

    def test_build_writes_exact_zip_entries(self):
        out = self.tmp / "out"
        release_check.build(self.root, "1.0.0", out)
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ["NOTES.md", "SHA256SUMS", "agentic-engineering-1.0.0.zip", "install.py"])
        with zipfile.ZipFile(out / "agentic-engineering-1.0.0.zip") as archive:
            self.assertEqual(archive.namelist(), EXPECTED_ZIP_NAMES)
            for info in archive.infolist():
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)
            self.assertEqual(archive.read(f"{SKILL}/SKILL.md"),
                             (self.root / SKILL / "SKILL.md").read_bytes())

    def test_build_is_byte_identical_across_runs(self):
        first, second = self.tmp / "first", self.tmp / "second"
        release_check.build(self.root, "1.0.0", first)
        release_check.build(self.root, "1.0.0", second)
        for name in ("agentic-engineering-1.0.0.zip", "install.py", "SHA256SUMS", "NOTES.md"):
            self.assertEqual((first / name).read_bytes(), (second / name).read_bytes(), name)

    def test_sha256sums_lists_installer_then_zip(self):
        out = self.tmp / "out"
        release_check.build(self.root, "1.0.0", out)
        installer = (out / "install.py").read_bytes()
        archive = (out / "agentic-engineering-1.0.0.zip").read_bytes()
        expected = (f"{hashlib.sha256(installer).hexdigest()}  install.py\n"
                    f"{hashlib.sha256(archive).hexdigest()}  agentic-engineering-1.0.0.zip\n")
        self.assertEqual((out / "SHA256SUMS").read_text(encoding="utf8"), expected)
        self.assertEqual(installer, (self.root / "install.py").read_bytes())

    def test_notes_contain_only_this_version_section(self):
        out = self.tmp / "out"
        release_check.build(self.root, "1.0.0", out)
        notes = (out / "NOTES.md").read_text(encoding="utf8")
        self.assertEqual(notes, "### Behavior changes\n\n- Second release.\n")
        self.assertNotIn("First release", notes)

    def test_build_refuses_directory_inside_skills(self):
        target = self.root / SKILL / "out"
        with self.assertRaises(ValueError):
            release_check.build(self.root, "1.0.0", target)
        self.assertFalse(target.exists())

    def test_failed_checks_block_build_and_return_one(self):
        self.write("scratch.txt", "not committed\n")
        out = self.tmp / "out"
        code, output = self.run_main(["--skip-tests", "--build", str(out)])
        self.assertEqual(code, 1)
        self.assertIn("FAIL clean: uncommitted changes", output)
        self.assertFalse(out.exists())

    def test_build_flag_prints_gh_release_command(self):
        out = (self.tmp / "out").resolve()
        code, output = self.run_main(["--skip-tests", "--build", str(out)])
        self.assertEqual(code, 0)
        self.assertIn(f"gh release create v1.0.0 {out}/agentic-engineering-1.0.0.zip "
                      f"{out}/install.py {out}/SHA256SUMS "
                      f'--title "Agentic Engineering v1.0.0" --notes-file {out}/NOTES.md\n',
                      output)


if __name__ == "__main__":
    unittest.main()

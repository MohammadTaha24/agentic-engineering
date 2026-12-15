"""Exercise the SessionStart update-check hook without network or real caches."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

SPEC = importlib.util.spec_from_file_location(
    "update_check", Path(__file__).resolve().parents[1]/"integrations/claude/update_check.py")
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)


class Hook(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {"XDG_CACHE_HOME": tmp.name})
        env.start()
        self.addCleanup(env.stop)

    def call(self, run, now=1000.0, argv=("/x/install.py", "--personal")):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            hook.main(list(argv), now, run)
        return out.getvalue()

    def done(self, code, out=""):
        return MagicMock(return_value=subprocess.CompletedProcess([], code, out, ""))

    def test_one_line_when_behind_then_throttled(self):
        msg = "Installed v2.0.0, latest v2.1.0. Run --update to preview."
        run = self.done(10, msg + "\n")
        self.assertEqual(self.call(run), msg + "\n")
        self.assertEqual(self.call(run, 2000.0), msg + "\n")  # cached message, no new check
        self.assertEqual(run.call_count, 1)
        self.call(run, 1000.0 + 86401)
        self.assertEqual(run.call_count, 2)
        self.assertIn("--check", run.call_args[0][0])

    def test_silent_when_current_or_error(self):
        self.assertEqual(self.call(self.done(0, "Installed v2.0.0 is current.\n")), "")
        self.assertEqual(self.call(self.done(1, "x"), 1000.0 + 86401), "")
        boom = MagicMock(side_effect=subprocess.TimeoutExpired("git", 15))
        self.assertEqual(self.call(boom, 1000.0 + 3 * 86401), "")
        self.assertEqual(self.call(self.done(10, "m\n"), 1000.0 + 3 * 86401 + 5), "")  # failure is cached too

    def test_corrupt_cache_and_bad_argv(self):
        cache = Path(os.environ["XDG_CACHE_HOME"])/"agentic-engineering"
        cache.mkdir()
        (cache/"update-check.json").write_text("[1")
        run = self.done(10, "m\n")
        self.assertEqual(self.call(run), "m\n")
        self.assertEqual(self.call(run, argv=["only"]), "")


if __name__ == "__main__":
    unittest.main()

import unittest
from unittest.mock import patch
from integrations.gemini.bridge import request

MODEL = "gemini-4-neon-medium"
FLAGS = dict(execute=True,share=True,quota=True)


class Bridge(unittest.TestCase):
    @patch("subprocess.run")
    def test_opt_in(self, run):
        for flag in FLAGS:
            with self.assertRaises(ValueError):
                request(MODEL, "builder", "input", **{**FLAGS, flag:False})
        with self.assertRaises(ValueError):
            request(MODEL, "mechanic", "input", **FLAGS)
        run.assert_not_called()

    @patch("subprocess.run")
    @patch("compatibility.installed_models", return_value=[MODEL])
    def test_isolated(self, listing, run):
        run.return_value.stdout='{"event":"result","result":{"status":"SUCCESS","response":"ok"}}'
        self.assertEqual(request(MODEL,"builder","private example",**FLAGS),"ok")
        cmd=run.call_args.args[0]
        self.assertIn("plan",cmd)
        self.assertNotIn("private example"," ".join(cmd))
        self.assertIn("private example",run.call_args.kwargs["input"])
        self.assertEqual(run.call_args.kwargs["cwd"],listing.call_args.kwargs["cwd"])
        listing.return_value=[]
        with self.assertRaises(ValueError):
            request(MODEL,"builder","input",**FLAGS)
        run.assert_called_once()

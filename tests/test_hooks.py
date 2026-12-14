import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/"integrations"/"claude"/"advice.py"


class Hooks(unittest.TestCase):
    def hook(self, **data):
        run=subprocess.run([sys.executable,str(SCRIPT)],capture_output=True,text=True,
                           input=json.dumps(data),check=True)
        self.assertNotIn("secret",run.stdout+run.stderr)
        return json.loads(run.stdout)

    def test_activation(self):
        for prompt in ("Write a poem","Plan a vacation","Translate this sentence"):
            self.assertEqual(self.hook(hook_event_name="UserPromptSubmit",prompt=prompt),{})
        for prompt in ("Debug this parser","Review the diff","$agentic-engineering fix secret"):
            self.assertIn("hookSpecificOutput",self.hook(hook_event_name="UserPromptSubmit",prompt=prompt))

    def test_identity(self):
        for value, expected in [("claude-opus-4-6","pause"),("claude-sonnet-4-6","sonnet"),
                                ("secret","unknown"),(None,"unknown")]:
            event=self.hook(hook_event_name="PostToolUse",tool_name="Agent",
                            tool_input={"model":"sonnet","prompt":"secret"},
                            tool_response={"resolvedModel":value,"content":"secret"})
            self.assertIn(expected,event["hookSpecificOutput"]["additionalContext"])

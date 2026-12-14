"""Opt-in single-turn Antigravity advice from explicitly supplied text only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"skills/agentic-engineering/scripts"))
import compatibility
import providers


def request(model, role, text, *, share=False, quota=False, execute=False):
    if not (share and quota and execute):
        raise ValueError("requires explicit execution, context and Google quota approval")
    if not text.strip() or len(text) > 16000:
        raise ValueError("provide 1 to 16000 characters of reviewed text")
    if not providers.allowed("neon", role, model, [model]):
        raise ValueError("model and role are not registered together")
    with tempfile.TemporaryDirectory() as folder:
        if model not in compatibility.installed_models(cwd=folder):
            raise ValueError("requested model unavailable")
        prompt = ("Use only the supplied text. No tools, external actions or delegation. "
                  "Return analysis or a proposed patch for local review.\n" + text)
        payload = json.dumps({"event":"user","message":{"content":prompt}}) + "\n"
        run = subprocess.run(["agy","--model",model,"--mode","plan","--sandbox",
                              "--input-format","stream-json","--output-format","stream-json"],
                             input=payload, text=True, capture_output=True, cwd=folder,
                             check=True, timeout=180)
    events = [json.loads(line) for line in run.stdout.splitlines() if line.strip()]
    results = [e["result"] for e in events if e.get("event") == "result"]
    if len(results) != 1 or results[0].get("status") != "SUCCESS" or not results[0].get("response"):
        raise ValueError("missing or unsuccessful result")
    return results[0]["response"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--role", required=True, choices=sorted(providers.ROLES))
    for flag in ("execute","share","quota"):
        parser.add_argument("--"+flag, action="store_true", required=True)
    try:
        args = parser.parse_args()
        print(request(text=sys.stdin.read(16001), **vars(args)))
    except (ValueError, TypeError, KeyError, AttributeError, OSError, subprocess.SubprocessError):
        parser.error("Bridge declined or incomplete. Inspect permissions, model and side effects before retry.")

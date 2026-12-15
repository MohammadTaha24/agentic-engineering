"""Claude SessionStart hook: print one line when a newer stable release exists.

Usage: python3 -I /ABS/update_check.py /ABS/install.py --personal|--project PATH
Runs install.py --check as a `-I` subprocess (no import side effects, hard timeout),
at most once per 24h. Never updates, never fails the session.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

DAY = 86400


def main(argv, now=None, run=subprocess.run):
    try:
        installer, scope = argv[0], argv[1:]
        if scope[:1] not in (["--personal"], ["--project"]) or len(scope) != (1 if scope[0] == "--personal" else 2):
            return
        root = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
        cache = Path(root) / "agentic-engineering" / "update-check.json"
        key, now = json.dumps([installer, scope]), time.time() if now is None else now
        try:
            data = json.loads(cache.read_text())
            data = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            data = {}
        entry = data.get(key)
        if not (isinstance(entry, dict) and isinstance(entry.get("at"), (int, float))
                and 0 <= now - entry["at"] < DAY):
            message = ""  # failures and timeouts are cached too, so offline sessions are not slowed
            try:
                done = run([sys.executable, "-I", installer, "--host", "claude", *scope, "--check"],
                           capture_output=True, text=True, timeout=15)
                if done.returncode == 10 and done.stdout.strip():
                    message = done.stdout.strip().splitlines()[0]
            except Exception:
                pass
            entry = data[key] = {"at": now, "message": message}
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(data))
        if isinstance(entry.get("message"), str) and entry["message"]:
            print(entry["message"][:300])
    except BaseException:
        pass


if __name__ == "__main__":
    main(sys.argv[1:])
    sys.exit(0)

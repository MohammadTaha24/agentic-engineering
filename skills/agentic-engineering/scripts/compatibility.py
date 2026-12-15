"""Read-only model registry audit and local Antigravity capability discovery."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1] / "models"


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON keys in registry")
    return obj


def audit(root=ROOT):
    root = Path(root)
    providers = {}
    ids = set()
    for path in sorted(root.glob("*.json")):
        if path.name == "registry.schema.json":
            continue
        data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=_unique)
        if data.get("version") != 2 or data.get("provider") != path.stem or not data.get("models"):
            raise ValueError("invalid registry version or provider")
        if not isinstance(data.get("source"), str) or not data["source"].startswith("https://"):
            raise ValueError("registry source must be HTTPS")
        if not re.fullmatch(r"20\d\d-\d\d-\d\d", data.get("verified", "")):
            raise ValueError("registry needs verification date")
        for model in data.get("models", []):
            required = {"id", "aliases", "roles", "efforts", "delegation", "eligibility", "alternatives", "deprecated", "main", "execution", "tier"}
            if set(model) != required or model["id"] in ids:
                raise ValueError("invalid or duplicate model")
            if not all(isinstance(model[k], list) for k in ("aliases", "roles", "efforts", "eligibility", "alternatives")):
                raise ValueError("model attributes must be lists")
            if (model["execution"] not in ("all", "none", "mechanical")
                    or model["tier"] not in ("engineering", "lightweight")
                    or any(type(model[k]) is not bool for k in ("deprecated", "delegation"))
                    or not set(model["roles"]) <= {"scout","mechanic","builder","debugger","verifier"}):
                raise ValueError("invalid model controls")
            ids.add(model["id"])
        providers[path.stem] = data
    if set(providers) != {"claude", "codex", "gemini"}:
        raise ValueError("expected claude, codex and gemini registries")
    return providers


def installed_models(command="agy", *, cwd=None):
    """Inspect local CLI output only. No prompts are sent and no state is changed."""
    result = subprocess.run([command, "models"], capture_output=True, text=True, check=True, timeout=20,
                            **({"cwd": cwd} if cwd else {}))
    return [line.split("\t", 1)[0].strip() for line in result.stdout.splitlines()
            if line.strip() and "\t" in line]


def compatibility(models, registry=None):
    registry = registry or audit()
    entries = registry["gemini"]["models"]
    variants = {m["id"] + "-" + e for m in entries for e in m["efforts"]}
    known = variants | {m["id"] for m in entries}
    observed = set(models or [])
    return {"available": models,
            "known": sorted(observed & known),
            "unregistered": sorted(observed - known),
            "unavailable_registered": sorted(variants - observed) if models is not None else None,
            "deprecated": [m["id"] for m in entries if m["deprecated"]],
            "capabilities": {name: next((m["roles"] for m in entries if not m["deprecated"]
                and (name == m["id"] or name in {m["id"]+"-"+e for e in m["efforts"]})),
                "unknown; review required") for name in sorted(observed)}}


def capabilities(command="agy", tools=None):
    result = subprocess.run([command, "--help"], capture_output=True, text=True,
                            check=True, timeout=10)
    help_text = result.stdout + result.stderr
    return {"agent_listing": bool(re.search(r"(?m)^\s*agents\s", help_text)),
            "model_selector": "--model" in help_text,
            "stream_input": "--input-format" in help_text and "stream-json" in help_text,
            "native_subagent": None if tools is None else "invoke_subagent" in tools}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", action="store_true", help="query agy models and CLI controls")
    parser.add_argument("--host-tool", action="append", help="observed host tool name, repeat for the current session")
    parser.add_argument("--command", default="agy")
    args = parser.parse_args()
    registry = audit()
    try:
        found = installed_models(args.command) if args.models else None
        if args.models and not found:
            parser.error("No recognizable model listing. Availability unknown")
        controls = capabilities(args.command, args.host_tool) if args.models else None
    except (OSError, subprocess.SubprocessError) as exc:
        parser.error(f"Availability unknown: {exc}")
    print(json.dumps({"registry": registry, "cli": controls,
                      "compatibility": compatibility(found, registry)}, indent=2))

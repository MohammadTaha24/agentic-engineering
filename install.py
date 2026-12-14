"""Preview or install Agentic Engineering in one project. Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent / "skills" / "agentic-engineering"
LIMITS = {
    "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "3",
    "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "7",
}


def preflight():
    version = subprocess.run(
        ["claude", "--version"], capture_output=True, text=True, timeout=10, check=True
    ).stdout.strip()
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)\b", version)
    if not match or tuple(map(int, match.groups())) < (2, 1, 219):
        raise ValueError("Limits require Claude Code 2.1.219+ for consistent nesting")
    print(f"Detected {version}. Verify effective limits in a fresh session.")


def manifest(root):
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f"Expected a real directory at {root}")
    files = {}
    for item in root.rglob("*"):
        if item.is_symlink() or not (item.is_file() or item.is_dir()):
            raise ValueError(f"Unsupported entry at {item}")
        if item.is_file():
            files[item.relative_to(root)] = item.read_bytes()
    return files


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys in Claude settings")
    return obj


def merge_settings(raw):
    data = {} if raw is None else json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(data, dict) or not isinstance(data.setdefault("env", {}), dict):
        raise ValueError("Claude settings and env must be JSON objects")
    env = data["env"]
    for key, value in LIMITS.items():
        if key in env and env[key] != value:
            raise ValueError(f"Conflicting {key}. Reconcile manually before using --limits")
    if LIMITS.keys() <= env.keys():
        return raw
    env.update(LIMITS)
    return (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()


def write_settings(path, original, updated):
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        pending = Path(stage) / "settings.json"
        pending.touch(mode=0o600)
        pending.write_bytes(updated)
        if original is None:
            os.link(pending, path)
            return
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix="settings.json.", suffix=".bak", delete=False
        ) as backup:
            backup.write(original)
            print(f"Backup saved at {backup.name}")
        if path.is_symlink() or path.read_bytes() != original:
            raise ValueError("Claude settings changed during installation")
        pending.replace(path)


def install(project, host, apply=False, limits=False):
    if not project.is_dir():
        raise ValueError("Select an existing project directory")
    if limits and host != "claude":
        raise ValueError("--limits requires --host claude")
    base = project.resolve() / {"claude": ".claude", "codex": ".agents"}[host]
    target = base / "skills" / SOURCE.name
    settings = base / "settings.json"
    for path in (base, target.parent, target):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Expected a non-symlink directory at {path}")
    files = manifest(SOURCE)
    if not files.get(Path("SKILL.md")):
        raise ValueError("Missing or empty source SKILL.md")
    exists = target.exists()
    if exists and manifest(target) != files:
        raise ValueError(f"Existing skill differs at {target}. Move it aside first")
    if limits:
        preflight()
        if settings.is_symlink() or (settings.exists() and not settings.is_file()):
            raise ValueError("Expected a regular settings file")
        raw = settings.read_bytes() if settings.exists() else None
        merged = merge_settings(raw)
        if raw != merged:
            print(f"Merge {LIMITS} into {settings} (back up existing file)")
    print("Already installed" if exists else "Install", target)
    if not apply:
        print("Preview only. Pass --apply to write changes.")
        return
    if not exists:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as stage:
            staged = Path(stage) / SOURCE.name
            shutil.copytree(SOURCE, staged, symlinks=True)
            if manifest(staged) != files:
                raise ValueError("Source changed during installation")
            staged.rename(target)
    if limits and raw != merged:
        write_settings(settings, raw, merged)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--host", choices=["codex", "claude"], required=True)
    parser.add_argument("--apply", action="store_true", help="Write changes")
    parser.add_argument("--limits", action="store_true", help="Set Claude depth 3 and concurrency 7")
    try:
        install(**vars(parser.parse_args()))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))

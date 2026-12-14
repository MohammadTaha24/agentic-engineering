"""Preview, install or update Agentic Engineering. Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import re
import base64
import hashlib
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


PACKAGE = SOURCE


def hashes(files):
    return {p.as_posix(): hashlib.sha256(data).hexdigest() for p, data in files.items()}


def write_receipt(path, original, data):
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        pending = Path(stage)/"receipt"
        pending.touch(mode=0o600)
        pending.write_text(json.dumps(data, sort_keys=True), encoding="utf8")
        if original is None:
            os.link(pending, path)
        else:
            if path.is_symlink() or path.read_bytes() != original:
                raise ValueError("Receipt changed during operation")
            pending.replace(path)


def regular(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Expected regular file at {path}")
    return path.read_bytes() if path.exists() else None


def restore(backup):
    files = {}
    for name, blob in backup["files"].items():
        p = Path(name)
        if p.is_absolute() or p.drive or ".." in p.parts or p.as_posix() != name:
            raise ValueError("Unsafe backup entry")
        files[p] = base64.b64decode(blob, validate=True)
    if hashes(files) != backup["hashes"] or not files.get(Path("SKILL.md")):
        raise ValueError("Invalid backup")
    return files


UPSTREAM = "https://github.com/MohammadTaha24/agentic-engineering.git"


def version_tuple(version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Invalid release version")
    return tuple(map(int, version.split(".")))


def latest_release():
    """Read only regular skill blobs from a stable tag. Never run remote code."""
    with tempfile.TemporaryDirectory() as folder:
        env = {k:v for k,v in os.environ.items() if k not in
               ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")}
        env["GIT_TERMINAL_PROMPT"] = "0"

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=folder, env=env, timeout=90)

        git("init", "--bare", "--quiet")
        refs = git("ls-remote", "--tags", "--refs", UPSTREAM, "refs/tags/v*").decode()
        tags = re.findall(r"^([0-9a-f]+)\s+refs/tags/v([0-9]+\.[0-9]+\.[0-9]+)$", refs, re.M)
        if not tags:
            raise ValueError("No stable release found")
        oid, version = max(tags, key=lambda pair: version_tuple(pair[1]))
        ref = "refs/tags/v" + version
        git("fetch", "--quiet", "--depth=1", "--no-tags", UPSTREAM, ref+":"+ref)
        if git("rev-parse", ref).decode().strip() != oid:
            raise ValueError("Release tag changed during download")
        commit = git("rev-parse", ref+"^{commit}").decode().strip()
        prefix = "skills/agentic-engineering/"
        files = {}
        for entry in git("ls-tree", "-rz", commit, "--", prefix).split(b"\0"):
            if not entry:
                continue
            header, name = entry.decode().split("\t", 1)
            mode, kind, blob = header.split()
            relative = name[len(prefix):]
            if (mode not in ("100644", "100755") or kind != "blob" or not name.startswith(prefix)
                    or any(part in ("", ".", "..") or not re.fullmatch(r"[a-zA-Z0-9_.-]+", part)
                           for part in relative.split("/"))):
                raise ValueError("Unsafe entry in release")
            files[Path(relative)] = git("cat-file", "blob", blob)
        expected = json.loads(git("show", commit+":package.json.sha256"), object_pairs_hook=unique_object)
        if (hashes(files) != expected or not files.get(Path("SKILL.md"))
                or files.get(Path("VERSION"), b"").decode().strip() != version):
            raise ValueError("Release integrity or version mismatch")
        print(f"Latest stable release v{version} ({commit})")
        return files


def install(project, host, apply=False, limits=False, action="install"):
    if not project.is_dir():
        raise ValueError("Select an existing project directory")
    if limits and (host != "claude" or action not in ("install","upgrade")):
        raise ValueError("--limits requires Claude install or upgrade")
    # Gemini and Codex consume the shared Agent Skills location. Keep one
    # receipt there so switching hosts never creates a shadowing duplicate.
    base = project.resolve() / {"claude": ".claude", "codex": ".agents",
                                "gemini": ".agents"}[host]
    target = base / "skills" / SOURCE.name
    settings = base / "settings.json"
    receipt = base / ".agentic-engineering.json"
    for path in (base, target.parent, target):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Expected a non-symlink directory at {path}")
    source = manifest(SOURCE) if action in ("install", "upgrade") else {}
    if action in ("install", "upgrade") and not source.get(Path("SKILL.md")):
        raise ValueError("Missing or empty source SKILL.md")
    if source and SOURCE == PACKAGE and hashes(source) != json.loads(
            Path(__file__).with_name("package.json.sha256").read_text()):
        raise ValueError("Source integrity check failed")
    original = regular(receipt)
    record = json.loads(original, object_pairs_hook=unique_object) if original is not None else {}
    if original is not None and (not isinstance(record, dict)
            or set(record) not in ({"hashes", "limits", "backup"},
                                   {"hashes", "limits", "backup", "hosts"})
            or not isinstance(record["hashes"], dict)
            or not isinstance(record["limits"], list)
            or ("hosts" in record and (not isinstance(record["hosts"], list)
                or any(h not in ("codex", "claude", "gemini") for h in record["hosts"])
                or len(set(record["hosts"])) != len(record["hosts"])) )):
        raise ValueError("Unrecognized receipt. Preserve it for manual review")
    old = manifest(target) if target.exists() else {}
    if record:
        if record["hashes"] != hashes(old) or bool(old) != target.exists():
            raise ValueError("Installed files changed. Preserve and reconcile local changes first")
    elif target.exists() and old != source:
        raise ValueError("Refusing to replace unmanaged skill")
    if action != "install" and not record:
        raise ValueError("Missing receipt. Install an identical version first")
    if action == "install" and old and old != source:
        raise ValueError("Use --upgrade for a managed installation")
    if action in ("upgrade","update","uninstall") and not old:
        raise ValueError("No installed skill")
    if action == "update":
        source = latest_release()
        current = old.get(Path("VERSION"), b"1.0.0").decode().strip()
        latest = source[Path("VERSION")].decode().strip()
        print(f"Installed v{current}")
        if old == source:
            print("Already up to date")
            return
        if version_tuple(current) >= version_tuple(latest):
            raise ValueError("Refusing downgrade or same-version replacement")
        action = "upgrade"
    backup = record.get("backup")
    owned = set(record.get("limits", []))
    # Receipts written before v2 had no consumer list. A managed .agents
    # install therefore belongs to Codex until another host registers.
    hosts = set(record.get("hosts", ["claude" if host == "claude" else "codex"]
                           if record else []))
    if action == "uninstall":
        hosts.discard(host)
    else:
        hosts.add(host)
    desired = set(owned)
    files = source
    if action == "uninstall":
        # Keep the shared payload while any registered host still consumes it.
        files = old if hosts else {}
        desired = set() if host == "claude" else set(owned)
    elif action == "rollback":
        if not backup:
            raise ValueError("No previous installation")
        files, desired = restore(backup), set(backup["limits"])
        hosts.add(host)
    if not (owned | desired) <= LIMITS.keys() or ((owned or desired) and host != "claude"):
        raise ValueError("Invalid settings ownership")
    raw = merged = None
    if limits or owned or desired:
        raw = regular(settings)
        obj = {} if raw is None else json.loads(raw, object_pairs_hook=unique_object)
        env = obj.get("env", {})
        if any(env.get(k) != LIMITS[k] for k in owned):
            raise ValueError("Owned settings changed. Reconcile manually")
        merged = raw
        if limits or desired - owned:
            preflight()
            merged = merge_settings(raw)
            desired = owned | (LIMITS.keys() - env.keys())
        elif owned - desired:
            for key in owned - desired:
                del env[key]
            merged = json.dumps(obj, indent=2, allow_nan=False).encode()
    if old and (old != files or desired != owned):
        backup = dict(hashes=hashes(old), limits=sorted(owned),
                      files={k.as_posix():base64.b64encode(v).decode() for k,v in old.items()})
    new = dict(hashes=hashes(files), limits=sorted(desired), backup=backup,
               hosts=sorted(hosts))
    if action == "upgrade" and len(hosts) > 1 and old != files:
        print("Warning: this upgrade changes the shared skill used by " +
              ", ".join(sorted(hosts)))
    print(action, target, "receipt and one backup:", receipt)
    if raw != merged:
        print("Update Claude limits and back up existing settings:", settings)
    if not apply:
        print("Preview only. Pass --apply to write changes.")
        return
    if new == record and old == files and raw == merged:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        staged, prior = Path(folder)/"new", Path(folder)/"old"
        if files:
            staged.mkdir()
            for name, data in files.items():
                path = staged/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            if manifest(staged) != files:
                raise ValueError("Staging failed")
        changed_settings = False
        installed = False
        try:
            if old:
                if manifest(target) != old:
                    raise ValueError("Target changed during operation")
                target.rename(prior)
            if files:
                if target.exists() or target.is_symlink():
                    raise ValueError("Target appeared during operation")
                staged.rename(target)
                installed = True
            if raw != merged:
                write_settings(settings, raw, merged)
                changed_settings = True
            write_receipt(receipt, original, new)
        except BaseException:
            if installed:
                target.rename(staged)
            if prior.exists():
                prior.rename(target)
            if changed_settings and regular(settings) == merged:
                if raw is None:
                    settings.unlink()
                else:
                    write_settings(settings, merged, raw)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--project", type=Path)
    where.add_argument("--personal", action="store_true")
    operations = parser.add_mutually_exclusive_group()
    for op in ("upgrade","update","rollback","uninstall"):
        operations.add_argument("--"+op, action="store_const", const=op, dest="action")
    parser.set_defaults(action="install")
    parser.add_argument("--host", choices=["codex","claude","gemini"], required=True)
    parser.add_argument("--apply", action="store_true", help="Write changes")
    parser.add_argument("--limits", action="store_true", help="Set Claude depth 3 and concurrency 7")
    args = parser.parse_args()
    try:
        install(Path.home() if args.personal else args.project, args.host,
                args.apply, args.limits, args.action)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        parser.error(str(error))

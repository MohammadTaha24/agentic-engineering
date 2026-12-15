"""Preview, install or update Agentic Engineering. Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import re
import base64
import hashlib
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent / "skills" / "agentic-engineering"
LIMITS = {
    "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "3",
    "CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "7",
}
LIMIT_PROFILES = {
    "lean": {"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "2",
             "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "1"},
    "standard": {"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "10",
                 "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "2"},
    "expanded": {"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS": "25",
                  "CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH": "3"},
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


def merge_settings(raw, values=None, owned_values=None):
    strict_legacy = values is None and owned_values is None
    values = LIMITS if values is None else values
    owned_values = {} if owned_values is None else owned_values
    data = {} if raw is None else json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(data, dict) or not isinstance(data.setdefault("env", {}), dict):
        raise ValueError("Claude settings and env must be JSON objects")
    env = data["env"]
    if strict_legacy:
        for key, value in values.items():
            if key in env and env[key] != value:
                raise ValueError(f"Conflicting {key}. Reconcile manually before using --limits")
    for key, value in values.items():
        if key in owned_values and env.get(key) != owned_values[key]:
            raise ValueError(f"Conflicting {key}. Reconcile manually before using --limits")
    changed = False
    for key, value in values.items():
        if key in owned_values or key not in env:
            if env.get(key) != value:
                env[key] = value
                changed = True
    if not changed:
        return raw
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


def git_env():
    env = {k:v for k,v in os.environ.items() if k not in
           ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def release_tags(pattern="refs/tags/v*", cwd=None):
    """List (oid, X.Y.Z) for stable tags with ls-remote only. No fetch."""
    refs = subprocess.check_output(["git", "ls-remote", "--tags", "--refs", UPSTREAM, pattern],
                                   cwd=cwd, env=git_env(), timeout=90).decode()
    return re.findall(r"^([0-9a-f]+)\s+refs/tags/v([0-9]+\.[0-9]+\.[0-9]+)$", refs, re.M)


def latest_release(version=None, allowed_signers=None):
    """Read only regular skill blobs from a stable tag. Never run remote code."""
    if version is not None:
        version_tuple(version)
    if allowed_signers and not Path(allowed_signers).is_file():
        raise ValueError("--allowed-signers file not found")
    with tempfile.TemporaryDirectory() as folder:
        env = git_env()

        def git(*args, **kw):
            return subprocess.check_output(["git", *args], cwd=folder, env=env, timeout=90, **kw)

        git("init", "--bare", "--quiet")
        tags = release_tags("refs/tags/v" + version if version else "refs/tags/v*", folder)
        if not tags:
            raise ValueError("No matching stable release found")
        oid, version = max(tags, key=lambda pair: version_tuple(pair[1]))
        ref = "refs/tags/v" + version
        git("fetch", "--quiet", "--depth=1", "--no-tags", UPSTREAM, ref+":"+ref)
        if git("rev-parse", ref).decode().strip() != oid:
            raise ValueError("Release tag changed during download")
        if allowed_signers:
            try:  # the ref keeps the annotated tag object, so verify-tag sees the signature
                git("-c", "gpg.format=ssh", "-c", "gpg.ssh.allowedSignersFile=" + str(Path(allowed_signers).resolve()),
                    "verify-tag", ref)
            except subprocess.CalledProcessError:
                raise ValueError(f"Release tag v{version} is not signed by an allowed signer")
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
        try:
            changelog = git("show", commit+":CHANGELOG.md", stderr=subprocess.DEVNULL).decode(errors="replace")
        except subprocess.CalledProcessError:
            changelog = None
        print(f"Latest stable release v{version} ({commit})")
        return dict(files=files, version=version, commit=commit, changelog=changelog)


def base_dir(project, host):
    # Gemini and Codex consume the shared Agent Skills location.
    return project.resolve() / {"claude": ".claude", "codex": ".agents", "gemini": ".agents"}[host]


def check(project, host):
    """Read-only. Returns 0 current, 10 update available, 1 error."""
    try:
        target = base_dir(project, host) / "skills" / SOURCE.name
        if target.is_symlink() or not target.is_dir():
            print("Not installed")
            return 1
        vfile = target / "VERSION"
        current = vfile.read_text().strip() if vfile.is_file() and not vfile.is_symlink() else "1.0.0"
        tags = release_tags()
        if not tags:
            raise ValueError("No stable release found")
        latest = max((v for _, v in tags), key=version_tuple)
        if version_tuple(latest) > version_tuple(current):
            print(f"Installed v{current}, latest v{latest}. Run --update to preview.")
            return 10
        print(f"Installed v{current} is current.")
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Update check failed: {error}", file=sys.stderr)
        return 1


def show_changes(old, new, changelog):
    rows = sorted([(p.as_posix(), "+" if p not in old else "~") for p in new if old.get(p) != new[p]]
                  + [(p.as_posix(), "-") for p in old if p not in new])
    for name, mark in rows[:50]:
        print(mark, name)
    if len(rows) > 50:
        print(f"... and {len(rows) - 50} more files")
    try:
        low = version_tuple(old.get(Path("VERSION"), b"1.0.0").decode().strip())
        high = version_tuple(new[Path("VERSION")].decode().strip())
    except (KeyError, ValueError):
        return
    lines, keep = [], False
    for line in (changelog or "").splitlines():
        if line.startswith("## "):
            m = re.fullmatch(r"## ([0-9]+\.[0-9]+\.[0-9]+)(?: - .*)?\s*", line)
            keep = bool(m) and low < version_tuple(m[1]) <= high
        if keep:
            lines.append(re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", line))  # data only, no terminal escapes
    if lines:
        print("Changelog:")
        print("\n".join(lines[:120]))
        if len(lines) > 120:
            print(f"... and {len(lines) - 120} more lines")


def local_changelog():
    path = Path(__file__).resolve().parent / "CHANGELOG.md"
    try:
        return path.read_text(errors="replace") if path.is_file() else None
    except OSError:
        return None


def is_pin(version, commit):
    return (isinstance(version, str) and isinstance(commit, str)
            and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) is not None
            and re.fullmatch(r"[0-9a-f]{40}", commit) is not None)


def valid_pins(record):
    rel, seen = record.get("release", {}), record.get("seen", {})
    return ((not rel or (isinstance(rel, dict) and set(rel) == {"version", "commit"}
                         and is_pin(rel["version"], rel["commit"])))
            and ("release" not in record or bool(rel))
            and isinstance(seen, dict) and all(is_pin(v, c) for v, c in seen.items()))


def install(project, host, apply=False, limits=False, action="install", version=None,
            limits_profile=None, allowed_signers=None):
    if not project.is_dir():
        raise ValueError("Select an existing project directory")
    if (limits or limits_profile) and (host != "claude" or action not in ("install","upgrade","download","update")):
        raise ValueError("Claude limit settings require install, upgrade, download or update")
    if limits and limits_profile:
        raise ValueError("Choose --limits or --limits-profile, not both")
    # Keep one receipt in the shared location so switching hosts never creates a shadowing duplicate.
    base = base_dir(project, host)
    target = base / "skills" / SOURCE.name
    settings = base / "settings.json"
    receipt = base / ".agentic-engineering.json"
    for path in (base, target.parent, target):
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"Expected a non-symlink directory at {path}")
    remote_source = action in ("download", "update")
    source = manifest(SOURCE) if action in ("install", "upgrade") else {}
    if allowed_signers and not remote_source:
        raise ValueError("--allowed-signers requires --download or --update")
    rel = None
    if remote_source:
        rel = latest_release(version, allowed_signers)
        source = rel["files"]
        if action == "download":
            action = "install"
    if action in ("install", "upgrade") and not source.get(Path("SKILL.md")):
        raise ValueError("Missing or empty source SKILL.md")
    if source and not remote_source and SOURCE == PACKAGE and hashes(source) != json.loads(
            Path(__file__).with_name("package.json.sha256").read_text()):
        raise ValueError("Source integrity check failed")
    original = regular(receipt)
    record = json.loads(original, object_pairs_hook=unique_object) if original is not None else {}
    if original is not None and (not isinstance(record, dict)
            or not {"hashes", "limits", "backup"} <= set(record) <= {"hashes", "limits", "backup", "hosts",
                                                                     "limit_values", "release", "seen"}
            or ("limit_values" in record and "hosts" not in record)
            or not valid_pins(record)
            or not isinstance(record["hashes"], dict)
            or not isinstance(record["limits"], list)
            or ("hosts" in record and (not isinstance(record["hosts"], list)
                or any(h not in ("codex", "claude", "gemini") for h in record["hosts"])
                or len(set(record["hosts"])) != len(record["hosts"])) )):
        raise ValueError("Unrecognized receipt. Preserve it for manual review")
    seen = dict(record.get("seen", {}))
    if rel and seen.get(rel["version"], rel["commit"]) != rel["commit"]:
        raise ValueError(f"Release tag v{rel['version']} moved: first seen at {seen[rel['version']]}, "
                         f"now {rel['commit']}. Verify upstream before trusting it")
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
        current = old.get(Path("VERSION"), b"1.0.0").decode().strip()
        latest = source[Path("VERSION")].decode().strip()
        print(f"Installed v{current}")
        if old == source:
            print("Already up to date")
            if not (limits or limits_profile):
                return
        elif version_tuple(current) >= version_tuple(latest):
            raise ValueError("Refusing downgrade or same-version replacement")
        action = "upgrade"
    backup = record.get("backup")
    owned = set(record.get("limits", []))
    old_limit_values = record.get("limit_values", {k: LIMITS[k] for k in owned})
    current_limit_values = dict(old_limit_values)
    backup_limit_values = backup.get("limit_values", {k: LIMITS[k] for k in backup.get("limits", [])}) if backup else {}
    if not isinstance(old_limit_values, dict) or set(old_limit_values) != owned:
        raise ValueError("Invalid installer-owned limit values")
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
    profile_values = LIMIT_PROFILES.get(limits_profile, LIMITS if limits else {})
    if limits_profile and limits_profile not in LIMIT_PROFILES:
        raise ValueError("Unknown Claude limits profile")
    if not (owned | desired) <= LIMITS.keys() or ((owned or desired or limits_profile or limits) and host != "claude"):
        raise ValueError("Invalid settings ownership")
    raw = merged = None
    if limits or limits_profile or owned or desired:
        raw = regular(settings)
        obj = {} if raw is None else json.loads(raw, object_pairs_hook=unique_object)
        env = obj.setdefault("env", {})
        if not isinstance(env, dict):
            raise ValueError("Expected env object")
        if any(env.get(k) != old_limit_values[k] for k in owned):
            raise ValueError("Owned settings changed. Reconcile manually")
        merged = raw
        if limits or limits_profile:
            preflight()
            profile_values = LIMITS if limits else profile_values
            conflicts = [key for key in profile_values if key not in owned
                         and key in env and env[key] != profile_values[key]]
            if conflicts and limits:
                raise ValueError("Conflicting unowned Claude settings")
            if conflicts:
                print("Preserving existing settings overriding requested profile:", ", ".join(conflicts))
            desired = owned | {k for k in profile_values if k not in env}
            merged = merge_settings(raw, profile_values, old_limit_values)
            new_limit_values = {k: profile_values[k] for k in desired}
        elif action in ("uninstall", "rollback"):
            if any(k in env for k in desired - owned):
                raise ValueError("Rollback would overwrite a new user setting")
            new_limit_values = {k: backup_limit_values[k] for k in desired}
            if new_limit_values != current_limit_values:
                if desired:
                    preflight()
                for key in owned - desired:
                    del env[key]
                env.update(new_limit_values)
                merged = json.dumps(obj, indent=2, allow_nan=False).encode()
        else:
            new_limit_values = dict(old_limit_values)
    else:
        new_limit_values = {}
    if old and (old != files or desired != owned or new_limit_values != current_limit_values):
        backup = dict(hashes=hashes(old), limits=sorted(owned),
                      files={k.as_posix():base64.b64encode(v).decode() for k,v in old.items()})
        if current_limit_values:
            backup["limit_values"] = current_limit_values
    new = dict(hashes=hashes(files), limits=sorted(desired), backup=backup,
               hosts=sorted(hosts))
    if new_limit_values:
        new["limit_values"] = new_limit_values
    # Only remote installs record a release. Local, rollback and uninstall drop it but keep seen pins.
    if rel:
        new["release"] = {"version": rel["version"], "commit": rel["commit"]}
        seen[rel["version"]] = rel["commit"]
    if seen:
        new["seen"] = seen
    if action == "upgrade" and len(hosts) > 1 and old != files:
        print("Warning: this upgrade changes the shared skill used by " +
              ", ".join(sorted(hosts)))
    if action == "upgrade" and old != files:
        show_changes(old, files, rel["changelog"] if rel else local_changelog())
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
    for op in ("upgrade","update","rollback","uninstall","check"):
        operations.add_argument("--"+op, action="store_const", const=op, dest="action")
    parser.set_defaults(action="install")
    parser.add_argument("--host", choices=["codex","claude","gemini"], required=True)
    parser.add_argument("--apply", action="store_true", help="Write changes")
    parser.add_argument("--limits", action="store_true", help="Set Claude depth 3 and concurrency 7")
    parser.add_argument("--limits-profile", choices=sorted(LIMIT_PROFILES),
                        help="Set installer-owned Claude limits to a named profile")
    parser.add_argument("--download", action="store_true",
                        help="Install the latest stable release instead of local files")
    parser.add_argument("--version", help="Pin --download or --update to a stable X.Y.Z release")
    parser.add_argument("--allowed-signers", help="Require --download/--update tags signed by an SSH allowed_signers file")
    args = parser.parse_args()
    try:
        if args.allowed_signers and not (args.download or args.action == "update"):
            parser.error("--allowed-signers requires --download or --update")
        if args.action == "check":
            if args.version or args.limits or args.limits_profile or args.download:
                parser.error("--check takes only --host and --project/--personal")
            sys.exit(check(Path.home() if args.personal else args.project, args.host))
        if args.download and args.action != "install":
            parser.error("--download selects install and cannot be combined with another operation")
        if args.version and not (args.download or args.action == "update"):
            parser.error("--version requires --download or --update")
        if args.download:
            args.action = "download"
        install(Path.home() if args.personal else args.project, args.host,
                args.apply, args.limits, args.action, args.version, args.limits_profile, args.allowed_signers)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        parser.error(str(error))

"""Check a release candidate and optionally build its assets. Python 3.9+.

Usage: python3 -B release_check.py [--build DIR] [--skip-tests]
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
SKILL_DIR = Path("skills", "agentic-engineering")
ROOT_FILES = ("install.py", "package.json.sha256", "LICENSE")
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
TAG_RE = re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+")


def load_install(root):
    """Load root/install.py without registering it, so each root gets its own SOURCE."""
    spec = importlib.util.spec_from_file_location("_release_install", Path(root) / "install.py")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return result


def read_version(root):
    text = (Path(root) / SKILL_DIR / "VERSION").read_text(encoding="utf8").strip()
    if not VERSION_RE.fullmatch(text):
        raise ValueError(f"VERSION {text!r} is not X.Y.Z")
    return text


def version_key(text):
    return tuple(int(part) for part in text.split("."))


def heading_pattern(version):
    return re.compile(rf"## {re.escape(version)}(?: - [0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})?[ \t]*")


def changelog_lines(root):
    return (Path(root) / "CHANGELOG.md").read_text(encoding="utf8").splitlines()


# Each check returns None when it passes, or a reason string when it fails.

def check_manifest(root):
    module = load_install(root)
    expected = json.loads((Path(root) / "package.json.sha256").read_text(encoding="utf8"))
    if not isinstance(expected, dict):
        return "package.json.sha256 is not a JSON object"
    actual = module.hashes(module.manifest(module.SOURCE))
    if actual == expected:
        return None
    changed = sorted(p for p in set(actual) & set(expected) if actual[p] != expected[p])
    added = sorted(set(actual) - set(expected))
    removed = sorted(set(expected) - set(actual))
    parts = [f"{label} {', '.join(items)}" for label, items in
             (("changed", changed), ("added", added), ("removed", removed)) if items]
    return "; ".join(parts)


def check_version(root):
    version = read_version(root)
    tags = [tag for tag in git(root, "tag", "--list", "v*").stdout.split() if TAG_RE.fullmatch(tag)]
    if not tags:
        return None
    latest = max(tags, key=lambda tag: version_key(tag[1:]))
    if version_key(version) <= version_key(latest[1:]):
        return f"VERSION {version} is not above latest tag {latest}"
    return None


def check_changelog(root):
    version = read_version(root)
    pattern = heading_pattern(version)
    if not any(pattern.fullmatch(line) for line in changelog_lines(root)):
        return f"CHANGELOG.md has no '## {version}' heading"
    return None


def check_words(root):
    count = len((Path(root) / SKILL_DIR / "SKILL.md").read_text(encoding="utf8").split())
    if count >= 800:
        return f"SKILL.md has {count} words; limit is under 800"
    return None


def check_clean(root):
    lines = git(root, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    dirty = [line.strip() for line in lines
             if PurePosixPath(line[3:].split(" -> ")[-1]).name != ".DS_Store"]
    if dirty:
        more = "; ..." if len(dirty) > 5 else ""
        return "uncommitted changes: " + "; ".join(dirty[:5]) + more
    return None


def check_whitespace(root):
    result = subprocess.run(["git", "diff", "--check", "HEAD"], cwd=root,
                            capture_output=True, text=True)
    if result.returncode == 0:
        return None
    detail = (result.stdout + result.stderr).strip().splitlines()
    return "git diff --check HEAD failed: " + (detail[0] if detail else f"exit {result.returncode}")


def check_tests(root):
    result = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py"],
        cwd=root, capture_output=True, text=True)
    if result.returncode == 0:
        return None
    output = (result.stderr + result.stdout).strip().splitlines()
    last = output[-1] if output else ""
    return f"unittest exited {result.returncode}: {last}"


def checks(root=ROOT, skip_tests=False):
    """Return a list of (name, ok, reason). A check that raises counts as a failure."""
    root = Path(root)
    steps = [("manifest", check_manifest), ("version", check_version),
             ("changelog", check_changelog), ("words", check_words),
             ("clean", check_clean), ("whitespace", check_whitespace)]
    if not skip_tests:
        steps.append(("tests", check_tests))
    results = []
    for name, step in steps:
        try:
            reason = step(root)
        except Exception as error:  # keep running the other checks
            reason = f"{type(error).__name__}: {error}"
        results.append((name, reason is None, reason or ""))
    return results


def release_notes(root, version):
    lines = changelog_lines(root)
    pattern = heading_pattern(version)
    starts = [index for index, line in enumerate(lines) if pattern.fullmatch(line)]
    if not starts:
        raise ValueError(f"CHANGELOG.md has no '## {version}' heading")
    body = []
    for line in lines[starts[0] + 1:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body).strip() + "\n"


def release_files(root):
    """Map zip entry names to bytes. Skill files come from install.manifest."""
    module = load_install(root)
    files = {name: (Path(root) / name).read_bytes() for name in ROOT_FILES}
    for path, data in module.manifest(module.SOURCE).items():
        files[f"{SKILL_DIR.as_posix()}/{path.as_posix()}"] = data
    return files


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def build(root, version, out):
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"Invalid release version {version!r}")
    out = Path(out)
    if out.resolve().is_relative_to((Path(root) / "skills").resolve()):
        raise ValueError("Refusing to write a release inside skills/")
    files = release_files(root)
    notes = release_notes(root, version)
    out.mkdir(parents=True, exist_ok=True)
    zip_name = f"agentic-engineering-{version}.zip"
    zip_path = out / zip_name
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[name])
    installer = (Path(root) / "install.py").read_bytes()
    (out / "install.py").write_bytes(installer)
    sums = (f"{sha256(installer)}  install.py\n"
            f"{sha256(zip_path.read_bytes())}  {zip_name}\n")
    (out / "SHA256SUMS").write_text(sums, encoding="utf8")
    (out / "NOTES.md").write_text(notes, encoding="utf8")


def next_steps(version, out=None):
    tag = f"v{version}"
    lines = [f'git tag -a {tag} -m "Agentic Engineering {tag}"', f"git push origin {tag}"]
    if out is not None:
        assets = [shlex.quote(str(out / name)) for name in
                  (f"agentic-engineering-{version}.zip", "install.py", "SHA256SUMS")]
        lines.append(f"gh release create {tag} {' '.join(assets)} "
                     f'--title "Agentic Engineering {tag}" '
                     f"--notes-file {shlex.quote(str(out / 'NOTES.md'))}")
    return lines


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description="Run release checks and optionally build assets.")
    parser.add_argument("--build", metavar="DIR", help="after all checks pass, write release assets to DIR")
    parser.add_argument("--skip-tests", action="store_true", help="skip the unittest run")
    args = parser.parse_args(argv)
    results = checks(root, skip_tests=args.skip_tests)
    for name, ok, reason in results:
        print(f"ok  {name}" if ok else f"FAIL {name}: {reason}")
    if args.skip_tests:
        print("skip tests")
    if not all(ok for _, ok, _ in results):
        return 1
    version = read_version(root)
    out = None
    if args.build:
        out = Path(args.build).resolve()
        try:
            build(root, version, out)
        except (OSError, ValueError) as error:
            print(f"FAIL build: {error}")
            return 1
    for line in next_steps(version, out):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

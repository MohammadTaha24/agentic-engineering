"""Validate or atomically save a private single-writer task snapshot. No dispatch."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile

PROFILES = {"lean": (1, 1), "standard": (3, 1), "expanded": (7, 3)}
MODELS = {"scout": "haiku", "mechanic": "haiku", "builder": "sonnet",
          "debugger": "sonnet", "verifier": "sonnet"}
LIVE = {"reserved", "running", "stopping"}
STATES = LIVE | {"queued", "returned", "accepted", "blocked", "failed", "canceled", "stale"}
FIELDS = set("status parent needs owner reads writes role requested observed attempts effects evidence fingerprints".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        result = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b""):
            result.update(block)
        return result.hexdigest()


def label(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value)


def resource(value):
    require(isinstance(value, str) and value and value != "." and
            str(PurePosixPath(value)) == value and ".." not in value.split("/") and
            not value.startswith("/") and "\\" not in value, "use canonical relative resources")
    return PurePosixPath(value.casefold())


def counters(current, old):
    require(isinstance(current, dict), "expected counters")
    limits = {"repair": 2, "transient": 2, "search": 3}
    for key, count in current.items():
        kind, _, name = key.partition(":")
        require(label(name) and kind in limits and type(count) is int
                and 0 <= count <= limits[kind], "invalid or exceeded counter")
    require(sum(n for k,n in current.items() if k.startswith("repair:")) <= 3,
            "repair budget exceeded")
    require(all(current.get(k, -1) >= n for k,n in old.items()), "counter reset")


def validate(snapshot, previous=None, root=None, approved=()):
    require(set(snapshot) == {"main", "profile", "tasks"}, "unexpected session fields")
    main, profile, tasks = (snapshot[k] for k in ("main","profile","tasks"))
    require(main in {"opus","sonnet","codex","unknown"} and profile in PROFILES
            and isinstance(tasks, dict), "invalid session")
    slots, depth = PROFILES[profile]
    prior = previous["tasks"] if previous else {}
    require(prior.keys() <= tasks.keys(), "missing previous tasks")
    active, owners, access = 0, set(), []
    visiting, seen, effects = set(), set(), set()

    def visit(key):
        require(key in tasks and key not in visiting, "unknown or cyclic dependency")
        if key not in seen:
            visiting.add(key)
            for dep in tasks[key]["needs"]:
                visit(dep)
            visiting.remove(key)
            seen.add(key)

    for key, t in tasks.items():
        require(label(key) and set(t) == FIELDS and t["status"] in STATES and
                t["role"] in MODELS and label(t["owner"]), "invalid task")
        for field in ("needs","effects","reads","writes","evidence"):
            require(isinstance(t[field], list), "expected list for " + field)
        require(all(label(x) for x in t["effects"]), "use effect IDs")
        for effect in t["effects"]:
            require(effect not in effects, "duplicate unresolved effect")
            effects.add(effect)
        for field in ("requested","observed"):
            require(t[field] is None or label(t[field]), "use model identifiers")
        for item in t["reads"] + t["writes"]:
            resource(item)
        counters(t["attempts"], prior.get(key, {}).get("attempts", {}))
        require(isinstance(t["fingerprints"], dict), "expected fingerprint map")
        for path, sha in t["fingerprints"].items():
            resource(path)
            require(re.fullmatch("[a-f0-9]{64}",sha), "invalid SHA-256")
        for e in t["evidence"]:
            require(set(e) == {"check","exit","artifact"} and label(e["check"])
                    and label(e["artifact"]) and type(e["exit"]) is int, "invalid evidence")
        visit(key)
        live = t["status"] in LIVE
        accepted = t["status"] == "accepted"
        if accepted or live:
            require(all(tasks[d]["status"] == "accepted" for d in t["needs"]), "unfinished input")
            require(not t["effects"] or t["status"] == "stopping", "reconcile unresolved effects")
        if accepted:
            require(t["evidence"] and all(e["exit"] == 0 for e in t["evidence"])
                    and t["fingerprints"] and root, "accepted work needs passing checks and inputs")
            for path, sha in t["fingerprints"].items():
                file = (root/path).resolve()
                require(file.is_relative_to(root.resolve()) and file.is_file()
                        and digest(file) == sha, "stale evidence for " + key)
        ancestry = {key}
        parent = t["parent"]
        while parent is not None:
            require(parent in tasks and parent not in ancestry, "unknown or cyclic parent")
            ancestry.add(parent)
            parent = tasks[parent]["parent"]
        if prior.get(key, {}).get("effects") and not t["effects"]:
            require(t["status"] in ("blocked", "returned", "canceled", "failed"),
                    "record reconciliation before retry or acceptance")
        if not live and t["status"] not in ("accepted", "returned"):
            continue
        model = t["requested"]
        require(label(model) and not re.search("opus|fable|premium|inherit|auto", model, re.I)
                and (t["observed"] is None or t["observed"] == model), "uncontrolled identity")
        require((main in ("opus","sonnet") and model == MODELS[t["role"]])
                or (main == "codex" and model in approved), "unapproved worker")
        require(t["role"] not in ("scout","verifier") or not t["writes"], "read-only role")
        if not live:
            continue
        active += 1
        require(t["owner"] not in owners, "duplicate live owner")
        owners.add(t["owner"])
        parent = t["parent"]
        level = 1
        while parent is not None:
            level += 1
            require(level <= depth and parent in tasks and tasks[parent]["status"] in
                    ("running","stopping") and tasks[parent]["role"] in ("builder","debugger"),
                    "invalid active parent or depth")
            parent = tasks[parent]["parent"]
        for field in ("reads","writes"):
            for item in t[field]:
                path = resource(item)
                for other, mode, old in access:
                    if key != other and "writes" in (field, mode):
                        require(not (path == old or path in old.parents or old in path.parents),
                                "overlap between " + key + " and " + other)
                access.append((key,field,path))
    require(active <= slots, "capacity exceeded")
    return slots-active


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def load(path):
    require(not path.is_symlink() and path.is_file() and
            not path.stat().st_mode & 0o077, "expected private regular checkpoint")
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)


def save(path, snapshot, **options):
    require(not path.is_symlink(), "symlink checkpoint")
    old = load(path) if path.exists() else None
    remaining = validate(snapshot, old, **options)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        pending = Path(folder)/"state"
        pending.touch(mode=0o600)
        pending.write_text(json.dumps(snapshot, sort_keys=True), encoding="utf8")
        if old is None:
            os.link(pending, path)
        else:
            require(load(path) == old, "changed checkpoint")
            pending.replace(path)
    return remaining


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check","save","hash"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--approved", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.action == "hash":
            print(digest(args.path))
        else:
            options = dict(root=args.root, approved=args.approved)
            if args.action == "save":
                free = save(args.path, json.load(sys.stdin, object_pairs_hook=unique), **options)
            else:
                free = validate(load(args.path), **options)
            print("Available profile slots:", free)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, RecursionError) as error:
        parser.error(str(error))

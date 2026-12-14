"""Validate or atomically save a private single-writer task snapshot. No dispatch."""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep managed installations byte-identical.

import dependencies
import providers

LEGACY = {"lean": (1, 1), "standard": (3, 1), "expanded": (7, 3)}
PROFILES = {"lean": (2, 1), "standard": (10, 2), "expanded": (25, 3)}
TIERS = {"lean": (1, 2), "standard": (3, 7), "expanded": (5, 20)}
MODELS = providers.MODELS  # Legacy import for v1 consumers.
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


V2_FIELDS = {"weight", "executor", "effort", "context", "goal", "check"}


def migrate(snapshot):
    """Copy v1 state without reassigning any historical work."""
    require("version" not in snapshot, "expected unversioned v1 checkpoint")
    result = deepcopy(snapshot)
    result["version"] = 2
    for key, task in result["tasks"].items():
        require(set(task) == FIELDS, "invalid v1 task")
        task.update(weight=1, executor="auto" if task["status"] == "queued" else "worker",
                    effort="default", context="small", goal=key, check=key)
    return result


def invalidate(snapshot, changed):
    """Propagate changed inputs without releasing an unconfirmed live owner."""
    result = deepcopy(snapshot)
    tasks = result["tasks"]
    affected = set(changed)
    require(affected <= tasks.keys(), "unknown changed task")
    for key in dependencies.order(tasks):
        t = tasks[key]
        if key in affected or affected.intersection(t["needs"]):
            affected.add(key)
            if t["status"] in LIVE:
                t["status"] = "stopping"
            elif t["status"] in ("accepted", "returned"):
                t["status"] = "stale"
    return result


def check_access(tasks):
    access = []
    for key, t in tasks.items():
        if t["status"] in LIVE:
            fields = ("reads", "writes")
        elif t["status"] == "returned" or t["effects"]:
            fields = ("writes",)
        else:
            continue
        for field in fields:
            for item in t[field]:
                path = resource(item)
                for other, mode, old in access:
                    if key != other and "writes" in (field, mode):
                        require(not (path == old or path in old.parents or old in path.parents),
                                "overlap between " + key + " and " + other)
                access.append((key, field, path))


def capacity(main, profile, tasks):
    """Count every live descendant once, including pending and stopping owners."""
    used = {"engineering": 0, "lightweight": 0}
    cost = 0
    for t in tasks.values():
        if t["status"] not in LIVE or t.get("executor") == "main":
            continue
        tier = providers.tier(main, t["requested"])
        used[tier] += 1
        effort = t["effort"]
        if t["requested"].endswith(("-xhigh", "-high")):
            effort = t["requested"].rsplit("-", 1)[1]
        cost += 1 if tier == "lightweight" else {"high":4,"xhigh":5,"max":5,
                                               "ultra":5,"persistent":5}.get(effort,3)
    remaining = {}
    for name, limit in zip(("engineering","lightweight"), TIERS[profile]):
        remaining[name] = limit - used[name]
        require(remaining[name] >= 0, name + " capacity exceeded")
    return remaining, cost


def promote(snapshot, key, role, model, approved=()):
    """Prepare a reconciled lightweight exception for engineering judgment."""
    result = deepcopy(snapshot)
    t, main = result["tasks"][key], result["main"]
    require(result.get("version") == 2 and t["status"] == "blocked" and not t["effects"]
            and t["executor"] == "worker" and t["requested"]
            and providers.tier(main, t["requested"]) == "lightweight",
            "confirm termination and reconcile effects before promotion")
    require(role in ("builder","debugger","verifier") and providers.allowed(main,role,model,approved)
            and providers.tier(main,model) == "engineering", "ineligible promotion")
    t.update(status="queued", parent=None, role=role, requested=model, observed=None,
             effort="default", evidence=[], fingerprints={})
    return result


def validate(snapshot, previous=None, root=None, approved=()):
    v2 = "version" in snapshot
    if v2:
        require(type(snapshot["version"]) is int and snapshot["version"] == 2, "unknown version")
    require(set(snapshot) == ({"main", "profile", "tasks"} | ({"version"} if v2 else set())),
            "unexpected session fields")
    if previous is not None:
        require(previous.get("version") == snapshot.get("version"), "migrate to a new file")
    main, profile, tasks = (snapshot[k] for k in ("main","profile","tasks"))
    require(main in providers.MAINS and profile in PROFILES
            and isinstance(tasks, dict), "invalid session")
    slots, depth = (PROFILES if v2 else LEGACY)[profile]
    prior = previous["tasks"] if previous else {}
    require(prior.keys() <= tasks.keys(), "missing previous tasks")
    active, owners = 0, set()
    effects = set()
    dependencies.order(tasks)
    main_busy = False

    for key, t in tasks.items():
        fields = set(t) - {"age"} if v2 else set(t)
        require(type(t.get("age", 0)) is int and t.get("age", 0) >= 0, "invalid wait age")
        require(label(key) and fields == (FIELDS | V2_FIELDS if v2 else FIELDS) and t["status"] in STATES and
                t["role"] in providers.ROLES and label(t["owner"]), "invalid task")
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
        if v2:
            require(type(t["weight"]) is int and t["weight"] > 0 and
                    t["executor"] in ("auto", "main", "worker") and
                    t["context"] in ("small", "medium", "large") and
                    all(label(t[k]) for k in ("effort", "goal", "check")), "invalid task plan")
            require(t["executor"] != "auto" or t["status"] == "queued",
                    "assign an executor before starting")
        live = t["status"] in LIVE
        accepted = t["status"] == "accepted"
        if v2 and prior.get(key, {}).get("status") in LIVE:
            old = prior[key]
            require(all(old[f] == t[f] for f in ("owner","executor","parent","requested",
                                                   "reads","writes","needs","role")),
                    "reconcile live ownership before reassignment")
            require(t["status"] != "queued", "confirm termination before requeue")
        if accepted or (live and t["status"] != "stopping"):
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
        local = t.get("executor") == "main"
        require(label(model) and t["observed"] in (None, model), "uncontrolled identity")
        if local:
            require(t["parent"] is None and model == main and providers.can_execute(main, t["role"]),
                    "main cannot execute this role")
        else:
            require(providers.allowed(main, t["role"], model, approved), "unapproved worker")
            require(providers.validate_worker_identity(main, model, t["observed"],
                    t.get("effort", "default"), t["status"]), "unconfirmed worker model or effort")
        require(t["role"] not in ("scout","verifier") or not t["writes"], "read-only role")
        if not live:
            continue
        if local:
            require(not main_busy, "main already occupied")
            main_busy = True
        else:
            active += 1
        require(t["owner"] not in owners, "duplicate live owner")
        owners.add(t["owner"])
        parent = t["parent"]
        level = 1
        if v2 and parent and profile == "standard":
            require(providers.tier(main, model) == "lightweight",
                    "standard children must be lightweight")
        while parent is not None:
            level += 1
            require(level <= depth and parent in tasks and tasks[parent]["status"] in
                    ("running","stopping") and tasks[parent]["role"] in ("builder","debugger"),
                    "invalid active parent or depth")
            if v2:
                require(tasks[parent]["executor"] == "worker" and
                        providers.tier(main, tasks[parent]["requested"]) == "engineering",
                        "only engineering helpers may coordinate children")
            parent = tasks[parent]["parent"]
    if v2:
        capacity(main, profile, tasks)
    check_access(tasks)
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
    parser.add_argument("action", choices=["check","save","hash","migrate","invalidate","promote"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--changed", action="append", default=[])
    parser.add_argument("--task")
    parser.add_argument("--role")
    parser.add_argument("--model")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--approved", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.action == "hash":
            print(digest(args.path))
        else:
            options = dict(root=args.root, approved=args.approved)
            if args.action == "migrate":
                require(args.output and not args.output.exists() and not args.output.is_symlink(),
                        "migration requires a new --output path")
                free = save(args.output, migrate(load(args.path)), **options)
            elif args.action == "promote":
                require(args.task and args.role and args.model, "provide --task, --role and --model")
                updated = promote(load(args.path), args.task, args.role, args.model, args.approved)
                free = save(args.path, updated, **options)
            elif args.action == "invalidate":
                require(args.changed, "specify --changed TASK")
                updated = invalidate(load(args.path), args.changed)
                free = save(args.path, updated, **options)
            elif args.action == "save":
                free = save(args.path, json.load(sys.stdin, object_pairs_hook=unique), **options)
            else:
                free = validate(load(args.path), **options)
            print("Available profile slots:", free)
    except (ValueError, KeyError, TypeError, OSError, AttributeError, RecursionError) as error:
        parser.error(str(error))

"""Recommend one concurrent dispatch from a validated snapshot. Never start workers."""
import argparse
import json
from pathlib import Path

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep managed installations byte-identical.

import checkpoint as cp
import dependencies
import providers


def schedule(snapshot, *, root=None, approved=(), cap=None):
    """Return reservation patches. The caller owns serialization and host checks."""
    if snapshot.get("version") != 2:
        raise ValueError("migrate checkpoint before scheduling")
    if cap is not None and (type(cap) is not int or cap < 0):
        raise ValueError("invalid helper cap")
    options = dict(root=root, approved=approved)
    free = cp.validate(snapshot, **options)
    tasks = snapshot["tasks"]
    main = snapshot["main"]
    active = {k: t for k, t in tasks.items() if t["status"] in cp.LIVE}
    pending = {k:t for k,t in tasks.items() if t["status"] == "returned" or t["effects"]}
    local_busy = any(t["executor"] == "main" for t in active.values())
    used = len(active) - int(local_busy)
    if cap is not None:
        free = min(free, max(0, cap - used))
    eligible, unavailable = {}, {}
    for key, t in tasks.items():
        if t["status"] != "queued":
            continue
        local = (not t["parent"] and t["executor"] != "worker"
                 and providers.can_execute(main, t["role"]))
        worker = (t["executor"] != "main"
                  and providers.allowed(main, t["role"], t["requested"], approved)
                  and providers.validate_worker_identity(main, t["requested"], None,
                                                         t["effort"], "reserved"))
        eligible[key] = local, worker
        if not (local or worker):
            unavailable[key] = "no eligible executor"
        elif t["parent"] and tasks[t["parent"]]["status"] not in ("queued","reserved","running"):
            unavailable[key] = "coordinator unavailable"
    ranked, path, blocked = dependencies.analyze(tasks, unavailable)
    waiting, ready = {}, {}
    # Keep the critical-path ordering intact. If a later job requires main,
    # a flexible provisional assignment may move to a worker before launch.
    movable = None
    # Validate each provisional reservation against earlier picks in this pass.
    # Include pending output locks in arbitration. Verify file evidence
    # once above, not once for every candidate.
    for key in ranked:
        t = tasks[key]
        if t["status"] != "queued":
            continue
        if any(tasks[d]["status"] != "accepted" for d in t["needs"]):
            waiting[key] = "pending prerequisite"
            continue
        parent = t["parent"]
        if parent is not None and tasks[parent]["status"] != "running":
            waiting[key] = "coordinator unavailable"
            continue
        local, worker = eligible[key]
        take_main = local and not local_busy
        shift = movable if local and not worker and local_busy and free else None
        if shift:
            take_main = True
        if not take_main and (not worker or not free):
            waiting[key] = "capacity" if worker else "main occupied"
            continue
        patch = dict(status="reserved", executor="main" if take_main else "worker",
                     requested=main if take_main else t["requested"])
        proposal = dict(t, **patch)
        trial = {**active, key:proposal}
        if shift:
            replacement = dict(executor="worker", requested=tasks[shift]["requested"])
            trial[shift] = dict(trial[shift], **replacement)
        # Active predecessors have already passed acceptance checks above.
        try:
            cp.check_access({**pending, **trial})
            cp.validate(dict(snapshot, tasks={k:dict(v, needs=[]) for k,v in trial.items()}),
                        **options)
        except ValueError as exc:
            reason = str(exc)
            destination = waiting if reason.startswith(("overlap","duplicate live")) else blocked
            destination[key] = reason
            continue
        if shift:
            ready[shift].update(replacement)
            active[shift] = trial[shift]
            free -= 1
            movable = None
        ready[key] = patch
        active[key] = proposal
        if take_main:
            local_busy = True
            movable = key if worker else None
        else:
            free -= 1

    strategy = "direct"
    if any(t["parent"] for t in active.values()):
        strategy = "hierarchical"
    elif len(active) > 1:
        strategy = "hybrid" if local_busy else "parallel"
    return dict(strategy=strategy, critical_path=path, ready=ready, waiting=waiting,
                blocked=blocked, remaining_helpers=free)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--approved", action="append", default=[])
    parser.add_argument("--cap", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(schedule(cp.load(args.path), root=args.root, approved=args.approved,
                                  cap=args.cap), indent=2))
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as error:
        parser.error(str(error))

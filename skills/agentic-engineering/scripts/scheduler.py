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


def schedule(snapshot, *, root=None, approved=(), cap=None, budget=None):
    """Return reservation patches. The caller owns serialization and host checks."""
    if snapshot.get("version") != 2:
        raise ValueError("migrate checkpoint before scheduling")
    if cap is not None and (type(cap) is not int or cap < 0):
        raise ValueError("invalid helper cap")
    if budget is not None and (type(budget) is not int or budget < 0):
        raise ValueError("invalid weight budget")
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
    # Three missed dispatch opportunities promote a ready task ahead of new arrivals.
    ranked.sort(key=lambda k: -tasks[k].get("age", 0) if tasks[k].get("age", 0) >= 3 else 0)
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
        shift = None
        if movable and local and free:
            room, _ = cp.capacity(main, snapshot["profile"], active)
            # If the next task cannot use its tier, a provisional main
            # assignment may fit the other tier. Never move a live owner.
            if not worker or not room[providers.tier(main, t["requested"])]:
                shift = movable
        if shift:
            take_main = True
        if not take_main and (not worker or not free):
            waiting[key] = "capacity" if worker else "main occupied"
            continue
        patch = dict(status="reserved", executor="main" if take_main else "worker",
                     requested=main if take_main else t["requested"])
        if "age" in t:
            patch["age"] = 0
        proposal = dict(t, **patch)
        trial = {**active, key:proposal}
        if shift:
            replacement = dict(executor="worker", requested=tasks[shift]["requested"])
            trial[shift] = dict(trial[shift], **replacement)
        # Active predecessors have already passed acceptance checks above.
        try:
            _, cost = cp.capacity(main, snapshot["profile"], trial)
            if budget is not None and cost > budget and (not take_main or shift):
                waiting[key] = "weight budget"
                continue
            cp.check_access({**pending, **trial})
            cp.validate(dict(snapshot, tasks={k:dict(v, needs=[]) for k,v in trial.items()}),
                        **options)
        except ValueError as exc:
            reason = str(exc)
            destination = waiting if reason.startswith(("overlap","duplicate live","engineering capacity","lightweight capacity")) else blocked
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
    tiers, cost = cp.capacity(main, snapshot["profile"], active)
    aging = {key: tasks[key].get("age", 0) + 1 for key, reason in waiting.items()
             if reason not in ("pending prerequisite", "coordinator unavailable")}
    return dict(remaining_by_tier={name:min(free,n) for name,n in tiers.items()},
                used_weight=cost, aging=aging, strategy=strategy, critical_path=path, ready=ready, waiting=waiting,
                blocked=blocked, remaining_helpers=free)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--approved", action="append", default=[])
    parser.add_argument("--budget", type=int, help="optional total live helper weight")
    parser.add_argument("--cap", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(schedule(cp.load(args.path), root=args.root, approved=args.approved,
                                  cap=args.cap, budget=args.budget), indent=2))
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as error:
        parser.error(str(error))

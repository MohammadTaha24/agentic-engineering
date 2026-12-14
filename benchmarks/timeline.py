"""Summarize matched task timelines without dispatching agents."""
import json
import math
import sys

MODES = ("sequential", "parallel", "hybrid")
FIELDS = {
    "case", "mode", "pair", "verified", "regressions", "coordination_seconds",
    "integration_conflicts", "duplicated_effort_seconds", "usage_before", "usage_after",
    "usage_window", "usage_end_window", "workers", "events",
}
EVENT_FIELDS = {"task", "start", "end", "needs", "status", "worker"}
TIERS = ("engineering", "lightweight", "main")


def finite_nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def analyze(rows):
    """Aggregate paired mode trials. Usage stays unknown for incomplete/reset meters."""
    groups = {mode: {} for mode in MODES}
    for row in rows:
        if set(row) not in (FIELDS, FIELDS | {"worker_tiers"}) or row["mode"] not in groups:
            raise ValueError("invalid trial fields or mode")
        key = row["case"], row["pair"]
        group = groups[row["mode"]]
        if (any(type(value) is not int or value < 1 for value in key)
                or key[0] > 40 or key in group):
            raise ValueError("invalid or duplicate trial")
        if (type(row["verified"]) is not bool or type(row["regressions"]) is not int
                or row["regressions"] < 0):
            raise ValueError("invalid verification result")
        for field in ("coordination_seconds", "duplicated_effort_seconds"):
            if not finite_nonnegative(row[field]):
                raise ValueError("invalid " + field)
        if type(row["integration_conflicts"]) is not int or row["integration_conflicts"] < 0:
            raise ValueError("invalid integration conflict count")
        workers = row["workers"]
        if not isinstance(workers, list) or not workers or any(not isinstance(w, str) or not w for w in workers) or len(set(workers)) != len(workers):
            raise ValueError("provide unique worker identities")
        worker_tiers = row.get("worker_tiers")
        if worker_tiers is not None:
            if (not isinstance(worker_tiers, dict) or set(worker_tiers) != set(workers)
                    or any(tier not in TIERS for tier in worker_tiers.values())):
                raise ValueError("worker_tiers must classify each worker as engineering, lightweight, or main")
        if not isinstance(row["events"], list) or not row["events"]:
            raise ValueError("at least one task event required")

        by_id = {}
        for event in row["events"]:
            if (set(event) != EVENT_FIELDS or not isinstance(event["task"], str)
                    or not event["task"] or event["task"] in by_id):
                raise ValueError("invalid task event")
            if (event["worker"] not in workers
                    or not finite_nonnegative(event["start"])
                    or not finite_nonnegative(event["end"])
                    or event["end"] <= event["start"]):
                raise ValueError("invalid worker or task interval")
            if event["status"] not in ("passed", "failed") or not isinstance(event["needs"], list):
                raise ValueError("invalid event outcome or dependencies")
            by_id[event["task"]] = event

        for event in by_id.values():
            if any(dep not in by_id or by_id[dep]["end"] > event["start"] for dep in event["needs"]):
                raise ValueError("missing or unfinished prerequisite")

        last_end = {}
        for event in sorted(by_id.values(), key=lambda e: e["start"]):
            owner = event["worker"]
            if last_end.get(owner, 0) > event["start"]:
                raise ValueError("overlapping intervals for one worker")
            last_end[owner] = event["end"]

        cache = {}

        def critical_path(task, visiting=()):
            if task in visiting:
                raise ValueError("cyclic dependency")
            if task not in cache:
                event = by_id[task]
                duration = event["end"] - event["start"]
                cache[task] = duration + max(
                    (critical_path(dep, visiting + (task,)) for dep in event["needs"]),
                    default=0,
                )
            return cache[task]

        critical = max(critical_path(task) for task in by_id)
        wall = max(event["end"] for event in by_id.values())
        work = sum(event["end"] - event["start"] for event in by_id.values())
        # Sweep event deltas to count time with at least two simultaneous workers once,
        # regardless of whether two, three, or more task intervals overlap.
        deltas = {}
        for event in by_id.values():
            deltas[event["start"]] = deltas.get(event["start"], 0) + 1
            deltas[event["end"]] = deltas.get(event["end"], 0) - 1
        active = overlap_wall = overlap_work = previous = 0
        for instant in sorted(deltas):
            if active >= 2:
                overlap_wall += instant - previous
                overlap_work += (active - 1) * (instant - previous)
            active += deltas[instant]
            previous = instant
        idle = len(workers) * wall - work
        before, after = row["usage_before"], row["usage_after"]
        usage = None
        if (finite_nonnegative(before) and finite_nonnegative(after)
                and after >= before and row["usage_window"]
                and row["usage_window"] == row["usage_end_window"]):
            usage = after - before
        tier_stats = None
        if worker_tiers is not None:
            tier_stats = {}
            for tier in TIERS:
                tier_events = [e for e in by_id.values() if worker_tiers[e["worker"]] == tier]
                tier_deltas = {}
                for event in tier_events:
                    tier_deltas[event["start"]] = tier_deltas.get(event["start"], 0) + 1
                    tier_deltas[event["end"]] = tier_deltas.get(event["end"], 0) - 1
                concurrent = peak = 0
                for instant in sorted(tier_deltas):
                    concurrent += tier_deltas[instant]
                    peak = max(peak, concurrent)
                tier_stats[tier] = {
                    "worker_seconds": sum(e["end"] - e["start"] for e in tier_events),
                    "peak_concurrent_workers": peak,
                }
        group[key] = {
            "wall_seconds": wall,
            "critical_path_seconds": critical,
            "worker_seconds": work,
            "overlapping_worker_seconds": overlap_work,
            "overlap_wall_seconds": overlap_wall,
            "idle_worker_seconds": max(0, idle),
            "coordination_seconds": row["coordination_seconds"],
            "duplicated_effort_seconds": row["duplicated_effort_seconds"],
            "integration_conflicts": row["integration_conflicts"],
            "regressions": row["regressions"],
            "verified": row["verified"] and all(e["status"] == "passed" for e in by_id.values()),
            "usage": usage,
            "tier_utilization": tier_stats,
        }

    present = [group for group in groups.values() if group]
    if len(present) != len(MODES) or any(present[0].keys() != group.keys() for group in present[1:]):
        raise ValueError("supply matching case and pair IDs for all three modes")
    metrics = (
        "wall_seconds", "critical_path_seconds", "worker_seconds", "overlapping_worker_seconds",
        "overlap_wall_seconds", "idle_worker_seconds", "coordination_seconds",
        "duplicated_effort_seconds", "integration_conflicts", "regressions",
    )
    result = {}
    for mode, group in groups.items():
        trials = list(group.values())
        successes = sum(trial["verified"] and not trial["regressions"] for trial in trials)
        usage_values = [trial["usage"] for trial in trials]
        total_usage = sum(usage_values) if all(value is not None for value in usage_values) else None
        result[mode] = {
            "trials": len(trials),
            "verified_successes": successes,
            "success_rate": successes / len(trials),
            "regression_rate": sum(t["regressions"] > 0 for t in trials) / len(trials),
            **{metric: sum(trial[metric] for trial in trials) for metric in metrics},
            "usage": total_usage,
            "usage_per_success": total_usage / successes if total_usage is not None and successes else None,
        }
        tier_trials = [trial["tier_utilization"] for trial in trials if trial["tier_utilization"] is not None]
        if tier_trials:
            result[mode]["tier_utilization"] = {
                tier: {
                    "observed_worker_seconds": sum(sample[tier]["worker_seconds"] for sample in tier_trials),
                    "peak_concurrent_workers": max(sample[tier]["peak_concurrent_workers"] for sample in tier_trials),
                    "annotated_trials": len(tier_trials),
                }
                for tier in TIERS
            }
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(analyze(json.loads(line) for line in sys.stdin if line.strip()), indent=2))
    except (ValueError, TypeError, OverflowError) as error:
        sys.exit("Invalid timelines: " + str(error))

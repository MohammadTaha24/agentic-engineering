"""Summarize matched trials in one local cohort. No model or network calls."""
import json
import math
import re
import sys

TOTALS = ("seconds","repairs","regressions","interventions","helpers")
FIELDS = set(TOTALS) | set("case mode pair verified before after window end_window".split())


def numeric(value):
    return type(value) in (int,float) and math.isfinite(value) and value >= 0


def compare(rows):
    groups = {"direct":{}, "adaptive":{}}
    for row in rows:
        if set(row) != FIELDS or row["mode"] not in groups:
            raise ValueError("unexpected fields or mode")
        group = groups[row["mode"]]
        key = row["case"], row["pair"]
        if (any(type(i) is not int or i < 1 for i in key) or key[0] > 20 or key in group
                or type(row["verified"]) is not bool):
            raise ValueError("invalid or duplicate trial")
        if any(not numeric(row[k]) or (k!="seconds" and type(row[k]) is not int) for k in TOTALS):
            raise ValueError("invalid measurement")
        for k in ("before","after"):
            if row[k] is not None and not numeric(row[k]):
                raise ValueError("invalid usage meter")
        if any(v is not None and not re.fullmatch("[A-Za-z0-9_-]{1,32}",v)
               for v in (row["window"],row["end_window"])):
            raise ValueError("invalid window")
        group[key] = row
    if not groups["direct"] or groups["direct"].keys() != groups["adaptive"].keys():
        raise ValueError("supply matching case and pair IDs")
    summary = {}
    for mode, group in groups.items():
        trials = group.values()
        wins = sum(r["verified"] and not r["regressions"] for r in trials)
        changes = [r["after"]-r["before"] for r in trials if r["window"]
                   and r["window"] == r["end_window"] and None not in (r["before"],r["after"])
                   and r["after"] >= r["before"]]
        usage = sum(changes) if len(changes)==len(group) else None
        summary[mode] = dict({k:sum(r[k] for r in trials) for k in TOTALS},
                             trials=len(group), verified_successes=wins,
                             success_rate=wins/len(group), usage=usage,
                             usage_per_success=usage/wins if usage and wins else None)
    return summary


if __name__ == "__main__":
    try:
        print(json.dumps(compare(json.loads(line) for line in sys.stdin if line.strip()),indent=2))
    except (ValueError,TypeError,OverflowError) as error:
        sys.exit("Invalid local trials: "+str(error))

"""Pure dependency analysis. Durations are relative weights, not time predictions."""
from graphlib import TopologicalSorter, CycleError

STOPPED = {"blocked", "failed", "canceled", "stale", "stopping"}


def order(tasks):
    edges = {}
    for key, t in tasks.items():
        needs = t["needs"]
        if not isinstance(needs, list) or any(d not in tasks for d in needs):
            raise ValueError("unknown dependency for " + key)
        edges[key] = needs
    try:
        return list(TopologicalSorter(edges).static_order())
    except CycleError as error:
        raise ValueError("cyclic dependency") from error


def analyze(tasks, unavailable=None):
    """Propagate blockers forward and compute remaining critical paths backward."""
    sequence = order(tasks)
    blocked, successors = {}, {}
    for key in sequence:
        t = tasks[key]
        if t["status"] in STOPPED or t["effects"]:
            blocked[key] = "unresolved effects" if t["effects"] else t["status"]
        elif unavailable and key in unavailable:
            blocked[key] = unavailable[key]
        elif any(dep in blocked for dep in t["needs"]):
            blocked[key] = "blocked prerequisite"
        elif t["status"] != "accepted":
            successors[key] = []
            for dep in t["needs"]:
                if dep in successors:
                    successors[dep].append(key)

    paths, scores, descendants, lengths = {}, {}, {}, {}
    for key in reversed(list(successors)):
        children = successors[key]
        below = set(children)
        for child in children:
            below.update(descendants[child])
        descendants[key] = below
        child = min(children, key=scores.get, default=None)
        paths[key] = [key] + (paths[child] if child else [])
        lengths[key] = tasks[key]["weight"] + lengths.get(child, 0)
        scores[key] = (-lengths[key], -len(below), -tasks[key]["weight"], key)
    ranked = sorted(scores, key=scores.get)
    return ranked, paths[ranked[0]] if ranked else [], blocked

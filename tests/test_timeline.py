import unittest
from benchmarks.timeline import analyze


def trial(mode, events, **changes):
    row = dict(case=1, mode=mode, pair=1, verified=True, regressions=0,
               coordination_seconds=2, integration_conflicts=0,
               duplicated_effort_seconds=0, usage_before=4, usage_after=7,
               usage_window="w1", usage_end_window="w1",
               workers=["w1", "w2", "w3"], events=events)
    row.update(changes)
    return row


def event(task, start, end, needs=(), status="passed", worker="w1"):
    return dict(task=task, start=start, end=end, needs=list(needs), status=status, worker=worker)


class TimelineTests(unittest.TestCase):
    def test_dynamic_independent_backend_streams(self):
        sequential = trial("sequential", [event("api", 0, 10), event("auth", 10, 20, worker="w2"),
                                           event("billing", 20, 30, worker="w3")])
        parallel = trial("parallel", [event("api", 0, 10), event("auth", 0, 8, worker="w2"),
                                       event("billing", 0, 12, worker="w3")])
        hybrid = trial("hybrid", [event("api", 0, 10), event("auth", 0, 8, worker="w2"),
                                   event("billing", 0, 12, worker="w3")])
        result = analyze([sequential, parallel, hybrid])
        self.assertEqual(result["sequential"]["wall_seconds"], 30)
        self.assertEqual(result["parallel"]["wall_seconds"], 12)
        self.assertEqual(result["parallel"]["critical_path_seconds"], 12)
        self.assertEqual(result["parallel"]["overlapping_worker_seconds"], 18)
        self.assertEqual(result["parallel"]["overlap_wall_seconds"], 10)
        self.assertEqual(result["parallel"]["idle_worker_seconds"], 6)

    def test_triple_overlap_counted_once_by_sweep(self):
        events = [event("a", 0, 10), event("b", 0, 8, worker="w2"),
                  event("c", 0, 6, worker="w3")]
        report = analyze([trial("sequential", events), trial("parallel", events), trial("hybrid", events)])
        self.assertEqual(report["parallel"]["overlap_wall_seconds"], 8)

    def test_dynamic_unblock_and_three_mode_success_usage(self):
        events = [event("contract", 0, 3), event("api-a", 3, 8, ["contract"], worker="w2"),
                  event("api-b", 0, 6, worker="w3"),
                  event("integrate", 8, 10, ["api-a", "api-b"])]
        report = analyze([trial(mode, events) for mode in ("sequential", "parallel", "hybrid")])
        self.assertEqual(report["hybrid"]["critical_path_seconds"], 10)
        self.assertEqual(report["hybrid"]["coordination_seconds"], 2)
        self.assertEqual(report["hybrid"]["usage"], 3)
        self.assertEqual(report["hybrid"]["usage_per_success"], 3)
        self.assertEqual(report["hybrid"]["success_rate"], 1)

    def test_explicit_coordination_and_duplicate_metrics(self):
        events = [event("a", 0, 4), event("b", 0, 2, worker="w2")]
        rows = [trial(mode, events, duplicated_effort_seconds=5, integration_conflicts=2)
                for mode in ("sequential", "parallel", "hybrid")]
        report = analyze(rows)["parallel"]
        self.assertEqual(report["integration_conflicts"], 2)
        self.assertEqual(report["duplicated_effort_seconds"], 5)
        self.assertNotEqual(report["integration_conflicts"], 1)  # failed task is not a conflict count

    def test_invalid_graph_and_usage(self):
        good = trial("sequential", [event("a", 0, 2)])
        cases = [
            trial("parallel", [event("a", 0, 2), event("b", 1, 3, ["a"]) ]),
            trial("parallel", [event("a", 0, 2, ["b"]), event("b", 1, 3, ["a"]) ]),
            trial("parallel", [event("a", 0, 2), event("a", 2, 3)]),
        ]
        for bad in cases:
            with self.assertRaises(ValueError):
                analyze([good, bad, trial("hybrid", [event("a", 0, 2)])])

    def test_usage_unknown_on_reset(self):
        events = [event("a", 0, 2)]
        rows = [trial(mode, events, usage_after=1, usage_end_window="w2")
                for mode in ("sequential", "parallel", "hybrid")]
        result = analyze(rows)
        self.assertIsNone(result["parallel"]["usage"])
        self.assertIsNone(result["parallel"]["usage_per_success"])

class TimingGuard(unittest.TestCase):
    def test_simultaneous_tasks_by_one_owner(self):
        with self.assertRaises(ValueError):
            analyze([trial(mode,[event("a",1,4),event("b",2,4)])
                     for mode in ("sequential","parallel","hybrid")])

    def test_overlap_excludes_gaps(self):
        rows=[trial(mode,[event("a",2,4),event("b",2,4,worker="w2")],regressions=1)
              for mode in ("sequential","parallel","hybrid")]
        summary=analyze(rows)["hybrid"]
        self.assertEqual(summary["overlapping_worker_seconds"],2)
        self.assertEqual(summary["regression_rate"],1)

class TierUtilization(unittest.TestCase):
    def test_optional_tier_stats(self):
        events = [event("build-api", 0, 6, worker="w1"),
                  event("lint-auth", 0, 4, worker="w2"),
                  event("integrate", 6, 8, ["build-api"], worker="w3")]
        rows = [trial(mode, events, worker_tiers={
            "w1": "engineering", "w2": "lightweight", "w3": "main"})
            for mode in ("sequential", "parallel", "hybrid")]
        stats = analyze(rows)["hybrid"]["tier_utilization"]
        self.assertEqual(stats["engineering"], {"observed_worker_seconds": 6,
                                                "peak_concurrent_workers": 1,
                                                "annotated_trials": 1})
        self.assertEqual(stats["lightweight"]["observed_worker_seconds"], 4)
        self.assertEqual(stats["main"]["observed_worker_seconds"], 2)

    def test_legacy_rows_omit_tier_stats(self):
        events = [event("task", 0, 2)]
        result = analyze([trial(mode, events) for mode in ("sequential", "parallel", "hybrid")])
        self.assertNotIn("tier_utilization", result["parallel"])

    def test_invalid_tier_map_rejected(self):
        events = [event("task", 0, 2)]
        rows = [trial(mode, events, worker_tiers={"w1": "premium"})
                for mode in ("sequential", "parallel", "hybrid")]
        with self.assertRaises(ValueError):
            analyze(rows)

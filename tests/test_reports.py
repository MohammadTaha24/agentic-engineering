import unittest
from benchmarks.report import compare


def row(mode="direct", **kwargs):
    return dict(dict(case=1, mode=mode, pair=1, verified=True, regressions=0,
                     seconds=20, repairs=1, interventions=0, helpers=0,
                     before=2, after=5, window="a", end_window="a"), **kwargs)


class Reports(unittest.TestCase):
    def test_metrics(self):
        report=compare([row(), row("adaptive",regressions=1,helpers=1)])
        self.assertEqual(report["direct"]["usage_per_success"],3)
        self.assertEqual(report["adaptive"]["success_rate"],0)
        self.assertIsNone(report["adaptive"]["usage_per_success"])

    def test_incomplete(self):
        for rows in ([row()], [row(),row()], [row(),row("adaptive",seconds=-1)],
                     [row(),row("adaptive",prompt="private")]):
            with self.assertRaises(ValueError):
                compare(rows)

    def test_unknown(self):
        for change in [dict(after=None),dict(after=1),dict(end_window="b")]:
            self.assertIsNone(compare([row(),row("adaptive",**change)])["adaptive"]["usage_per_success"])

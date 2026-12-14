import unittest
from datetime import datetime, timezone
from schedule import plan


class ScheduleTests(unittest.TestCase):
    start = datetime(2096, 1, 31, 12, tzinfo=timezone.utc)
    task = dict(minutes=60, title="Pulse", format="design", origin="original",
                image="example.org/contest@sha256:" + "1" * 64, problem="Private task")

    def test_series(self):
        for series, days in (("weekly", [0, 7, 14]), ("monthly", [0, 29, 60])):
            items = [dict(self.task, format=f) for f in ("design", "optimize", "physical")]
            rounds = list(plan(20, items, self.start, series))
            for i, r in enumerate(rounds):
                self.assertEqual(r["number"], 20 + i)
                self.assertEqual(r["series"], series)
                self.assertEqual(r["format"], items[i]["format"])
                self.assertEqual(r["starts"] - rounds[0]["starts"], days[i] * 86400000)

    def test_attribution(self):
        credit = dict(name="RTLLM", url="https://github.com/hkust-zhiyao/RTLLM", license="MIT")
        adapted = dict(self.task, origin="open-source", credits=[credit])
        self.assertEqual(next(plan(3, [adapted], self.start))["credits"], [credit])
        for item in [dict(self.task, track="analog"), dict(self.task, format="unknown"),
                     dict(self.task, origin=""), dict(self.task, credits=[credit]),
                     dict(adapted, credits=[]), dict(adapted, credits=[dict(credit, license="")]),
                     dict(adapted, credits=[dict(credit, url="javascript:void(0)")])]:
            with self.assertRaises(ValueError):
                list(plan(1, [item], self.start))

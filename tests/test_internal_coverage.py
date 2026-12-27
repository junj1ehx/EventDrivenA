from datetime import date
from unittest import TestCase

from eventdrivena.cases import ASOF, episode, fixture, policy
from eventdrivena.evaluate import adjudicate, metrics
from eventdrivena.scenario import scenario


def gap(source, start="11-01", end="11-02"):
    return dict(source=source, start=f"2026-{start}T21:00:00+08:00",
                end=f"2026-{end}T21:00:00+08:00")


class InternalCoverage(TestCase):
    def setUp(self):
        self.base = dict(fixture(), events=[])
        self.news = episode(date(2026, 11, 2), "seed")

    def test_internal_gap(self):
        data = dict(self.base, coverage_gaps=[gap("cctv")])
        before = scenario(self.base, ASOF)["rules"]
        after = scenario(data, ASOF)["rules"]
        self.assertEqual(before["event_only"], 0)
        self.assertIsNone(after["event_only"])
        self.assertIsNone(after["combined"])
        self.assertEqual(before["indicator_only"], after["indicator_only"])
        data["events"] = self.news
        self.assertEqual(scenario(data, ASOF)["rules"]["event_only"], 1)

    def test_edges(self):
        for g, expected in [(gap("local"), 0), (gap("cctv", "10-26", "10-27"), 0),
                            (gap("cctv", "11-04", "11-05"), 0),
                            (gap("cctv", "11-03", "11-04"), None)]:
            f = scenario(dict(self.base, coverage_gaps=[g]), ASOF)
            self.assertEqual(f["rules"]["event_only"], expected)

    def test_future_labels(self):
        data = dict(self.base, events=self.news)
        forecast = scenario(data, ASOF)
        rows = []
        for source in ("local", "cctv"):
            d = dict(data, coverage_gaps=[gap(source, "11-04", "11-05")])
            self.assertEqual(scenario(d, ASOF), forecast)
            for h in (1, 5, 20):
                row = adjudicate(d, forecast, h, d["complete_through"])
                self.assertEqual(row["event"], None if source == "local" else 0)
            rows.append(dict(row, rules=forecast["rules"]))
        self.assertEqual(metrics(rows, "event_only")["labeled"], 1)
        d = dict(data, coverage_gaps=[gap("local", "11-04", "11-05")],
                 events=self.news + [policy(date(2026, 11, 6), "act", "落实", "seed")])
        self.assertEqual(adjudicate(d, forecast, 5, d["complete_through"])["event"], 1)

    def test_invalid(self):
        for g in [gap("other"), gap("local", "11-02", "11-01"),
                  dict(gap("local"), start="2026-11-01T10:00:00")]:
            with self.assertRaises(ValueError):
                scenario(dict(self.base, coverage_gaps=[g]), ASOF)

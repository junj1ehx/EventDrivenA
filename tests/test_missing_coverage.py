from datetime import date
from unittest import TestCase

from eventdrivena.cases import ASOF, episode, fixture, policy
from eventdrivena.evaluate import metrics
from eventdrivena.scenario import scenario


def cases():
    base = fixture()
    partial = dict(base, complete_through="2026-11-02T21:00:00+08:00")
    recent = episode(date(2026, 11, 1), "sample")
    revoked = policy(date(2026, 11, 2), "withdraw", "撤回", "sample")
    return [scenario(dict(data, events=events), ASOF)["rules"]
            for data, events in [(base, []), (partial, []), (partial, recent),
                                 (partial, recent + [revoked])]]


class MissingCoverage(TestCase):
    def test_evidence_and_abstention(self):
        rules = cases()
        self.assertEqual([r["indicator_only"] for r in rules], [1] * 4)
        self.assertEqual([r["scenario"] for r in rules], [None] * 4)
        rows = [dict(rules=r, event=y, excess=None) for r, y in zip(rules, [0, 1, 1, 0])]
        for key in ("event_only", "combined"):
            with self.subTest(rule=key):
                self.assertEqual([r[key] for r in rules], [0, None, 1, 0])
                report = metrics(rows, key)
                self.assertEqual(report["coverage"], 0.75)
                self.assertEqual(report["recall"], 1)
                self.assertEqual(report["precision"], 1)

import json
import os
import subprocess
import sys
import unittest
from datetime import date

from eventdrivena.cases import ASOF, calendar, episode, fixture, policy
from eventdrivena.evaluate import adjudicate, purge
from eventdrivena.evidence import BASE, adapt, instant, replay
from eventdrivena.scenario import comparable, features, scenario

CUT = "2026-12-21T22:00:00+08:00"


def run(mode, *args):
    output = subprocess.check_output(
        [sys.executable, "-B", "-m", "eventdrivena", mode, "--format", "json", *args],
        cwd=BASE.parent,
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    return json.loads(output)


class TestSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed = json.loads((BASE / "observations.json").read_text(encoding="utf-8"))

    def test_domain_and_issuer(self):
        src = self.fixed[4]
        for url in [
            "http://www.sz.gov.cn/zfgb/example.html",
            "https://www.sz.gov.cn.test/zfgb/a.html",
            "https://www.sz.gov.cn@third.invalid/zfgb/e.html",
            "https://www.sz.gov.cn:8443/zfgb/a.html",
            "https://www.sz.gov.cn/zfgb/../news/123.html",
            "https://www.sz.gov.cn/zfgb/%2e%2e/e.html",
            "https://www.sz.gov.cn/zfgb/a.html?next=outside",
            "https://www.stats.gov.cn/zfgb/e.html",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                adapt(dict(src, url=url))
        for source in [
            "深圳特区报",
            "未知",
            "深圳市人民政府办公厅转载",
            "江苏省人民政府办公厅",
            None,
        ]:
            with self.assertRaises(ValueError):
                adapt(dict(src, source=source))

    def test_signature_date_precision(self):
        r = adapt(self.fixed[4])
        self.assertEqual(r["signed"], "2026-02-27")
        self.assertEqual(r["publication_bound"], "2026-04-04T00:00:00+08:00")
        self.assertGreater(instant(r["visible"]), instant(r["publication_bound"]))
        self.assertRaises(ValueError, instant, "2026-04-03T09:00:00")
        self.assertRaises(ValueError, adapt, dict(r, published=None))

    def test_real_metadata_no_historical_shortcut(self):
        self.assertFalse(run("audit", "--as-of", "2026-12-20T20:00:00+08:00")["groups"])
        r = run("audit")
        self.assertFalse(r["integrated"])
        self.assertEqual(len(r["groups"]), 4)
        self.assertEqual(
            dict(r["quarantine"]), {"gd-press": "unapproved_origin", "sh-review": "missing_time"}
        )
        self.assertEqual(len(r["groups"]["hn-open"]["records"]), 3)
        self.assertEqual(r["groups"]["hn-open"]["primary_ids"], ["hn-text"])
        self.assertEqual(r["groups"]["hn-open"]["next_observation"], "2026-12-22T09:30:00+08:00")

    def test_holiday_sessions_keep_independent_events(self):
        opens = [f"2021-09-{d}T09:30:00+08:00" for d in (22, 23, 24, 27, 28)]
        rows = [r for d in range(20, 28) for r in episode(date(2021, 9, d), f"day{d}")]
        groups = replay(rows, "2021-09-27T22:00:00+08:00", opens)["groups"]
        self.assertEqual(len(groups), 8)
        self.assertEqual(
            [groups[f"day{d}"]["next_observation"] for d in range(20, 28)],
            [opens[i] for i in (0, 0, 1, 2, 3, 3, 3, 4)],
        )

    def test_transcript_visibility(self):
        f = episode(date(2026, 12, 20), "example")
        for minute, n in [(5, 1), (20, 2), (46, 2), (47, 3)]:
            snap = replay(f, f"2026-12-20T19:{minute:02d}:00+08:00", calendar())
            g = snap["groups"]["example"]
            self.assertEqual(len(g["records"]), n)
            self.assertEqual(g["is_primary"], n == 3)
            self.assertEqual(g["next_observation"], "2026-12-21T09:30:00+08:00" if n == 3 else None)
        self.assertEqual(replay(f[2:], CUT)["quarantine"][0][1], "unlinked_xwlb")
        self.assertRaises(ValueError, adapt, dict(f[2], program="其他栏目"))

    def test_official_repost_no_breadth(self):
        original = self.fixed[4]
        copied = dict(
            original,
            id="mirror",
            origin=original["id"],
            url="https://www.jiangsu.gov.cn/art/2026/mock.html",
        )
        g = replay([copied, original], CUT)["groups"][original["key"]]
        self.assertEqual(g["regions"], ["深圳"])
        self.assertEqual(len(g["records"]), 2)
        for version in [
            dict(copied, origin="unknown"),
            dict(copied, stage="落实"),
            dict(copied, source="某报"),
        ]:
            self.assertEqual(
                replay([version, original], CUT)["quarantine"][0][1], "unverified_repost"
            )

    def test_revision_asof(self):
        r = policy(date(2026, 9, 30), "a", "预算", "seed")
        changed = dict(
            r,
            id="b",
            stage="撤回",
            revision="2026-10-01T17:00:00+08:00",
            recorded="2026-10-01T17:01:00+08:00",
        )
        old = replay([changed, r, r], "2026-09-30T23:00:00+08:00", calendar())["groups"]["a"]
        self.assertEqual(old["local_ids"], ["a"])
        self.assertEqual(old["next_observation"], "2026-10-08T09:30:00+08:00")
        self.assertEqual(replay([changed, r], CUT)["groups"]["a"]["local_ids"], ["b"])
        self.assertEqual(
            replay([r, dict(r, stage="撤回")], CUT)["quarantine"][0][1], "ambiguous_snapshot"
        )

    def test_late_link_does_not_backdate(self):
        rows = episode(date(2026, 12, 20), "x")
        rows[0]["recorded"] = "2026-12-21T12:00:00+08:00"
        group = replay(rows, CUT, calendar())["groups"]["x"]
        self.assertEqual(group["primary_at"], rows[0]["recorded"])
        self.assertTrue(group["next_observation"].startswith("2026-12-22"))

    def test_repeat_capture_does_not_advance(self):
        r = policy(date(2026, 9, 30), "a", "预算", "seed")
        later = dict(r, recorded=CUT)
        self.assertEqual(replay([later, r], CUT), replay([r], CUT))

    def test_future_effective_separate(self):
        r = policy(date(2026, 9, 30), "a", "印发", "seed")
        g = replay([r], "2026-09-30T23:00:00+08:00")["groups"]["a"]
        self.assertLess(instant(g["signal_at"]), instant(g["records"][0]["effective"]))
        self.assertEqual(g["records"][0]["stage"], "印发")


class TestScenario(unittest.TestCase):
    def setUp(self):
        self.f = fixture()

    def test_cli_deterministic(self):
        v = run("demo")
        self.assertEqual(run("demo"), v)
        self.assertEqual(v["dataset"], "SYNTHETIC_ONLY")
        self.assertIsNone(v["probability"])
        self.assertEqual(v["facts"]["windows"]["7"]["transcripts"], 1)
        self.assertFalse(v["facts"]["windows"]["365"]["complete"])
        self.assertTrue(v["hypothesis"])

    def test_transcript_changes_narrative_only(self):
        before, after = [
            features(self.f, f"{ASOF[:10]}T19:{minute}:00+08:00")
            for minute in (46, 47)
        ]
        self.assertTrue(before["indicators"]["cycle"]["history"])
        self.assertEqual(before["indicators"], after["indicators"])
        self.assertEqual(before["windows"]["7"]["transcripts"], 0)
        self.assertEqual(after["windows"]["7"]["transcripts"], 1)

    def test_statistical_definitions(self):
        row = dict(series="density", unit="per_10000", scope="manufacturing",
                   denominator="employment", method="census")
        self.assertTrue(comparable([row, dict(row)]))
        for key in row:
            for value in ("different", None, "unknown"):
                self.assertFalse(comparable([row, dict(row, **{key: value})]))
        self.assertFalse(comparable([{"series": "density"}] * 2))

    def test_visible_definition_break(self):
        rows = [x for x in self.f["series"] if x["series"] == "cycle"]
        for x in rows:
            x.update(unit="points", scope="industry", denominator="fixed", method="v1")
        def cycle():
            return features(self.f, ASOF)["indicators"]["cycle"]
        history = cycle()["history"]
        for index, x in enumerate(history):
            x["value"] = index + 1
        self.assertEqual(cycle()["change"], 2)
        self.f["series"].append(dict(history[1], method="v2", vintage="2030-01-01T00:00:00+08:00"))
        self.assertEqual(cycle()["change"], 2)
        history[1]["denominator"] = "new"
        self.assertIsNone(cycle()["change"])

    def test_delayed_revision(self):
        revised = self.f["series"][12]
        self.assertEqual(revised["value"], -0.6)
        values = []
        for i in (103, 104):
            cut = self.f["sessions"][i][:10] + "T21:00:00+08:00"
            values.append(features(self.f, cut)["indicators"]["technology"]["history"][-1]["value"])
        self.assertNotEqual(values[0], values[1])
        self.assertEqual(values[1], -0.6)

    def test_future_mutations(self):
        before = scenario(self.f, ASOF)
        self.f["bars"][-1]["close"] = 999999
        self.f["events"][-1]["stage"] = "撤回"
        self.f["series"][-1]["value"] = -999
        self.assertEqual(scenario(self.f, ASOF), before)

    def test_missing_external_inputs(self):
        self.f["exposure"]["vintage"] = CUT
        result = scenario(self.f, ASOF)
        self.assertIsNone(result["rules"]["scenario"])
        self.assertIsNone(result["facts"]["exposure"])
        self.f["series"][0]["source"] = "https://www.sz.gov.cn/"
        self.assertRaises(ValueError, features, self.f, ASOF)

    def test_negative_not_assumed(self):
        result = scenario(self.f, ASOF)
        self.assertEqual(adjudicate(self.f, result, 20, ASOF)["state"], "pending")
        self.f["complete_through"] = ASOF
        self.assertIsNone(adjudicate(self.f, result, 20, CUT)["event"])

    def test_suspension_blocks_market_only(self):
        stamp = self.f["sessions"][59][:10] + "T21:00:00+08:00"
        r = adjudicate(self.f, scenario(self.f, stamp), 5, CUT)
        self.assertIn("停牌", r["blocked"])
        self.assertIsNone(r["excess"])
        self.assertIn(r["event"], (0, 1))

    def test_purge(self):
        rows = [
            {"seed": k, "end": t, "event": 1, "supporting": [doc]}
            for k, t, doc in [
                ("a", "2026-05-02T12:00:00+08:00", "x"),
                ("b", "2026-05-03T12:00:00+08:00", "x"),
                ("c", ASOF, "y"),
                ("d", "2026-05-02T12:00:00+08:00", "z"),
            ]
        ]
        self.assertEqual(purge(rows, {"seed": "d", "asof": ASOF}), rows[:1])

    def test_historical_brier_only(self):
        report = run("validate")["by_horizon"]["20"]
        rated = [
            r for r in report["folds"] if len(r["training_asofs"]) >= 5 and r["event"] is not None
        ]
        self.assertGreater(len(rated), 0)
        expected = sum((r["past_rate"] - r["event"]) ** 2 for r in rated) / len(rated)
        self.assertAlmostEqual(report["historical_frequency"]["brier"], expected)
        self.assertIsNone(report["comparison"]["scenario"]["brier"])

    def test_validate_entry(self):
        r = run("validate")
        self.assertFalse(r["integrated"])
        for report in r["by_horizon"].values():
            self.assertEqual(
                set(report["comparison"]), {"indicator_only", "event_only", "combined", "scenario"}
            )
            rows = {x["asof"]: x for x in report["folds"]}
            for row in rows.values():
                for ts in row["training_asofs"]:
                    self.assertLess(instant(rows[ts]["end"]), instant(row["asof"]))
                    self.assertNotEqual(row["seed"], rows[ts]["seed"])
        self.assertTrue(r["by_horizon"]["20"]["unresolved"])


if __name__ == "__main__":
    unittest.main()

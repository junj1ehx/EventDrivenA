import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from eventdrivena.cases import calendar, episode, fixture, policy
from eventdrivena.evidence import BASE, replay
from eventdrivena.scenario import scenario
from eventdrivena.watch import watchlist


class CommandTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "eventdrivena", *args],
            cwd=BASE.parent,
            capture_output=True,
            encoding="utf-8",
        )

    def test_default_and_input(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("海南自贸港开放", result.stdout)
        self.assertIn("交易日历不足", result.stdout)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "test.json"
            rows = json.loads((BASE / "observations.json").read_text(encoding="utf-8"))
            path.write_text(json.dumps(rows[:3]), encoding="utf-8-sig")
            args = ["--input", str(path), "--as-of", "2026-12-21T22:00:00+08:00"]
            result = self.invoke("audit", *args, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["dataset"], "USER_SUPPLIED_METADATA")
            self.assertEqual(len(data["groups"]), 1)
            self.assertEqual(len(data["watchlist"]), 1)
            self.assertIsNone(data["watchlist"][0]["market_effect"])
            for mode in ("demo", "validate"):
                self.assertEqual(self.invoke(mode, *args).returncode, 2)
            self.assertEqual(self.invoke("audit", "--input", str(path)).returncode, 2)
            path.write_text(json.dumps(fixture()["events"]), encoding="utf-8")
            self.assertEqual(self.invoke("audit", *args).returncode, 2)

    def test_watch_requires_new_original_after_seed(self):
        rows = episode(date(2026, 5, 12), "x")

        def plans(t):
            sessions = calendar()
            return watchlist(replay(rows, t, sessions), sessions)

        rows.append(
            dict(
                policy(date(2026, 5, 10), "old", "印发", "x"), recorded="2026-05-13T13:00:00+08:00"
            )
        )
        rows.append(policy(date(2026, 5, 15), "new", "印发", "x"))
        rows.append(policy(date(2026, 5, 17), "withdrawn", "撤回", "x"))
        self.assertEqual(plans("2026-05-12T19:30:00+08:00"), [])
        self.assertEqual(plans("2026-05-14T19:30:00+08:00")[0]["related_ids"], [])
        self.assertEqual(plans("2026-05-16T19:30:00+08:00")[0]["related_ids"], ["new"])
        self.assertIn("反证", plans("2026-05-18T19:30:00+08:00")[0]["status"])

    def test_real_data_blocked_from_demo(self):
        data = fixture()
        data["events"].append(
            json.loads((BASE / "observations.json").read_text(encoding="utf-8"))[0]
        )
        with self.assertRaisesRegex(ValueError, "mixed_events"):
            scenario(data, "2026-12-21T22:00:00+08:00")

    def test_no_implicit_timezone(self):
        p = self.invoke("audit", "--as-of", "2026-05-12T19:30:00")
        self.assertEqual(p.returncode, 2)
        self.assertIn("timezone_required", p.stderr)

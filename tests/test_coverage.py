import json
import subprocess
import sys
import unittest
from datetime import date

from eventdrivena.coverage import report

DAY = date(2024, 2, 29)
ROW = dict(
    episode_date=DAY.isoformat(),
    verified=True,
    program="新闻联播",
    url="https://tv.cctv.com/2024/03/01/VIDETEST.shtml",
    status="full",
    backtest_eligible=True,
)
DIRECTORY = dict(
    ROW, status="directory_only", url="https://cctv.cntv.cn/lm/xinwenlianbo/20240229.shtml"
)


class CoverageTests(unittest.TestCase):
    def test_upgrade(self):
        rows = [DIRECTORY, dict(ROW, status="partial"), ROW, ROW, dict(ROW, verified=False)]
        for ordered in [rows, rows[::-1]]:
            result = report(ordered, DAY, DAY)
            self.assertEqual(result["counts"]["full"], 1)
            self.assertEqual(result["backtest_eligible_days"], 0)

    def test_two_editions_one_episode_across_url_dates(self):
        early = dict(ROW, url="https://tv.cctv.com/2024/02/29/VIDETEST19.shtml")
        late = dict(ROW, url="https://tv.cctv.com/2024/03/01/VIDETEST21.shtml")
        result = report([early, late], DAY, date(2024, 3, 1))
        self.assertEqual(result["days"], {"2024-02-29": "full", "2024-03-01": "unexamined"})
        self.assertEqual(result["backtest_eligible_days"], 0)

    def test_directory(self):
        result = report([DIRECTORY], DAY, DAY)
        self.assertEqual(result["counts"]["directory_only"], 1)
        self.assertEqual(result["backtest_eligible_days"], 0)
        with self.assertRaises(ValueError):
            report([dict(DIRECTORY, status="full")], DAY, DAY)

    def test_boundaries(self):
        self.assertEqual(report([], DAY, DAY)["counts"]["unexamined"], 1)
        for value in ["", "2023-02-29"]:
            with self.assertRaises(ValueError):
                report([dict(ROW, episode_date=value)], DAY, DAY)
        with self.assertRaises(ValueError):
            report([], DAY, date(2024, 2, 28))

    def test_cli(self):
        rows = [
            ROW,
            dict(ROW, episode_date="2024-02-28"),
            dict(ROW, episode_date="2024-03-01", verified=False),
        ]
        raw = subprocess.check_output(
            [sys.executable, "-B", "-m", "eventdrivena.coverage", "2024-02-29", "2024-03-02", "-"],
            input=json.dumps(rows).encode(),
        )
        self.assertEqual(
            list(json.loads(raw)["days"].values()), ["full", "attempted_unverified", "unexamined"]
        )

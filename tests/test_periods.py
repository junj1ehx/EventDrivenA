import unittest

from eventdrivena.cases import ASOF, fixture
from eventdrivena.scenario import features, screen_periods


class PeriodTests(unittest.TestCase):
    def test_pmi_raw_label_collision(self):
        first = dict(source="https://www.stats.gov.cn/english/PressRelease/201602/t20160201_1314222.html",
                     vintage="2016-02-01T14:28:00+08:00", table=2, series="PMI",
                     raw_period="2015-January", row=1,
                     value=[48.4, 46.4, 49.6, 41.9, 48.0, 44.0, 47.4])
        last = dict(first, row=13, value=[46.9, 46.4, 49.0, 45.1, 44.6, 43.4, 44.4])
        for rows in ([first, last], [last, first]):
            self.assertEqual(screen_periods(rows), ([], [first, last]))
        other = [first, dict(first), dict(last, table=1),
                 dict(last, vintage="2016-02-02T14:28:00+08:00")]
        self.assertEqual(screen_periods(other), (other, []))

    def test_isolation_after_visibility_before_period_index(self):
        data = fixture()
        baseline = features(data, ASOF)
        row = baseline["indicators"]["cycle"]["history"][-1]
        duplicate = dict(row, value=99, recorded="2030-01-01T00:00:00+08:00")
        data["series"].append(duplicate)
        self.assertEqual(features(data, ASOF), baseline)
        duplicate["recorded"] = ASOF
        result = features(data, ASOF)
        self.assertCountEqual(result["period_conflicts"], [row, duplicate])
        history = result["indicators"]["cycle"]["history"]
        self.assertNotIn(row["period"], [x["period"] for x in history])

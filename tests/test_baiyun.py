from datetime import timedelta
from unittest import TestCase

from eventdrivena.cases import DATASET
from eventdrivena.evidence import instant, replay


def notice(number, section, page, issuer, stamp, parent=None):
    # The one-minute capture delay is synthetic, not a historical observation.
    published = "2026-" + stamp + "+08:00"
    return dict(id=number, key=number, parent=parent, topic="棠涌", kind="local",
                note="合成采集时间", dataset=DATASET, source=issuer,
                stage="印发" if parent else "草案", published=published,
                recorded=(instant(published) + timedelta(minutes=1)).isoformat(),
                url=f"https://www.by.gov.cn/zwgk/zdlyxxgkzl/zdxxgkzl/{section}/content/post_{page}.html")


LAND = "区土地开发中心"
PLAN = "区规划和自然资源分局（区林业局）"
ROWS = [
    notice("38", "zdbcazfaggxx", 10780303, LAND, "04-22T09:09:50"),
    notice("39", "zdbcazfaggxx", 10782164, LAND, "04-22T19:02:05"),
    notice("82", "zdggxx", 11046779, PLAN, "10-08T09:07:22", "38"),
    notice("83", "zdggxx", 11046786, PLAN, "10-08T09:07:25", "39"),
]


class Baiyun(TestCase):
    def test_stages_and_capture(self):
        early = replay(ROWS, ROWS[3]["published"])["groups"]
        self.assertEqual(set(early), {"38", "39"})
        self.assertFalse(any(g["local_ids"] for g in early.values()))
        first = replay(ROWS, ROWS[2]["recorded"])["groups"]
        self.assertEqual(set(first), {"38", "39", "82"})
        result = replay(ROWS, ROWS[3]["recorded"])
        self.assertFalse(result["quarantine"])
        groups = result["groups"]
        self.assertEqual({k: g["local_ids"] for k, g in groups.items() if g["local_ids"]},
                         {"82": ["82"], "83": ["83"]})
        self.assertEqual([groups[k]["records"][0]["parent"] for k in ("82", "83")], ["38", "39"])
        self.assertEqual({r for g in groups.values() for r in g["regions"]}, {"广州"})

    def test_reject(self):
        draft, _, final, _ = ROWS
        for bad in (dict(draft, source=PLAN), dict(final, source=LAND),
                    dict(final, source="白云融媒"), dict(final, origin="82"),
                    dict(draft, stage="印发"), dict(final, stage="落实"),
                    dict(final, url=final["url"].replace("post_", "post_fake")),
                    dict(final, url=final["url"].replace("zdggxx", "other")),
                    dict(final, source="白云融媒",
                         url="https://www.by.gov.cn/zwgk/zdlyxxgkzl/zfbzxxgkzl/zfbzxx/content/post_11022867.html")):
            with self.subTest(row=bad["url"]):
                result = replay([bad], ROWS[3]["recorded"])
                self.assertFalse(result["groups"])
                self.assertTrue(result["quarantine"])

    def test_repost_with_visible_original(self):
        original = ROWS[2]
        copy = dict(original, id="copy", origin="82",
                    url=original["url"].replace("11046779", "99999999"))
        result = replay([original, copy], original["recorded"])
        self.assertEqual(result["quarantine"], [["copy", "unapproved_origin"]])

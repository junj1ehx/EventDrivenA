"""合成验收序列，与真实网页观察分开。日历是上交所 2026 年例行安排。"""

import math
from datetime import date, datetime, time, timedelta

from eventdrivena.evidence import CN

SSE = "https://www.sse.com.cn/disclosure/announcement/general/c/c_20251222_10802507.shtml"
TOPIC = "示例产业设备改造"
DATASET = "SYNTHETIC_ONLY"
ASOF = "2026-11-03T21:00:00+08:00"


def calendar():
    days = [date(2026, 1, 1) + timedelta(days=n) for n in range(365)]
    breaks = [(101, 103), (215, 223), (404, 406), (501, 505), (619, 621), (925, 927), (1001, 1007)]
    return [
        datetime.combine(d, time(9, 30), CN).isoformat()
        for d in days
        if d.weekday() < 5 and not any(a <= d.month * 100 + d.day <= b for a, b in breaks)
    ]


def episode(day, tag):
    records = []
    for kind, hour, minute in [("catalog", 19, 0), ("clip", 19, 9), ("transcript", 19, 46)]:
        prefix = "news.cctv.com" if kind == "transcript" else "tv.cctv.com"
        code = "ARTI" if kind == "transcript" else "VIDE"
        t = datetime.combine(day, time(hour, minute), CN)
        records.append(
            {
                "id": tag + "-" + kind,
                "topic": TOPIC,
                "key": tag,
                "kind": kind,
                "url": f"https://{prefix}/{day:%Y/%m/%d}/{code}TEST{tag}{kind}.shtml",
                "source": "央视网",
                "program": "新闻联播",
                "note": "合成占位，网址不存在",
                "published": t.isoformat(),
                "recorded": (t + timedelta(minutes=1)).isoformat(),
                "signed": None,
                "revision": None,
                "effective": None,
                "stage": "表述",
                "episode": tag + "-catalog",
                "clip": tag + "-clip",
                "dataset": DATASET,
            }
        )
    return records


def policy(day, tag, stage, parent):
    t = datetime.combine(day, time(17), CN)
    return {
        "id": tag,
        "topic": TOPIC,
        "key": tag,
        "kind": "local",
        "stage": stage,
        "parent": parent,
        "url": f"https://www.sz.gov.cn/zfgb/2026/TEST{tag}.html",
        "source": "深圳市人民政府办公厅",
        "note": "合成占位，网址不存在",
        "signed": day.isoformat(),
        "published": t.isoformat(),
        "recorded": (t + timedelta(minutes=1)).isoformat(),
        "revision": None,
        "dataset": DATASET,
        "effective": (t + timedelta(days=5)).isoformat(),
    }


def fixture():
    events, indicators, bars = [], [], []
    sessions = calendar()
    for i, s in enumerate(sessions):
        dt = datetime.fromisoformat(s)
        stamp = dt.replace(hour=16, minute=0).isoformat()
        if i % 20 == 0:
            for name, val in [("cycle", math.sin(i / 32)), ("technology", math.cos(i / 27))]:
                indicators.append(
                    {
                        "domain": "statistics",
                        "series": name,
                        "value": round(val, 5),
                        "period": s[:10],
                        "published": stamp,
                        "recorded": stamp,
                        "vintage": stamp,
                        "source": "fixture://statistics/" + name,
                        "dataset": DATASET,
                    }
                )
        # 数据仅用于验证是否按时点选取修订版。
        if i == 104:
            indicators.append(dict(indicators[-1], value=-0.60, recorded=stamp, vintage=stamp))
        if i % 23 == 0 or i == 199:
            events.extend(episode(dt.date(), "seed" + str(i)))
        if i % 23 == 7 and (i // 23) % 3 != 1:
            events.append(policy(dt.date(), "notice" + str(i), "印发", "seed" + str(i - 7)))
        if i % 46 == 11 and (i // 23) % 3 != 1:
            events.append(policy(dt.date(), "fund" + str(i), "预算", "notice" + str(i - 4)))
        if i % 138 == 15:
            events.append(policy(dt.date(), "deliver" + str(i), "落实", "fund" + str(i - 4)))
        status = {60: "停牌", 100: "涨停限制", 135: "跌停限制"}.get(i, "可观察")
        sector = 100 + 0.03 * i + math.sin(i / 11)
        asset = 100 + 0.05 * i + 1.5 * math.sin(i / 8)
        bars.append(
            {
                "domain": "market",
                "session": s,
                "status": status,
                "recorded": stamp,
                "vintage": stamp,
                "source": "fixture://bars/EXAMPLE",
                "dataset": DATASET,
                "instrument": "EXAMPLE",
                "benchmark": "EXAMPLE_SECTOR",
                "adjustment": "synthetic_no_corporate_actions",
                "opening": asset,
                "close": asset + 0.15 * math.cos(i / 2),
                "sector_open": sector,
                "sector_close": sector + 0.1 * math.sin(i / 3),
            }
        )
    return {
        "dataset": DATASET,
        "sessions": sessions,
        "calendar_source": SSE,
        "events": events,
        "series": indicators,
        "bars": bars,
        "complete_through": sessions[-1][:10] + "T21:00:00+08:00",
        "exposure": {
            "instrument": "EXAMPLE",
            "sector": "示例设备",
            "region": "深圳",
            "topic": TOPIC,
            "supply_chain": "设备供应",
            "ownership": "未设定",
            "source": "fixture://exposure",
            "vintage": sessions[0],
        },
    }

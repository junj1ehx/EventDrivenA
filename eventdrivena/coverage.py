"""Count reviewed CCTV archive evidence by episode date, offline."""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from .evidence import website

LEVELS = ("unexamined", "attempted_unverified", "directory_only", "partial", "full")


def day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def reviewed_level(row, episode):
    level = row.get("status", "attempted_unverified")
    if level not in LEVELS:
        raise ValueError("unknown status")
    if level in LEVELS[:2] or row.get("verified") is not True:
        return level if level in LEVELS[:2] else "attempted_unverified"
    host, path = website(row.get("url"))
    if level == "directory_only":
        valid = host == "cctv.cntv.cn" and path == f"/lm/xinwenlianbo/{episode:%Y%m%d}.shtml"
    else:
        valid = host in {"tv.cctv.com", "news.cntv.cn"} and re.fullmatch(
            r"/[0-9]{4}/[0-9]{2}/[0-9]{2}/VIDE[A-Za-z0-9]+\.shtml", path
        )
    if not valid or row.get("program") != "新闻联播":
        raise ValueError("incompatible programme or evidence URL")
    return level


def report(rows, start, end):
    if start > end or not isinstance(rows, list):
        raise ValueError("expected ordered inclusive dates and a JSON array")
    days = {
        (start + timedelta(days=i)).isoformat(): LEVELS[0] for i in range((end - start).days + 1)
    }
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("expected an object per record")
        episode = day(row.get("episode_date"))
        if start <= episode <= end:
            key = episode.isoformat()
            days[key] = max(days[key], reviewed_level(row, episode), key=LEVELS.index)
    counts = Counter(days.values())
    # Only a separate historical-vintage audit can grant eligibility.
    return {
        "days": days,
        "counts": {k: counts[k] for k in LEVELS},
        "backtest_eligible_days": 0,
        "vintage_review": "not_performed",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=day)
    parser.add_argument("end", type=day)
    parser.add_argument("inputs", nargs="+", help="JSON object/array files or - for stdin")
    args = parser.parse_args()
    rows = []
    try:
        for name in args.inputs:
            raw = sys.stdin.buffer.read() if name == "-" else Path(name).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"))
            rows.extend(data if isinstance(data, list) else [data])
        print(json.dumps(report(rows, args.start, args.end), indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

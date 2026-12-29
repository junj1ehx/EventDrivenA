"""离线验收用。输入为人工核验的结构化记录，不下载网页。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

CN = timezone(timedelta(hours=8))
BASE = Path(__file__).resolve().parent
PHASES = ("表述", "草案", "印发", "预算", "落实", "撤回")
# 每一个域名均单独列出。未核到正式样本的站点暂不启用。
LOCAL = {
    "www.beijing.gov.cn": ("北京", "北京市人民政府", r"/zhengce/.*\.html"),
    "www.shanghai.gov.cn": ("上海", "上海市人民政府", r"/(?:nw\d+|\d+bgtwj)/.*\.html"),
    "www.jiangsu.gov.cn": ("江苏", "江苏省人民政府", r"/art/.*\.html"),
    "www.sz.gov.cn": ("深圳", "深圳市人民政府", r"/zfgb/.*\.html"),
    "www.gz.gov.cn": ("广州", "广州市人民政府", r"/attachment/.*\.pdf"),
    "www.gd.gov.cn": ("广东", "广东省人民政府", r"/(?:attachment/|gbfj/).*\.pdf"),
    "www.hainan.gov.cn": ("海南", "海南省人民政府", r"/hainan/.*\.pdf"),
    "sjrb.zj.gov.cn": ("浙江", "省地方金融监管局（省金融办）", r"/art/.*\.html"),
    "www.gdjct.gd.gov.cn": ("广东", "中共广东省纪律检查委员会", r"/ttxw/content/.*\.html"),
}
BAIYUN_NOTICES = {
    "zdbcazfaggxx": ("区土地开发中心", "草案"),
    "zdggxx": ("区规划和自然资源分局（区林业局）", "印发"),
}
CCTV = {"catalog": "tv.cctv.com", "clip": "tv.cctv.com", "transcript": "news.cctv.com"}
ISSUERS = {site: {name, name + "办公厅"} for site, (_, name, _) in LOCAL.items()}
ISSUERS["sjrb.zj.gov.cn"] = {"省地方金融监管局（省金融办）"}
ISSUERS["www.gdjct.gd.gov.cn"] = {"中共广东省纪律检查委员会", "广东省监察委员会"}


def instant(value, *, published=False):
    if not isinstance(value, str):
        raise ValueError("missing_time")
    if published and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return datetime.combine(date.fromisoformat(value) + timedelta(days=1), time(), CN)
    point = datetime.fromisoformat(value)
    if point.tzinfo is None:
        raise ValueError("timezone_required")
    return point.astimezone(CN)


def digest(record):
    data = json.dumps(
        record, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(data.encode()).hexdigest()


def website(url):
    if (
        not isinstance(url, str)
        or not url.isprintable()
        or re.search(r"[\s\\%#?]", url)
        or not url.isascii()
    ):
        raise ValueError("bad_url")
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.netloc != u.hostname:
        raise ValueError("bad_host")
    if set(u.path.split("/")) & {".", ".."} or "//" in u.path:
        raise ValueError("bad_path")
    return u.hostname, u.path


def adapt(r):
    for field in ("key", "id", "topic", "note"):
        if not isinstance(r.get(field), str) or not r[field].strip():
            raise ValueError("missing_" + field)
    for field in ("origin", "parent", "episode", "clip"):
        if r.get(field) is not None and (not isinstance(r[field], str) or not r[field].strip()):
            raise ValueError("bad_reference")
    if r.get("stage") not in PHASES:
        raise ValueError("unknown_stage")
    host, path = website(r.get("url"))
    kind = r.get("kind")
    if kind in CCTV:
        prefix = "ARTI" if kind == "transcript" else "VIDE"
        if host != CCTV[kind] or not re.fullmatch(
            r"/\d{4}/\d{2}/\d{2}/" + prefix + r"[A-Za-z0-9]+\.shtml", path
        ):
            raise ValueError("not_cctv_article")
        if r.get("source") not in {"央视网", "中央广播电视总台"} or r.get("origin"):
            raise ValueError("unapproved_origin")
        if kind == "transcript" and r.get("program") != "新闻联播":
            raise ValueError("not_xwlb")
        region = None
    elif kind == "local" and host == "www.by.gov.cn":
        match = re.fullmatch(
            r"/zwgk/zdlyxxgkzl/zdxxgkzl/([a-z]+)/content/post_[0-9]+\.html", path
        )
        if not match or match[1] not in BAIYUN_NOTICES:
            raise ValueError("not_policy_path")
        issuer, stage = BAIYUN_NOTICES[match[1]]
        if r.get("origin") or r.get("source") != issuer:
            raise ValueError("unapproved_origin")
        if r["stage"] != stage:
            raise ValueError("notice_stage_mismatch")
        region = "广州"
    elif kind == "local" and host in LOCAL:
        region, _, pattern = LOCAL[host]
        if not re.fullmatch(pattern, path):
            raise ValueError("not_policy_path")
        if not r.get("origin") and r.get("source") not in ISSUERS[host]:
            raise ValueError("unapproved_origin")
    else:
        raise ValueError("unknown_site_or_kind")
    pub = instant(r.get("published"), published=True)
    seen = instant(r.get("recorded"))
    if r.get("signed"):
        date.fromisoformat(r["signed"])
    if r.get("effective"):
        instant(r["effective"], published=True)
    rev = instant(r["revision"]) if r.get("revision") else None
    if len(r["published"]) == 10 and date.fromisoformat(r["published"]) > seen.date():
        raise ValueError("publication_after_capture")
    if len(r["published"]) > 10 and pub > seen:
        raise ValueError("publication_after_capture")
    if rev and (rev < pub or rev > seen):
        raise ValueError("revision_conflict")
    # 此验收工具不接收自行声明的历史快照豁免。
    visible = max(pub, seen, rev or seen)
    return {
        **r,
        "sha256_record": digest(r),
        "region": region,
        "visible": visible.isoformat(),
        "publication_bound": pub.isoformat(),
    }


def replay(records, asof, sessions=()):
    cutoff = instant(asof)
    opens = [instant(s) for s in sessions]
    if opens != sorted(set(opens)):
        raise ValueError("unsorted_or_duplicate_sessions")
    pending, rejected, latest = [], [], {}
    captures = {}
    # 先截断再做版本、来源和跨站判断，未来记录不得修改旧快照。
    for row in records:
        if not isinstance(row, dict):
            rejected.append([None, "invalid_record"])
            continue
        try:
            if instant(row.get("recorded")) > cutoff:
                continue
            url = row.get("url")
            if not isinstance(url, str):
                raise ValueError("bad_url")
            key = (url, row.get("key")) if row.get("kind") == "catalog" else (url, None)
            fingerprint = (key, digest({k: v for k, v in row.items() if k != "recorded"}))
            # 带修订时间的每版只采用最早一次同版本抓取。重复访问不重置信号。
            previous = captures.get(fingerprint)
            if not previous or instant(row["recorded"]) < instant(previous["recorded"]):
                captures[fingerprint] = row
        except (ValueError, TypeError) as exc:
            rejected.append([row.get("id"), str(exc)])
    for (key, _), row in captures.items():
        old = latest.get(key)
        if old is None or instant(row["recorded"]) > instant(old[0]["recorded"]):
            latest[key] = [row]
        elif instant(row["recorded"]) == instant(old[0]["recorded"]) and row not in old:
            old.append(row)
    for rows in latest.values():
        row = rows[0]
        try:
            if len(rows) != 1:
                raise ValueError("ambiguous_snapshot")
            record = adapt(row)
            if instant(record["visible"]) <= cutoff:
                pending.append(record)
        except (TypeError, ValueError) as exc:
            rejected.append([row.get("id"), str(exc)])
    unique = {}
    for r in pending:
        if r["id"] in unique:
            raise ValueError("duplicate_evidence_id")
        unique[r["id"]] = r
    groups = {}
    for r in sorted(pending, key=lambda x: (instant(x["visible"]), x["id"])):
        if r["kind"] == "transcript":
            refs = [(r.get("episode"), "catalog"), (r.get("clip"), "clip")]
            if not all(
                (s := unique.get(i))
                and s["kind"] == k
                and s["key"] == r["key"]
                and s["topic"] == r["topic"]
                and urlsplit(s["url"]).path[:12] == urlsplit(r["url"]).path[:12]
                for i, k in refs
            ):
                rejected.append([r["id"], "unlinked_xwlb"])
                continue
            linked_at = [unique[i]["visible"] for i, _ in refs]
            r = dict(r, visible=max([r["visible"], *linked_at], key=instant))
        if r.get("origin"):
            src = unique.get(r["origin"])
            if (
                not src
                or src["kind"] != "local"
                or src.get("origin")
                or not all(
                    src.get(k) == r.get(k) for k in ("source", "key", "topic", "stage", "effective")
                )
            ):
                rejected.append([r["id"], "unverified_repost"])
                continue
        group = groups.setdefault(
            r["key"], {"topic": r["topic"], "records": [], "primary": [], "local": []}
        )
        if group["topic"] != r["topic"]:
            raise ValueError("ambiguous_event_key")
        group["records"].append(r)
        if r.get("origin"):
            continue
        if r["kind"] == "transcript":
            group["primary"].append(r)
        if r["kind"] == "local" and r["stage"] in ("印发", "预算", "落实", "撤回"):
            if not any(
                (x["region"], x["stage"]) == (r["region"], r["stage"]) for x in group["local"]
            ):
                group["local"].append(r)
    for group in groups.values():
        sources = group["primary"] + group["local"]
        group["is_primary"] = bool(group["primary"])
        group["regions"] = sorted({r["region"] for r in group["local"]})
        group["primary_at"] = min(
            (r["visible"] for r in group["primary"]), default=None, key=instant
        )
        group["signal_at"] = min((r["visible"] for r in sources), default=None, key=instant)
        group["next_observation"] = next(
            (
                x.isoformat()
                for x in opens
                if sources
                and x.year == instant(group["signal_at"]).year
                and x > instant(group["signal_at"])
            ),
            None,
        )
        group["records"].sort(key=lambda rec: (instant(rec["publication_bound"]), rec["id"]))
        group["primary_ids"] = [r["id"] for r in group.pop("primary")]
        group["local_ids"] = [r["id"] for r in group.pop("local")]
    return {"asof": cutoff.isoformat(), "groups": groups, "quarantine": sorted(rejected, key=str)}

"""研究接口的离线契约，所有阈值和角色均为演示假设。"""

import json
from datetime import timedelta

from eventdrivena.cases import DATASET, TOPIC
from eventdrivena.evidence import instant, replay


def comparable(rows):
    """Require matching documented definitions, except legacy synthetic fixtures."""
    keys = ("series", "unit", "scope", "denominator", "method")
    if len(rows) < 2:
        return False
    if all(r.get("dataset") == DATASET and not any(k in r for k in keys[1:]) for r in rows):
        keys = ("series",)
    for key in keys:
        value = rows[0].get(key)
        if not isinstance(value, str) or value.strip().casefold() in {"", "unknown", "未知", "?"}:
            return False
        if any(r.get(key) != value for r in rows[1:]):
            return False
    return True


def screen_periods(rows):
    """Screen visible, unindexed rows. A value may be an ordered table row."""
    groups = {}
    for row in rows:
        key = (row["source"], instant(row["vintage"]), row.get("table"), row["series"],
               row.get("raw_period", row.get("period")))
        if not isinstance(key[-1], str) or not key[-1].strip():
            raise ValueError("missing_period_label")
        groups.setdefault(key, []).append(row)

    clean, conflicts = [], []
    for group in groups.values():
        if any(row["value"] != group[0]["value"] for row in group):
            conflicts.extend(group)
        else:
            clean.extend(group)
    conflicts.sort(key=lambda row: json.dumps(row, sort_keys=True))
    return clean, conflicts


def window_coverage(data, start, end):
    """Synthetic (start, end] window, with declared [start, end) gaps."""
    gaps = data.get("coverage_gaps", [])
    if data.get("dataset") != DATASET or not isinstance(gaps, list) or start >= end:
        raise ValueError("invalid_coverage")
    bounded = instant(data["sessions"][0]) <= start and end <= instant(data["complete_through"])
    covered = {"cctv": bounded, "local": bounded}
    # Timestamps have microsecond resolution. Exclude the left endpoint.
    first = start + timedelta(microseconds=1)
    for gap in gaps:
        if not isinstance(gap, dict) or gap.get("source") not in ("cctv", "local"):
            raise ValueError("invalid_gap_source")
        left, right = instant(gap.get("start")), instant(gap.get("end"))
        if left >= right:
            raise ValueError("invalid_gap_interval")
        if left <= end and right > first:
            covered[gap["source"]] = False
    return covered


def features(data, asof):
    if data.get("dataset") != DATASET:
        raise ValueError("此情景验收入口只接收合成数据")
    if any(x.get("dataset") != DATASET for x in data["events"]):
        raise ValueError("mixed_events")
    now = instant(asof)
    state = replay(data["events"], asof, data["sessions"])
    primary, local, graph = [], [], []
    for key, event in state["groups"].items():
        if event["topic"] != TOPIC:
            continue
        if event["primary_at"]:
            primary.append((instant(event["primary_at"]), key))
        for rec in event["records"]:
            if rec["id"] in event["primary_ids"] + event["local_ids"]:
                graph.append([rec["id"], "证明", key, rec["visible"]])
                graph.append([key, "涉及", TOPIC, rec["visible"]])
                if rec.get("parent") in state["groups"]:
                    graph.append([key, "推进自", rec["parent"], rec["visible"]])
            if rec["id"] in event["local_ids"]:
                local.append(rec)
    windows = {}
    for days in (7, 90, 365):
        start = now - timedelta(days=days)
        current = [r for r in local if instant(r["visible"]) > start]
        coverage = window_coverage(data, start, now)
        windows[str(days)] = {
            "transcripts": sum(t > start for t, k in primary),
            "regions": sorted({r["region"] for r in current if r["stage"] != "撤回"}),
            "steps": [[r["visible"], r["stage"], r["id"]] for r in current],
            "coverage": coverage,
            "complete": all(coverage.values()),
        }
    visible = []
    for x in data["series"]:
        if (
            x["domain"] != "statistics"
            or x["dataset"] != DATASET
            or x["source"] != "fixture://statistics/" + x["series"]
        ):
            raise ValueError("invalid_statistics_domain")
        if max(instant(x[v]) for v in ("published", "recorded", "vintage")) > now:
            continue
        visible.append(x)
    clean, conflicts = screen_periods(visible)
    latest = {}
    for x in clean:
        series = latest.setdefault(x["series"], {})
        old = series.get(x["period"])
        if not old or instant(x["vintage"]) > instant(old["vintage"]):
            series[x["period"]] = x
    indicators = {}
    for name in ("cycle", "technology"):
        values = sorted(latest.get(name, {}).values(), key=lambda x: x["period"])[-3:]
        slope = None
        if len(values) == 3 and comparable(values):
            slope = round(values[-1]["value"] - values[0]["value"], 6)
        indicators[name] = {
            "history": values,
            "change": slope,
            "state": "不足"
            if slope is None
            else "上升"
            if slope > 0
            else "下降"
            if slope < 0
            else "持平",
        }
    bars = {}
    for x in data["bars"]:
        if (
            x["domain"] != "market"
            or x["dataset"] != DATASET
            or x["source"] != "fixture://bars/EXAMPLE"
        ):
            raise ValueError("invalid_market_domain")
        if max(instant(x[v]) for v in ("session", "recorded", "vintage")) <= now:
            if x["session"] not in bars or instant(x["vintage"]) > instant(
                bars[x["session"]]["vintage"]
            ):
                bars[x["session"]] = x
    finished = [s for s in data["sessions"] if instant(s).replace(hour=16, minute=0) <= now][-21:]
    momentum = None
    if len(finished) == 21 and all(s in bars and bars[s]["status"] == "可观察" for s in finished):
        x, y = bars[finished[0]], bars[finished[-1]]
        momentum = round(y["close"] / x["close"] - y["sector_close"] / x["sector_close"], 8)
    exposure = data["exposure"]
    if instant(exposure["vintage"]) > now or exposure["topic"] != TOPIC:
        exposure = None
        momentum = None
    else:
        graph.append([TOPIC, "假设暴露", exposure["instrument"], exposure["vintage"]])
    latest_seed = max(primary, default=(None, None))[1]
    return {
        "primary": latest_seed,
        "windows": windows,
        "indicators": indicators,
        "momentum20": momentum,
        "exposure": exposure,
        "edges": graph,
        "quarantine": state["quarantine"],
        **({"period_conflicts": conflicts} if conflicts else {}),
    }


def scenario(data, asof):
    f = features(data, asof)
    w = f["windows"]
    event = w["7"]["transcripts"] > 0
    missing_event = not event and not w["7"]["coverage"]["cctv"]
    cancelled = any(step[1] == "撤回" for step in w["90"]["steps"])
    trend = f["indicators"]
    macro = trend["cycle"]["change"]
    tech = trend["technology"]["change"]
    momentum = f["momentum20"]
    reasons = []
    if not event:
        reasons.append("七日覆盖不足，联播事件未知" if missing_event else "七日内无可核验联播文字稿")
    if not w["90"]["complete"] or macro is None or tech is None:
        reasons.append("阶段轨迹或指标历史不足")
    if not f["exposure"] or momentum is None:
        reasons.append("缺少当时暴露或连续可观察的基线")
    if cancelled:
        reasons.append("地方政策已有撤回证据")
    eligible = not reasons
    supportive = eligible and bool(w["90"]["regions"]) and (macro > 0 or tech > 0)
    # 信号为二值规则及弃权。没有将角色数或模拟频率转换为概率。
    indicator_only = None if momentum is None else int(momentum > 0)
    event_only = None if missing_event and not cancelled else int(event and not cancelled)
    joined = None if event_only is None or indicator_only is None else int(event_only and indicator_only)
    overlay = int(supportive and joined) if eligible else None
    scores = {
        "indicator_only": indicator_only,
        "event_only": event_only,
        "combined": joined,
        "scenario": overlay,
    }
    sessions = [s for s in data["sessions"] if instant(s) > instant(asof)]
    deadlines = {str(h): sessions[h - 1][:10] if len(sessions) >= h else None for h in (1, 5, 20)}
    handoff = {
        "Fact": {"synthetic_only": True, "seed": f["primary"], "local_regions": w["90"]["regions"]},
        "Estimate": {
            "relative_momentum_20": momentum,
            "cycle_change": macro,
            "technology_change": tech,
        },
        "Assumption": "近7日联播优先，90日地区原发行动提供背景，阶段指标取最近三期。",
        "Interpretation": "允许追踪实施" if supportive else "依据不足或需要观察反证",
        "Catalyst": "有地方行动与指标支持" if supportive else "证据不足",
        "ThesisBreak": "撤回或在覆盖完整的20日窗内没有关联原发行动",
        "Unresolved": ["独立真实样本", "历史行业映射", "订单与财报传导", "来源覆盖率"],
    }
    return {
        "dataset": DATASET,
        "asof": asof,
        "topic": TOPIC,
        "facts": f,
        "deadlines": deadlines,
        "handoff": handoff,
        "rules": scores,
        "abstain": reasons,
        "hypothesis": "若地方延续执行，20个交易日内出现与种子关联的印发、预算或落实文件"
        if eligible
        else None,
        "roles": [
            ["政策观察", "联播文字稿触发，正式文件才确认推进", event],
            ["地方执行", "90日内存在独立原发行动", bool(w["90"]["regions"])],
            ["产业研究", "设备更新可能经采购传导至订单，需核实供应关系", f["exposure"] is not None],
            ["反证", "撤回或到期无已核实进展则否证；缺样本则未决", cancelled],
            ["复核", "同时保留指标基线、事件基线及两者组合", eligible],
        ],
        "alternatives": [
            ["推进", "印发→预算→落实，观察1—4季度订单与验收", "预算取消或订单未跟进"],
            ["延迟", "仅有表述，20个交易日无进展", "出现关联正式行动"],
            ["反转", "撤回或投入和采用指标同时转弱", "政策恢复且指标转强"],
        ],
        "long_term": "按三期经济与技术指标变化观察阶段，满365日再比较年度轨迹"
        if not w["365"]["complete"]
        else "对照年度证据轨迹与经济、技术指标",
        "impact": "独立观察未来1、5、20个交易日示例资产相对行业基准的窗口收益",
        "probability": None,
    }

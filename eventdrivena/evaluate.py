"""Walk-forward acceptance interface. Never emits a trade or a calibrated forecast."""

from statistics import mean

from eventdrivena.cases import DATASET
from eventdrivena.evidence import instant, replay
from eventdrivena.scenario import scenario, window_coverage
from eventdrivena.watch import first_possible_publication


def adjudicate(d, forecast, h, evaluated_at):
    start = instant(forecast["asof"])
    endday = forecast["deadlines"][str(h)]
    if not endday:
        return {"state": "calendar_exhausted"}
    end = instant(endday + "T21:00:00+08:00")
    if end > instant(evaluated_at):
        return {"state": "pending"}
    key = forecast["facts"]["primary"]
    resolved = replay(d["events"], end.isoformat())
    supporting = []
    for group in resolved["groups"].values():
        for r in group["records"]:
            if (
                key
                and r["id"] in group["local_ids"]
                and r.get("parent") == key
                and r["topic"] == forecast["topic"]
                and r["stage"] in {"印发", "预算", "落实"}
                and first_possible_publication(r) > start
                and start < instant(r["visible"]) <= end
            ):
                supporting.append(r["id"])
    # 仅在合成语料声明完整覆盖时才允许负标签。
    covered = window_coverage(d, start, end)["local"] and not resolved["quarantine"] and key
    label = 1 if supporting else 0 if covered else None
    sessions = [x for x in d["sessions"] if start < instant(x) <= end]
    bars = {}
    for b in d["bars"]:
        if b["session"] in sessions and max(instant(b[k]) for k in ("recorded", "vintage")) <= end:
            if b["session"] not in bars or instant(b["vintage"]) > instant(
                bars[b["session"]]["vintage"]
            ):
                bars[b["session"]] = b
    status = sorted({bars[s]["status"] if s in bars else "缺失" for s in sessions} - {"可观察"})
    if not forecast["facts"]["exposure"]:
        status.append("缺历史暴露")
    excess = None
    if not status:
        a, b = bars[sessions[0]], bars[sessions[-1]]
        excess = round(b["close"] / a["opening"] - b["sector_close"] / a["sector_open"], 8)
    return {
        "state": "mature",
        "event": label,
        "supporting": supporting,
        "excess": excess,
        "blocked": status,
        "start": sessions[0],
        "end": end.isoformat(),
    }


def purge(rows, current):
    # Never consult current outcome or current future evidence to select past examples.
    seen_keys, seen_docs, train = set(), set(), []
    for r in rows:
        if instant(r["end"]) >= instant(current["asof"]) or r["event"] is None:
            continue
        if (
            r["seed"] == current["seed"]
            or r["seed"] in seen_keys
            or seen_docs.intersection(r["supporting"])
        ):
            continue
        seen_keys.add(r["seed"])
        seen_docs.update(r["supporting"])
        train.append(r)
    return train


def metrics(rows, rule):
    valid = [r for r in rows if r["event"] is not None]
    assessed = [r for r in valid if r["rules"][rule] is not None]
    positives = [r for r in assessed if r["rules"][rule] == 1]
    tp = sum(r["event"] for r in positives)
    total = sum(r["event"] for r in assessed)
    market = [r["excess"] for r in rows if r["rules"][rule] == 1 and r["excess"] is not None]
    return {
        "labeled": len(valid),
        "assessed": len(assessed),
        "positive": len(positives),
        "coverage": len(assessed) / len(valid) if valid else None,
        "precision": tp / len(positives) if positives else None,
        "recall": tp / total if total else None,
        "brier": None,
        "brier_reason": "二值规则未拟合概率",
        "observable_windows": len(market),
        "synthetic_excess_mean": mean(market) if market else None,
        "interval": None,
        "interval_reason": "样本为合成且窗口可能重叠，不做统计推断",
    }


def walk_forward(d, evaluated_at):
    if d["dataset"] != DATASET:
        raise ValueError("synthetic_only")
    reports = {}
    forecasts = []
    for s in d["sessions"][20::5]:
        stamp = s[:10] + "T21:00:00+08:00"
        if instant(stamp) <= instant(evaluated_at):
            forecasts.append(scenario(d, stamp))
    for h in (1, 5, 20):
        rows, unresolved = [], []
        for f in forecasts:
            result = adjudicate(d, f, h, evaluated_at)
            if result["state"] != "mature":
                unresolved.append([f["asof"], result["state"]])
                continue
            row = dict(asof=f["asof"], seed=f["facts"]["primary"], rules=f["rules"], **result)
            train = purge(rows, row)
            row["training_asofs"] = [p["asof"] for p in train]
            row["past_rate"] = mean(p["event"] for p in train) if train else None
            rows.append(row)
        # Only an empirical historical-frequency benchmark may receive a Brier score.
        rated = [r for r in rows if r["event"] is not None and len(r["training_asofs"]) >= 5]
        reports[str(h)] = {
            "historical_frequency": {
                "count": len(rated),
                "brier": mean((r["past_rate"] - r["event"]) ** 2 for r in rated) if rated else None,
                "scope": "合成标签，至少五个已到期且去重的历史样本。仅检查计分流程。",
            },
            "folds": rows,
            "unresolved": unresolved,
            "comparison": {k: metrics(rows, k) for k in forecasts[0]["rules"]} if forecasts else {},
        }
    return {
        "dataset": DATASET,
        "evaluated_at": evaluated_at,
        "by_horizon": reports,
        "efficacy": "不可验证。合成样本仅验收数据流、标签和切分。",
    }

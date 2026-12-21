"""Falsifiable observation plans using only the records visible at the cutoff."""

from datetime import timedelta

from .evidence import instant


def first_possible_publication(row):
    bound = instant(row["publication_bound"])
    return bound - timedelta(days=1) if len(row["published"]) == 10 else bound


def watchlist(state, sessions):
    now = instant(state["asof"])
    groups = state["groups"]
    actions = [r for g in groups.values() for r in g["records"] if r["id"] in g["local_ids"]]
    plans = []
    for key, group in groups.items():
        if not group["is_primary"]:
            continue
        topic = group["topic"]
        start = instant(group["primary_at"])
        # Never roll an old event into the first day of an unrelated calendar.
        opens = [s for s in sessions if instant(s) > start] if start.year == 2026 else []
        due = {str(h): opens[h - 1][:10] if len(opens) >= h else None for h in (1, 5, 20)}
        end = instant(due["20"] + "T21:00:00+08:00") if due["20"] else None
        evidence = [
            r
            for r in actions
            if r["topic"] == topic
            and r.get("parent") == key
            and first_possible_publication(r) > start
            and instant(r["visible"]) > start
            and (not end or instant(r["visible"]) <= end)
            and instant(r["visible"]).year == start.year
        ]
        outcome = "观察中"
        if any(r["stage"] == "撤回" for r in evidence):
            outcome = "出现反证，需复核"
        elif evidence:
            outcome = "已观察到关联行动"
        elif not end:
            outcome = "交易日历不足，未决"
        elif now > end:
            outcome = "到期未见行动，资料覆盖不完整，未决"
        counts = {
            str(days): sum(
                g["is_primary"]
                and g["topic"] == topic
                and instant(g["primary_at"]) > now - timedelta(days=days)
                for g in groups.values()
            )
            for days in (7, 90, 365)
        }
        plans.append(
            {
                "seed": key,
                "topic": topic,
                "transcripts": group["primary_ids"],
                "visible_at": group["primary_at"],
                "deadlines": due,
                "observed_counts": counts,
                "hypothesis": f"“{topic}”在可见后20个交易日内出现地方正式印发、预算或落实文件。",
                "confirmation": "同主题的单独原发文号或行动 ID，parent 指向该联播内容组，且发生在观察窗内。",
                "falsifier": "关联文件撤回，或在完整覆盖的窗口结束时仍无行动。",
                "status": outcome,
                "related_ids": [r["id"] for r in evidence],
                "market_effect": None,
                "probability": None,
                "limitations": [
                    "只统计提交的元数据，缺少连续覆盖证明",
                    "缺少历史暴露和行情，弃权价格方向",
                ],
            }
        )
    return plans

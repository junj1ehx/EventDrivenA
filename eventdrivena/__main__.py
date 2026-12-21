"""Run from the repository root with python -m eventdrivena."""

import argparse
import json
import sys
from pathlib import Path

from .cases import ASOF, SSE, calendar, fixture
from .evaluate import walk_forward
from .evidence import BASE, digest, instant, replay
from .scenario import scenario
from .watch import watchlist


def run(args):
    if args.mode == "audit":
        src = args.input or BASE / "observations.json"
        observed = json.loads(src.read_text(encoding="utf-8-sig"))
        if not isinstance(observed, list) or not all(isinstance(r, dict) for r in observed):
            raise ValueError("输入应为证据对象组成的 JSON 数组")
        if any(row.get("dataset") == "SYNTHETIC_ONLY" for row in observed):
            raise ValueError("合成数据不可混入来源核验")
        if args.input and not args.as_of:
            raise ValueError("外部输入须显式指定 --as-of，防止误取未来版本")
        cutoff = args.as_of or max((r["recorded"] for r in observed), key=instant)
        result = replay(observed, cutoff, calendar())
        result["watchlist"] = watchlist(result, calendar())
        result.update(
            dataset="USER_SUPPLIED_METADATA" if args.input else "PUBLIC_METADATA_ONLY",
            inference="来源按提交记录核验。缺少历史首发存证和行情，观察假设待验证。",
            input_hash=digest(observed),
        )
    else:
        if args.input:
            raise ValueError("外部输入只用于 audit，禁止混入合成情景或验证样本")
        data = fixture()
        if args.mode == "demo":
            result = scenario(data, args.as_of or ASOF)
        else:
            result = walk_forward(data, args.as_of or "2026-12-21T21:00:00+08:00")
        result.update(input_hash=digest(data))
    result.update(integrated=False, calendar_source=SSE, calendar_year=2026)
    return result


def summary(r):
    if "groups" in r:
        yield f"官方来源核验 · {r['asof']} · {r['dataset']}"
        yield r["inference"]
        yield f"内容组 {len(r['groups'])}　隔离 {len(r['quarantine'])}"
        for group in r["groups"].values():
            category = (
                "联播文字稿"
                if group["is_primary"]
                else "地方行动"
                if group["local_ids"]
                else "仅供核对"
            )
            yield f"\n{group['topic']}　{category}　{len(group['records'])} 条记录"
            for rec in group["records"]:
                yield f"  {rec['id']} · {rec['source']} · {rec['published']}"
            yield "  首个观察时点　" + (group["next_observation"] or "无信号或超出日历")
        for plan in r["watchlist"]:
            yield "\n待验证假设　" + plan["hypothesis"]
            yield "  " + plan["status"] + "。不判断股价方向。"
            yield "  反证条件　" + plan["falsifier"]
        for item, reason in r["quarantine"]:
            yield f"隔离　{item} · {reason}"
    elif "facts" in r:
        yield f"合成情景演示 · {r['asof']} · 不输出概率或投资建议"
        yield r["topic"] + "　" + (r["hypothesis"] or "本期弃权")
        for reason in r["abstain"]:
            yield "  " + reason
        for days, w in r["facts"]["windows"].items():
            yield f"{days} 日　联播 {w['transcripts']} 组，地方 {len(w['regions'])} 个，" + (
                "覆盖完整" if w["complete"] else "历史不足"
            )
        for name, label in [("cycle", "经济阶段"), ("technology", "技术阶段")]:
            yield f"{label}　{r['facts']['indicators'][name]['state']}"
        for name, requirement, refutation in r["alternatives"]:
            yield f"{name}　{requirement}。反证条件为{refutation}。"
        yield "观察截止日　" + "　".join(
            f"{h} 日 {day or '超出日历'}" for h, day in r["deadlines"].items()
        )
        yield r["impact"]
    else:
        yield "合成走步验收 · " + r["evaluated_at"]
        yield r["efficacy"]
        for horizon, report in r["by_horizon"].items():
            yield f"{horizon} 日　已到期 {len(report['folds'])}，未决 {len(report['unresolved'])}"
            for name, row in report["comparison"].items():
                yield f"  {name}　评估 {row['assessed']}/{row['labeled']}，可观察正信号窗口 {row['observable_windows']}"
    yield "\n完整证据与记录摘要请用 --format json"


def main():
    parser = argparse.ArgumentParser(description="EventDrivenA · A 股事件研究离线回放")
    parser.add_argument("mode", nargs="?", choices=["audit", "demo", "validate"], default="audit")
    parser.add_argument("--input", type=Path, help="人工审核的本地 JSON 文件，仅适用于 audit")
    parser.add_argument("--as-of", help="ISO 8601 截止时点，需明确时区")
    parser.add_argument("--format", choices=["json", "text"], default="text")
    args = parser.parse_args()
    try:
        result = run(args)
        if args.format == "json":
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        else:
            print("\n".join(summary(result)))
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()

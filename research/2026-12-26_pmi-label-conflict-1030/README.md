# 同一张 PMI 表中两个 2015-January

2026-12-26 10:30 北京时间。国家统计局[英文发布](https://www.stats.gov.cn/english/PressRelease/201602/t20160201_1314222.html)页标 2016-02-01 14:28。本轮前序核查直接读取，实施复核时页面不可读。英文表 1 末行标 2016-January，表 2 第 1 和第 13 个数据行都标 2015-January，七列中六列不同。仅以标签作字典键将丢失一行。

本次直读[中文发布](https://www.stats.gov.cn/sj/zxfb/202302/t20230203_1899029.html)，页标 2016-02-01 09:00。按表 2 列顺序对照，英文首行与中文 2015 年 1 月七项吻合，英文末行与中文 2016 年 1 月七项吻合。数值相符只提供裁定线索。保留两条原始记录，未改期，也未把译文计成另一项观测。

## 复现与边界

1. 在仓库根运行 `python3 -B -m unittest tests.test_periods -v`。样例保留两组七列数值、页址、原标签及行号，页标仅作测试版本标识。
2. eventdrivena/scenario.py 的 screen_periods 接收尚未按期索引的结构化行。以 source、vintage、table、series、raw_period 分组。旧合成行无表号且以 period 作为原标签。多列表须按固定列序把整行传入 value。相同值不报冲突，跨表或版本分组独立，异值组全部隔离，冲突输出顺序不依赖输入顺序。
3. features 先过滤尚未可见的行，再检查冲突、选择版本。冲突原行随 period_conflicts 返回，剩余历史仍按原规则选择。人工裁定需另记依据、确认期和裁定时间，不可覆盖原行。未实现网页解析、持久化裁定或翻译自动匹配。
4. `python3 -B -m unittest discover -q` 通过 32 项，基线 30 项。分别运行 `python3 -B -m eventdrivena audit`、`demo`、`validate`，三个模式另加 `--format json` 各跑两次，逐字节一致。audit 只核验新闻元数据，另两项使用合成数据，真实表缺陷由独立回归样例验证。

[已研究的统计局版本](../2026-12-24_pmi-evidence-group-0330/README.md)不重复计数。新增 0，待补 147（宏观 72、央视 40、政策 26、实施与结果 9）。没有首版存证，真实回测合格 0，实际导入 0。

# EventDrivenA

面向大陆 A 股的离线事件研究工具。给定一个历史时点，核验当时可见的官方证据，提出带观察期限和反证条件的政策情景，再分别检查事件是否发生、市场是否有相对表现。

**当前状态**　独立研究原型。公开网页样本只用于核验来源和生成观察假设。情景与走步验证采用合成输入。尚未接入其他项目、实时行情或完整历史数据，无法推断真实预测能力。

## 第一次运行

在仓库根目录使用 Python 3.11 或以上版本。运行与测试只需标准库，无须联网、安装依赖或填入密钥。

```sh
python -m eventdrivena
python -m eventdrivena demo
python -m eventdrivena validate
python -m unittest discover -v
```

Windows 可将 `python` 换成 `py -3`，Linux 可用 `python3`。每个入口都支持 `--format json` 和带时区的 `--as-of`。不带子命令默认执行 `audit`。

| 入口 | 数据 | 输出 |
| --- | --- | --- |
| `audit` | 人工核对的网页元数据 | 原始链接、署名、独立内容组、隔离原因、观察时点、待验证事件 |
| `demo` | 确定性合成事件、指标和行情 | 时点证据图、7 / 90 / 365 日轨迹、经济与技术阶段、条件情景、弃权原因 |
| `validate` | 仅合成序列 | 1 / 5 / 20 个交易日的走步切分、事件标签、行业基准调整后的窗口观察、四组规则对照 |

## 复核一个样本

[联播目录](https://tv.cctv.com/2026/12/20/VIDEjKBW4FZufWLzmJGDJtSR261220.shtml)、[单条视频](https://tv.cctv.com/2026/12/20/VIDE4uNADwhrE7sAfIBRw5fY261220.shtml)和[独立文字稿](https://news.cctv.com/2026/12/20/ARTInI0FQ4GMNhIBisAO3Xsp261220.shtml)对同一海南主题的页面标注时间分别是 19:00、19:09 和 19:46。三条记录合为一个内容组，主指标只计文字稿一次。

这些网页的结构化记录在次日晚间才整理。本样本没有历史首发版本存证。以下第一条命令应返回空组，第二条可看到 4 个内容组和 2 条隔离记录。首次可观察时点为 12 月 22 日 09:30。20 个交易日的完整观察期超出当前日历，保持未决。

```sh
python -m eventdrivena audit --as-of 2026-12-20T20:00:00+08:00
python -m eventdrivena audit --as-of 2026-12-21T22:00:00+08:00 --format json
```

[广东政策页面](https://www.gdjct.gd.gov.cn/ttxw/content/mpost_212141.html)标注来源为南方日报，触发 `unapproved_origin`。另一条[上海文件](https://www.shanghai.gov.cn/202622bgtwj/20261125/10cf047d8d464dfca5a89aa9dbecc53d.html)只核实了落款，触发 `missing_time`。网址中的日期不用于填补发布时间。

## 使用自己的记录

按[输入示例](eventdrivena/observations.json)整理人工核验过的结构化元数据，保存在已忽略的 `local/` 目录。外部输入必须显式给出截止时间。

```sh
python -m eventdrivena audit --input local/evidence.json --as-of 2026-12-21T22:00:00+08:00 --format json
```

工具不会下载网页或验证文件提交者是否如实抄录署名。只有审核过原页的记录才能进入研究。请勿提交密钥、私人资料、未获授权的全文或行情数据。程序不连接交易系统，不下单，不推送。

[证据字段、推演规则与验证边界](docs/research.md) · [许可证](LICENSE)

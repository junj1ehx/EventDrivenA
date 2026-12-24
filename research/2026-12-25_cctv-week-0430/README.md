# 12 月 18–24 日新闻联播覆盖与政策去重

2026-12-25 04:30 批次，北京时间。A 为前序核查，读后钟表上界 04:28:16。B 为本次复核，读后钟表上界 04:29:46。两者均非服务器发布时间或精确抓取时间。以下默认 B 直读，标 A 的页面仅 A 直读成功。全期指官方全期页有分项目录，未验证视频或完整文字稿。

|节目日|全期页及页面标时|目录组数与核查限制|
|---|---|---|
|12-18|[19 点版](https://tv.cctv.com/2026/12/18/VIDE5iDEV45nMO0QWbQHE8CU261218.shtml)仅 A 检索见 19:00，[21 点版](https://tv.cctv.com/2026/12/18/VIDErYM3OVceYYDQ6NGW9eG2261218.shtml)页标 19:00|后者 16 组，标题与标时冲突，前者未确认|
|12-19|[19:00](https://tv.cctv.com/2026/12/19/VIDEOdXEDGIpSCKG2LdPqR2s261219.shtml)|10 组，国内、国际快讯各 8、3 条|
|12-20|[19:00](https://tv.cctv.com/2026/12/22/VIDEV6Jm745mfpw6Mr9wZQab261222.shtml)，[已知旧 ID](https://tv.cctv.com/2026/12/20/VIDEjKBW4FZufWLzmJGDJtSR261220.shtml)本批未读到|11 组，快讯 6、3 条。前者路径为 22 日，标题和标时均为 20 日，只归 20 日|
|12-21|[标题 21:00，页标 19:00](https://tv.cctv.com/2026/12/21/VIDEMRs0NwWwjMCP8U6f9CO6261221.shtml)|14 组，首播时刻未定|
|12-22|[19:00](https://tv.cctv.com/2026/12/22/VIDE4KM00uiHZGMxkqj5Gq3g261222.shtml)、[21 点版 21:47](https://tv.cctv.com/2026/12/22/VIDEycejPr7Kfm17HBNm5eTc261222.shtml)|14 组顺序一致，快讯 8、3 条|
|12-23|[19:00](https://tv.cctv.com/2026/12/23/VIDE3qMSEnrEFD5qZFP7MELH261223.shtml)、[21 点版 21:37，A](https://tv.cctv.com/2026/12/23/VIDEPHPVd8CzLCkhnmTq2Ahd261223.shtml)|14 组，快讯 8、4 条。A 核对顺序一致，标点有别|
|12-24|[19:00，A](https://tv.cctv.com/2026/12/24/VIDEUDZ1z7sClzWNVhOauml6261224.shtml)|13 组，快讯 6、4 条|

同日版本只贡献一个节目日，目录相似无法证明视频相同。[动态目录](https://tv.cctv.com/lm/xwlb/index.shtml?innovation=12111)在 A 检索与直读分别指向 20 和 19 日，排除出版本计数。

## 三个单条线索

- [23 日 19:22](https://tv.cctv.com/2026/12/23/VIDE4b9cGIRw63p4HKe6mNma261223.shtml)，截至 22 日以旧换新相关销售超过 2.4 万亿元、惠及超 3 亿人次。相关销售不能解释为净增量，未另列独立结果原件。
- [23 日 19:24](https://tv.cctv.com/2026/12/23/VIDEuZlUcNO3TqbciQFaaASJ261223.shtml)，第 10 项，数据赋能服务业行动。关联下列一个文件事件。
- [24 日 19:13，A](https://tv.cctv.com/2026/12/24/VIDEz5sk8gO4Hv0T8RXtU1Pz261224.shtml)，第 3 项，春节工作通知。只列叙事候选。

发改数据〔2026〕1801号落款 12 月 9 日，[国家发展改革委](https://www.ndrc.gov.cn/xwdt/tzgg/202612/t20261223_1410784.html)与[国家数据局](https://www.nda.gov.cn/sjj/zwgk/zcfb/1223/20261223113228045794802_mobile.html)两原发页均标 23 日，相差 14 个日历日。仅日期按 24 日零时作公布保守界限，不从网址提取时刻。[晋城](https://jcgov.gov.cn/dtxx/gnyw/202612/t20261223_2426198.shtml)23 日 14:32:13 署国家数据局官微，属于转载，地方落实计 0。[数据局转载央视新闻](https://www.nda.gov.cn/sjj/swdt/mtsy/1223/20261223220019602905969_pc.html)仅标 23 日，归入同一报道。无法据此确定中央原发与转述的精确先后。两原发、两转载、一条联播合为一个政策事件，报道不增加政策权重。

## 复算与待补录

运行 `python3 -B -m eventdrivena.coverage 2026-12-18 2026-12-24 -`，标准输入按上表节目日填写 episode_date、原址 url、program 新闻联播、全期 full 或单条 partial。仅成功直读对应的观察行设 verified 为真。B 的 14 页中 7 全期、2 单条直读成功，5 次失败保留未核。另一次用 B 成功全期及 A 的 24 日成功全期观察行计算合并覆盖，不修改失败记录。

|口径|full|partial|directory_only|attempted_unverified|unexamined|回测日|
|---|---:|---:|---:|---:|---:|---:|
|B|6|0|0|1（24 日）|0|0|
|A 与 B 合并|7|0|0|0|0|0|

11 个全期网址加 3 个单条，剔除 20 日旧 ID 后新增 13 个央视候选，其中 9 全期、3 单条至少一次直读，另 18 日 19 点版 1 个仅检索待核。按独立原发页面计，政策新增 2 页对应 1 件。转载只作溯源。原 103 加 15 共 118 个待补候选（宏观 65、央视 30、政策页面 21、结果 2），未实际导入。

24 日材料的前瞻观察最早考虑 25 日，取核查上界、可审计版本持久化时间和保守公布界限之最晚值，再对齐合法行情的下一可观察交易时点。若持久化更晚则顺延。首版未验证，禁止回填到晚间页标，未启动市场实验。

新增合成跨日网址双版本测试。运行 `python3 -B -m unittest discover -q`，原 27 项和新增 1 项均通过，产品逻辑不变。

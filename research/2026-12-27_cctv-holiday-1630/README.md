# 中秋休市前后的八天联播

2021-09-20 至 27，按节目日固定取样。2026-12-27 北京时间 16:33:21 至 16:33:40 完成本批原页读取，记录的是请求前后钟表界限。下表时间为央视网页标注，不能证明首播或当晚已捕获。

|节目日及原页|标题 / 页标|覆盖|可见主组|国内 / 国际快讯子项|假定晚间已知后下一会话|
|---|---|---|---:|---|---|
|[09-20](https://tv.cctv.com/2021/09/20/VIDEM0aRR0sRE4dou0pYtSvM210920.shtml)|21:00 / 21:43|full|23|10 / 3|09-22|
|[09-21](https://tv.cctv.com/2021/09/21/VIDEwucsKIcgMRPaaVnnSn1a210921.shtml)|19:00 / 19:00|full|17|5 / 2|09-22|
|[09-22](https://tv.cctv.com/2021/09/22/VIDEDCBrf1u44SKR5m5Hbpha210922.shtml)|21:00 / 19:00|full|17|5 / 4|09-23|
|[09-23](https://tv.cctv.com/2021/09/23/VIDEjyJ0IdzFU7EDQcNAnaI8210923.shtml)|21:00 / 21:42|full|17|11 / 2|09-24|
|[09-24](https://tv.cctv.com/2021/09/24/VIDEFrJsOQAqyhqM3FouEsq9210924.shtml)|21:00 / 21:39|full|21|11 / 2|09-27|
|[09-25](https://tv.cctv.com/2021/09/25/VIDENUzQuM75VY1jEBChWu4L210925.shtml)|国内快讯 / 19:36|partial|未知|14 / 未知|09-27|
|[09-26](https://tv.cctv.com/2021/09/26/VIDEx4GqSa1lZjJ7yMCc1Skl210926.shtml)|21:00 / 21:51|full|至少 19|至少 18 / 未知|09-27|
|[09-27](https://tv.cctv.com/2021/09/27/VIDESwxLgDJaXQRR1a42Or6C210927.shtml)|21:00 / 19:00|full|19|15 / 未列|09-28|

八页均直接读取。full 表示验证了全期节目页及分项目录，不保证文字无截断或逐帧核过视频。只数第一份目录的顶层编号，括号子项另计。26 日可见目录止于第 19 组第 18 子项的分号，不能确认末尾完整。25 日未找到可核全期，片段不升级。22、27 日标题和页标冲突，不推定播出时刻。

## 四条独立线索

- [外交部原文](https://www.mfa.gov.cn/web/ziliao_674904/zyjh_674906/202109/t20210922_9585660.shtml)讲话日期 09-21，网页 09-22 09:01。境外新建煤电承诺与 22 日联播回顾归为同一事件，不能外推境内供电。即使早于 09:30，仍缺当时版本和开盘前持久化证明。
- 23 日国内快讯第 4 项为碳监测试点预告。[生态环境部同日视频](https://www.mee.gov.cn/ywdt/spxw/202109/t20210923_952715.shtml)署央视网，不新增政策。[2022-05-26 部委发布会](https://www.mee.gov.cn/ywdt/xwfb/202205/t20220526_983531.shtml)回顾 2021 年区域、城市、重点行业试点进展，仅作后续定性实施证据，未证实减排量。
- 25 日国内快讯第 4 项为东北发电供热用煤补签 680 万吨，中长期合同占用煤量达 100%。[国家发改委运行局](https://www.ndrc.gov.cn/fzggw/jgsj/yxj/sjdt/202110/t20211011_1298905.html)10-11 回顾签约及十一假期其他地区推进，日期精度仅日，保守界限 10-12 零时。仅新增后续进展，不把签约当履约，不向 25 日回填。
- 26 日国内快讯第一项为交通运输新基建七项行动。[交通运输部文件](https://xxgk.mot.gov.cn/2020/jigou/zhghs/202109/t20210923_3619709.html)本次直读失败，前序线索为 08-31 成文、09-23 公开，若核实则日期界限为 09-24 零时。暂不计原件，不把报道日当政策首发或投产日。

## 对齐及复现

[上交所中秋公告](https://www.sse.com.cn/disclosure/announcement/general/c/c_20210909_5585128.shtml)与[全年安排](https://www.sse.com.cn/disclosure/dealinstruc/closed/c/c_20201224_5286951.shtml)直读确认 19–21 日休市、22 日恢复，26 日周日调休仍休市。[深交所通知](https://www.szse.cn/disclosure/notice/general/t20201224_583950.html)未能直读，未独立验证深圳。日历只作辅助。上表使用 22、23、24、27、28 日 09:30 的示例会话，选择严格晚于可见时刻的首个会话。不同事件共用观察时点仍保留独立标识，不合成方向或假定成交。

在仓库根运行 `python3 -B -m eventdrivena.coverage 2021-09-20 2021-09-27 -`，标准输入为上表八行的 JSON 数组，每行用 episode_date（完整日期）、url、program（新闻联播）、status 和 verified（原页已核为 true）。结果 full 7、partial 1、directory_only 0、attempted_unverified 0、unexamined 0，历史合格 0。

新增合成测试 test_holiday_sessions_keep_independent_events，八个独立事件对齐五个会话。运行 `python3 -B -m unittest discover -q` 共 33 项通过，`python3 -B -m eventdrivena` 的 audit、demo、validate 均成功。产品逻辑未变。

新增宏观 0、联播 8、政策 1（外交部原文）、实施 2（发改委和生态环境部后续进展），待补 225 + 11 = 236（120、66、35、15）。未导入，未取得历史首版或行情，真实回测资格为零。

# 历史榜单数据（导入）

只导入许可明确、可再分发的榜单元数据历史快照；简介与封面在导入时丢弃。
字段与每日快照一致：`date,source,board,rank,title,author,category,tags,followers,views,rating,chapters,url`（fanqie 的 followers=在读）。按月分片 CSV。导入脚本：`import_history.py`。

| 目录 | 来源 | 许可 | 覆盖 | 行数 |
|---|---|---|---|---|
| `fanqie-rank-tracker/` | wen1701/FanqieRankTracker，番茄女频新书榜 | MIT（README License 节声明，无单独 LICENSE 文件） | 2026-04-11 .. 2026-12-10，235 天 | 84,460 |
| `fanqie-all-rank-tracker/` | Lisiyan-Cheer/FanqieAllRankTracker，番茄女频阅读/男频新书/男频阅读榜 | MIT（仓库 LICENSE 文件） | 2026-07-10 .. 2026-11-26，139 天 | 208,635 |

注：fanqie-rank-tracker 首日（2026-04-10）上游书名字段为排名数字，360 行已剔除；fanqie-all-rank-tracker 的女频新书榜与前一源重叠，未重复导入。另有单日种子快照见 `data/seed/`（WindXRan/fanqie-radar，MIT，2026-09-06，740 条）。

## 因许可放弃（仅记录参考链接，不再分发）

- Royal Road Rising Stars History（https://rst.doomlabs.net/llms.txt）：2023-09 起半小时快照，但未声明数据许可证，不导入。
- sleeping-ai/wattpad-small（Hugging Face）：非商用研究限定、禁止复制分享，且含正文与封面，不导入。
- Hugging Face/GitHub 各类小说正文语料包：多无许可证，或上传者无权授权他人作品，不导入。
- GuoFeng-Webnovel：非商用研究、禁止再分发，不导入。
- 起点/晋江/纵横/刺猬猫/GoodNovel/Novel Updates：未找到许可明确的历史榜单归档，靠本仓库每日采集积累。

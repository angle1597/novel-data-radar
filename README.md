# novel-data-radar

自动搜集多平台小说榜单**元数据**快照，用于题材热度、书名结构、品类趋势参考。每日数千条。

## 合规边界（红线）

- 只存元数据：书名、作者、品类/标签、榜单排名、在读/收藏/评分/章节数、公开链接。
- **不下载、不存储小说正文、简介全文、封面图。** 上游字段含简介/封面时在采集器里白名单过滤丢弃。
- 只访问公开榜单页面/接口，限速（请求间隔 0.5–2 秒，每日一次），不绕验证码、登录墙、付费墙、字体反爬；被站点拒绝（403/断连）时记录错误、不对抗。
- 数据仅作选题与趋势统计参考，不复用他人文本。

## 数据源（2026-12-11 核实）

| source | 内容 | 方式 / 状态 |
|---|---|---|
| fanqie | 番茄女频新书榜 18 品类 × Top20（360） | 公开元数据快照 wen1701/FanqieRankTracker，白名单取字段。番茄官网榜单页书名经字体混淆，不做解码绕过；男频/阅读榜见下方种子数据 |
| wattpad | Wattpad Hot 总榜 + 21 分类榜，每榜分页约 100 条（约 2200） | 公开接口，仅请求元数据字段 |
| qidian | 起点月票/畅销/新人作者/阅读指数/更新榜 + 月票·畅销分品类榜（约 660） | 移动端公开榜单页 SSR 数据，白名单取字段（简介丢弃） |
| jjwxc | 晋江千字金榜（约 200） | 公开 topten 页；站点响应慢，超时则记录错误 |
| zongheng | 纵横月票等榜单（约 100） | 公开排行榜页 SSR 数据 |
| ciweimao | 刺猬猫月票/点击/收藏等 9 榜（约 90） | 公开 rank-index 页 |
| goodnovel | GoodNovel Best Rated 总榜 + 7 分类（约 78） | 公开 rankings 页 |
| royalroad | Royal Road Best Rated / Trending | 公开榜单页；部分出口 IP 403，记录错误 |
| scribblehub | Scribble Hub Series Ranking | 公开榜单页；部分出口 IP 403，记录错误 |
| novelupdates | Novel Updates Series Ranking（总榜+月榜） | 公开榜单页；部分出口 IP 403，Actions 环境曾成功 |
| qimao | 七猫排行榜 | **失败**：服务器断开连接（2026-12-11 核实），每日重试一次并记录 |
| webnovel | Webnovel Power Ranking | **失败**：403（2026-12-11 核实），每日重试一次并记录 |

各源 robots.txt 已核查（2026-12-11）：fanqienovel / jjwxc 全站 Allow；wattpad 未禁 /api/v3；m.qidian 仅禁搜索与静态资源；ciweimao / webnovel / goodnovel 榜单路径未禁；zongheng 无 robots.txt。

## 历史种子数据（现成数据导入）

`data/seed/fanqie-radar-2026-09-06/`：导入 WindXRan/fanqie-radar（**MIT License**）2026-09-06 快照，番茄女频/男频 × 阅读榜/新书榜共 **740 条**元数据，简介与封面已丢弃，来源与许可见该目录 `SOURCE.md`，导入脚本 `import_seed.py`。

`data/history/`：历史榜单导入共 **293,095 条**（导入脚本 `import_history.py`，索引与放弃清单见 `data/history/README.md`）：

- `fanqie-rank-tracker/`：wen1701/FanqieRankTracker（MIT，README License 节声明）番茄女频新书榜 2026-04-11..2026-12-10，84,460 条。
- `fanqie-all-rank-tracker/`：Lisiyan-Cheer/FanqieAllRankTracker（MIT LICENSE 文件）番茄女频阅读/男频新书/男频阅读榜 2026-07-10..2026-11-26，208,635 条。

未导入：无许可证声明的历史归档（如 Royal Road Rising Stars History）、非商用/禁再分发数据集、一切小说正文语料包（上传者无权授权他人作品），清单见 `data/history/README.md`。

## 数据格式

`data/YYYY-MM-DD/`（Asia/Shanghai 日期）下：

- `rankings.csv` / `rankings.jsonl`：字段 `date,source,board,rank,title,author,category,tags,followers,views,rating,chapters,url`
  - `followers` 语义随源：fanqie=在读，wattpad=投票，qidian=榜单票数（月票等），jjwxc=作品积分，zongheng=月票，ciweimao=月票，novelupdates=读者数。
  - `tags` 中 qidian/ciweimao/zongheng 为字数标签。
- `summary.json`：当日总量、各源行数、错误记录。

## 运行

```bash
TZ=Asia/Shanghai python3 collect.py            # 全量，仅标准库
python3 collect.py qidian wattpad              # 单源测试（不写快照）
```

GitHub Actions 每日 08:17（Asia/Shanghai）自动运行并提交当日快照，也可手动触发（workflow_dispatch）。无新数据时不提交、失败不刷屏。

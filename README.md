# novel-data-radar

自动搜集小说榜单**元数据**快照，用于题材热度、书名结构、品类趋势参考。

## 合规边界（红线）

- 只存元数据：书名、作者、品类/标签、榜单排名、在读/收藏/评分/章节数、公开链接。
- **不下载、不存储小说正文、简介全文、封面图。** 上游字段含简介/封面时在采集器里白名单过滤丢弃。
- 只访问公开榜单页面/接口，限速（源间间隔 2 秒，每日一次），不绕验证码、登录墙、付费墙；被站点拒绝（403）时记录错误、不对抗。
- 数据仅作选题与趋势统计参考，不复用他人文本。

## 数据源

| source | 内容 | 方式 |
|---|---|---|
| fanqie | 番茄男频+女频 × 新书榜+阅读榜 × 全部品类（约19+18个）× Top30，约2100+行（书名/作者/品类/在读/字数/连载状态） | 番茄网页版公开榜单接口（与榜单页同源），白名单取字段；书名防爬字形用公开对照表 ying-ck/fanqienovel-downloader charset.json 运行时解码 |
| wattpad | Wattpad Hot 榜（书名/作者/品类/标签/阅读/投票/章节数） | 公开接口，仅请求元数据字段 |
| royalroad | Royal Road Best Rated / Trending（关注/阅读/章节数） | 公开榜单页 |
| scribblehub | Scribble Hub Series Ranking（评分/阅读/收藏/章节数） | 公开榜单页 |
| novelupdates | Novel Updates Series Ranking（语言/评分/读者/章节数） | 公开榜单页 |

注：royalroad / scribblehub / novelupdates 对部分出口 IP 返回 403，采集器会记录错误并继续其余源；Actions 环境能否访问以运行日志与 `summary.json` 为准。

## 数据格式

`data/YYYY-MM-DD/`（Asia/Shanghai 日期）下：

- `rankings.csv` / `rankings.jsonl`：字段 `date,source,board,rank,title,author,category,tags,followers,views,rating,chapters,url,words,status`
  - fanqie 的 `board` 形如 `male_new:历史古代`（male/female × new 新书榜/read 阅读榜）；`followers` 为在读数，`words` 为字数，`status` 为连载/完结；wattpad 的 `followers` 为投票数、`views` 为阅读数。
- `summary.json`：当日总量、各源行数、错误记录。

## 运行

```bash
TZ=Asia/Shanghai python3 collect.py   # 仅标准库，无需安装依赖
```

GitHub Actions 每日 08:17（Asia/Shanghai）自动运行并提交当日快照，也可手动触发（workflow_dispatch）。无新数据时不提交、失败不刷屏。

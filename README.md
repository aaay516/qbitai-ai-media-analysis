# 量子位 AI 媒体资讯分析

**爬虫采集 → Pandas 清洗 → 大模型（LLM）批量打标 → 人工抽检 → Pandas / jieba 分析 → 可视化报告**

从量子位（qbitai.com）采集 2026-04 ~ 2026-12 的 **2146 篇** AI 文章，调用 DeepSeek API 为每篇文章打 4 个标签（主题 / 技术方向 / 涉及公司 / 是否 Agent 相关），人工抽检 20 篇得到字段级一致率 **96.2%**，再用 Pandas + jieba 做趋势与分布分析（并用 SQL 复核核心指标），输出 5 张图和 1 份分析报告。

![周发文量趋势](results/fig1_weekly_trend.png)

## 核心结果

- **数据**：2146 篇，2026-04-13 ~ 2026-12-23（37 周），约 686 万字
- **标注**：2146/2146 成功；人工抽检 20 篇 × 4 字段，字段级一致率 **96.2%**（77/80）
- **技术方向**：大模型 60.5% ｜ **Agent 36.3%** ｜ 具身智能 27.4% ｜ 多模态 26.1% ｜ 芯片/算力 14.7% ｜ AI4Science 7.1%
- **主题**：产品发布 30.4% ｜ 模型发布 16.7% ｜ 活动 13.5% ｜ 论文解读 8.5% ｜ 行业报告 6.2% ｜ 融资 6.2%
- **公司 Top1**：**OpenAI**（297 篇，13.8%），其后 Anthropic 240、谷歌 173、英伟达 169、阿里 156
- **趋势**：Agent 月度占比全年在 32.8%–42.8% 稳定波动；AI4Science 从 4 月 1.6% 升至 12 月 14.2%；产品发布类文章 52.5% 涉及 Agent，模型发布仅 27.7%

完整分析见 [report.md](report.md)。

## 结果预览

| | |
|---|---|
| ![主题分布](results/fig2_topic_dist.png) | ![技术方向](results/fig3_tech_direction.png) |
| ![公司 Top10](results/fig4_company_top10.png) | 热词 Top10：AI、模型、数据、机器人、Agent、训练、生成、算力、物理、视频 |

![月度走势](results/fig5_monthly_trend.png)

## 目录结构

```
.
├── src/
│   ├── probe_sitemap.py      # 第 1 步：确认 sitemap 可访问（探测）
│   ├── get_urls.py           # 第 2 步：从 post-9/10 sitemap 提取并去重 URL → data/urls.txt
│   ├── scrape_articles.py    # 第 3 步：抓文章详情页（UA、1s 限速、重试、断点续爬）→ data/articles.csv
│   ├── clean_data.py         # 第 4 步：Pandas 清洗 + 特征列 → data/articles_clean.csv
│   ├── label_articles.py     # 第 5 步：DeepSeek 批量打标（JSON 输出，8 线程并发，断点续打）→ data/labels.csv
│   ├── sample_check.py       # 第 6 步：随机抽 20 篇生成人工核对清单 → results/check_20.md
│   ├── check_agreement.py    #          读取核对结果算一致率 → results/check_20_result.md
│   ├── analyze.py            # 第 7 步：Pandas + jieba 分析 → results/*.csv
│   ├── analyze_trends.py     # 加强分析：月度走势 + 主题 × Agent / 主题 × 标题特征 → results/*.csv
│   ├── make_charts.py        # 第 8 步：matplotlib 5 张图 → results/fig*.png
│   ├── company_aliases.py    # 公司别名归一表（analyze.py 与入库脚本共用）
│   ├── export_to_sqlite.py   # 加强分析：4 张表导入 SQLite → data/qbitai.db
│   ├── run_sql.py            # 加强分析：执行 sql/analysis.sql → results/sql_results.txt
│   └── data_quality.py       # 加强分析：数据质量检查 → results/data_quality_report.md
├── sql/
│   └── analysis.sql          # SQL 版核心指标（8 组查询，与 Pandas 结果一致；语法与 MySQL 通用）
├── results/                  # 图表、聚合结果表、抽检记录、SQL 结果、数据质量报告
├── report.md                 # 分析报告
├── requirements.txt
└── data/                     # 本地数据（含文章全文，已被 .gitignore 忽略，不进仓库）
```

## 快速开始

```bash
python -m pip install -r requirements.txt
```

在项目根目录创建 `.env`（不提交）：

```
DEEPSEEK_API_KEY=sk-你的key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

```bash
python src/get_urls.py                    # 2174 个文章 URL → data/urls.txt
python src/scrape_articles.py --limit 5   # 先试 5 篇验证解析
python src/scrape_articles.py             # 全量抓取（约 50 分钟，可 Ctrl+C 后重跑续爬）
python src/clean_data.py                  # 清洗 → 2146 篇
python src/label_articles.py --limit 5    # 先试 5 篇验证接口与输出格式
python src/label_articles.py              # 全量打标（约 3 分钟，8 线程并发）
python src/sample_check.py                # 生成 results/check_20.md，人工把错的 ✅ 改 ❌
python src/check_agreement.py             # 算一致率
python src/analyze.py                     # 分析 → results/*.csv
python src/analyze_trends.py              # 月度走势 + 交叉分析 → results/*.csv
python src/make_charts.py                 # 画 5 张图
python src/export_to_sqlite.py            # 文章 + 标签入库 SQLite → data/qbitai.db
python src/run_sql.py                     # 用 SQL 复核核心指标 → results/sql_results.txt
python src/data_quality.py                # 数据质量检查 → results/data_quality_report.md
```

### 增量更新（每天想追新文章时）

```bash
python src/get_urls.py                     # 重新读 sitemap，拿到最新 URL 列表
python src/scrape_articles.py --dry-run    # 先看会新抓多少篇（校验 robots + 跳过已抓的）
python src/scrape_articles.py              # 只抓新增文章（自动跳过已抓过的，新记录带 crawled_at）
python src/clean_data.py && python src/label_articles.py && python src/analyze.py && python src/make_charts.py
```

`scrape_articles.py` 抓取前会用 `urllib.robotparser` 按 `robots.txt` 自动校验每个 URL，被禁止的直接跳过。

## SQL 复核（SQLite）

`sql/analysis.sql` 用 8 组查询重算核心指标（周趋势、主题分布、技术方向占比、公司 Top10、标题特征、Agent 两种口径、月度 Agent 占比、主题 × Agent），**结果与 Pandas 版完全一致**，两种工具互相印证。

数据库 `data/qbitai.db` 由 `src/export_to_sqlite.py` 生成（也用 `.gitignore` 忽略，可随时重建），4 张表：

| 表 | 粒度 | 说明 |
|---|---|---|
| `articles` | 一篇文章一行 | url 主键；title / publish_date / tags / word_count / week / title_len |
| `labels` | 一篇文章一行 | url 主键；topic / is_agent_related |
| `article_tech` | 一篇文章 × 一个方向 | 把 `大模型\|Agent` 这类多值字段拆成"一行一个值" |
| `article_company` | 一篇文章 × 一个公司 | 同上，并入别名归一（阿里巴巴→阿里、Google→谷歌…） |

SQL 语法与 MySQL 通用（仅 `GLOB` 为 SQLite 特有，MySQL 用 `REGEXP` 代替）。

## 数据字段

`data/articles_clean.csv`（每行一篇文章）：

| 字段 | 说明 |
|---|---|
| url | 文章链接 |
| title | 标题 |
| publish_date | 发布时间（YYYY-MM-DD） |
| tags | 站点自带标签，`\|` 分隔 |
| content | 正文（`<div class="article">` 内所有 `<p>` 拼接） |
| word_count | 正文去掉空白后的字符数 |
| crawled_at | 采集时间（增量采集时用来区分新旧批次） |
| week | 所在周的周一（YYYY-MM-DD），周趋势用 |
| title_len | 标题字数 |

`data/labels.csv`（LLM 标注结果）：

| 字段 | 说明 |
|---|---|
| topic | 主题，8 选 1：模型发布 / 产品发布 / 融资 / 论文解读 / 行业报告 / 政策 / 活动 / 其他 |
| tech_direction | 技术方向，多选，`\|` 分隔：大模型 / Agent / 多模态 / 具身智能 / 芯片/算力 / AI4Science |
| companies | 文中明确提到的主要公司（简称，最多 5 个），`\|` 分隔 |
| is_agent_related | 是否与 AI Agent 直接相关（true / false） |

## 合规与礼貌

- 抓取遵守 `robots.txt`（只禁止 `/wp-admin/`）；**每个 URL 抓之前由程序用 `urllib.robotparser` 自动校验**，被禁止的直接跳过
- 浏览器 UA + 每篇间隔 1 秒，单线程不并发；遇 403/429 等待后重试，最多 3 次
- 支持**增量采集**：重复运行只抓新出现的文章，已抓过的自动跳过（新记录带 `crawled_at` 采集时间）
- 仓库**不包含文章全文**：`data/` 在 `.gitignore` 中；仓库只保留脚本、聚合统计、图表和少量标题/短节选（抽检记录）
- 采集日期 2026-12-24；文章版权归量子位所有，本项目仅用于学习研究

## 已知局限

- 仅一家媒体、8 个月的数据，不能代表整个 AI 行业
- sitemap `lastmod` 与发布时间不完全一致，窗口边缘有 2 篇旧文混入（清洗中已剔除）；另有 10 个坏页面（标题为 "x"）同样被剔除
- LLM 标签有噪声：companies 共 980 个不同名称（含少量高校/机构/人名），Top10 相对可靠
- 人工抽检样本只有 20 篇，一致率 96.2% 存在抽样误差

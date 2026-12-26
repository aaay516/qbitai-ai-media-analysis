# 索引效果验证：对 3 个代表性查询做 EXPLAIN 对照（走索引 vs IGNORE INDEX 强制全表）
# 输出：results/explain_compare.md
# 用法：python src/explain_check.py（先运行 python src/export_to_mysql.py 导入数据）
import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "results" / "explain_compare.md"

load_dotenv(ROOT / ".env")

# (名称, 说明, 走索引的查询, 忽略索引的查询)
CASES = [
    (
        "按周查询文章",
        "`WHERE week = '2026-07-13'`（当周 90 篇文章）",
        "SELECT url, title FROM articles WHERE week = '2026-07-13'",
        "SELECT url, title FROM articles IGNORE INDEX (idx_articles_week) WHERE week = '2026-07-13'",
    ),
    (
        "按技术方向查询文章",
        "`WHERE tech = 'Agent'`（覆盖索引：只查 url，从索引即可取到）",
        "SELECT url FROM article_tech WHERE tech = 'Agent'",
        "SELECT url FROM article_tech IGNORE INDEX (idx_tech) WHERE tech = 'Agent'",
    ),
    (
        "按公司查询文章",
        "`WHERE company = 'OpenAI'`（覆盖索引）",
        "SELECT url FROM article_company WHERE company = 'OpenAI'",
        "SELECT url FROM article_company IGNORE INDEX (idx_company) WHERE company = 'OpenAI'",
    ),
]

conn = pymysql.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE", "qbitai"),
    charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor,
)
cur = conn.cursor()
cur.execute("SELECT VERSION()")
version = cur.fetchone()["VERSION()"]

lines = [
    "# 索引效果验证（EXPLAIN 对照）",
    "",
    f"- 环境：MySQL {version}，数据库 `qbitai`",
    "- 方法：同一条查询分别用「正常走索引」和 `IGNORE INDEX (...)` 强制全表路径，对比 `EXPLAIN` 执行计划",
    "- 说明：表只有两千到四千行，属于小表；`rows` 是优化器预估的扫描行数。真实耗时在毫秒级，"
    "这里验证的是访问路径变化（`type` 列：`ref` = 按索引等值定位，`ALL`/`index` = 全表/全索引扫描）。"
    "数据量越大，索引减少扫描行的效果越明显。",
    "",
]

for name, desc, sql_on, sql_off in CASES:
    lines += [f"## {name}", "", f"查询：{desc}", ""]
    for label, sql in [("走索引", sql_on), ("IGNORE INDEX（全表）", sql_off)]:
        cur.execute("EXPLAIN " + sql)
        r = cur.fetchone()
        lines.append(
            f"- **{label}**：type=`{r['type']}`，key=`{r['key'] or '(无)'}`，"
            f"rows=`{r['rows']}`，Extra=`{r['Extra'] or '-'}`"
        )
    cur.execute("EXPLAIN " + sql_on)
    on = cur.fetchone()
    cur.execute("EXPLAIN " + sql_off)
    off = cur.fetchone()
    lines += [
        "",
        f"结论：走索引扫描约 {on['rows']} 行，全表约 {off['rows']} 行，"
        f"扫描行数降为约 1/{round(off['rows'] / on['rows'])}。",
        "",
    ]

OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
conn.close()
print("已生成:", OUT_FILE)

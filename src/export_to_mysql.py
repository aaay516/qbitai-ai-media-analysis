# MySQL 版数据导入：articles_clean.csv + labels.csv → MySQL 数据库 qbitai
# 4 张表：
#   articles         一篇文章一行（url 主键）
#   labels           一篇文章一个主题 + 是否 Agent 相关（url 主键，外键关联 articles）
#   article_tech     技术方向（多值拆开，一行一个方向）
#   article_company  公司（多值拆开 + 别名归一化，一行一个公司）
# 用法：python src/export_to_mysql.py（需先在 .env 配好 MYSQL_* 连接信息）
# 说明：建表语句在 sql/schema_mysql.sql（含主键/外键/CHECK 约束、索引、3 个视图）
import os
import sqlite3
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv

from company_aliases import ALIASES

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_FILE = ROOT / "sql" / "schema_mysql.sql"
SQLITE_DB = ROOT / "data" / "qbitai.db"

load_dotenv(ROOT / ".env")

df = pd.read_csv(ROOT / "data" / "articles_clean.csv", encoding="utf-8")
labels = pd.read_csv(ROOT / "data" / "labels.csv", encoding="utf-8")
df = df.merge(labels, on="url", how="left", validate="one_to_one")

conn = pymysql.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD"),
    charset="utf8mb4",
    autocommit=False,
)
cur = conn.cursor()

# 1) 建库建表：执行 sql/schema_mysql.sql（文件内按 ; 拆分语句，跳过纯注释）
sql_text = SCHEMA_FILE.read_text(encoding="utf-8")
for chunk in sql_text.split(";"):
    code = "\n".join(l for l in chunk.splitlines() if not l.strip().startswith("--")).strip()
    if code:
        cur.execute(chunk)
conn.select_db(os.getenv("MYSQL_DATABASE", "qbitai"))

# 2) articles / labels：整表写入
article_rows = [
    (u, t, d, None if pd.isna(tags) else tags, int(w), wk, int(tl))
    for u, t, d, tags, w, wk, tl in df[
        ["url", "title", "publish_date", "tags", "word_count", "week", "title_len"]
    ].itertuples(index=False)
]
cur.executemany(
    "INSERT INTO articles (url, title, publish_date, tags, word_count, week, title_len) "
    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
    article_rows,
)
cur.executemany(
    "INSERT INTO labels (url, topic, is_agent_related) VALUES (%s, %s, %s)",
    [(u, t, int(a)) for u, t, a in zip(df["url"], df["topic"], df["is_agent_related"])],
)

# 3) article_tech：「大模型|Agent」拆成两行
tech_rows = [(u, t) for u, s in zip(df["url"], df["tech_direction"].fillna(""))
             for t in s.split("|") if t]
cur.executemany("INSERT INTO article_tech (url, tech) VALUES (%s, %s)", tech_rows)

# 4) article_company：「阿里|字节跳动」拆成两行，并把不同叫法归一（阿里巴巴→阿里、Google→谷歌…）
comp_rows = []
for u, s in zip(df["url"], df["companies"].fillna("")):
    names = {ALIASES.get(c.strip(), c.strip()) for c in s.split("|") if c.strip()}
    comp_rows += [(u, n) for n in sorted(names)]
cur.executemany("INSERT INTO article_company (url, company) VALUES (%s, %s)", comp_rows)

conn.commit()

# 5) 校验：与 SQLite 版逐表对比行数
sqlite_con = sqlite3.connect(SQLITE_DB)
ok = True
for t in ["articles", "labels", "article_tech", "article_company"]:
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    mysql_n = cur.fetchone()[0]
    sqlite_n = sqlite_con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    match = "OK" if mysql_n == sqlite_n else "MISMATCH"
    ok = ok and mysql_n == sqlite_n
    print(f"{t:<15} mysql={mysql_n:<6} sqlite={sqlite_n:<6} {match}")

sqlite_con.close()
cur.close()
conn.close()
print("校验结果:", "全部一致" if ok else "存在不一致，请检查")

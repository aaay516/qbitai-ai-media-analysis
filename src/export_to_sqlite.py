# 加强包 ①：把清洗后的文章 + LLM 标签导入 SQLite → data/qbitai.db
# 共 4 张表：
#   articles         一篇文章一行（url 主键）
#   labels           一篇文章一个主题 + 是否 Agent 相关（url 主键，外键关联 articles）
#   article_tech     技术方向（多值拆开，一行一个方向）—— 便于直接 GROUP BY
#   article_company  公司（多值拆开 + 别名归一化，一行一个公司）
import sqlite3
from pathlib import Path

import pandas as pd

from company_aliases import ALIASES

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "qbitai.db"

df = pd.read_csv(ROOT / "data" / "articles_clean.csv", encoding="utf-8")
labels = pd.read_csv(ROOT / "data" / "labels.csv", encoding="utf-8")
df = df.merge(labels, on="url", how="left", validate="one_to_one")

if DB.exists():
    DB.unlink()

con = sqlite3.connect(DB)
con.executescript("""
CREATE TABLE articles (
    url          TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    publish_date TEXT NOT NULL,
    tags         TEXT,
    word_count   INTEGER NOT NULL,
    week         TEXT NOT NULL,
    title_len    INTEGER NOT NULL
);
CREATE TABLE labels (
    url              TEXT PRIMARY KEY REFERENCES articles(url),
    topic            TEXT NOT NULL,
    is_agent_related INTEGER NOT NULL
);
CREATE TABLE article_tech (
    url  TEXT NOT NULL REFERENCES articles(url),
    tech TEXT NOT NULL,
    PRIMARY KEY (url, tech)
);
CREATE TABLE article_company (
    url     TEXT NOT NULL REFERENCES articles(url),
    company TEXT NOT NULL,
    PRIMARY KEY (url, company)
);
CREATE INDEX idx_articles_week ON articles(week);
CREATE INDEX idx_tech_tech ON article_tech(tech);
CREATE INDEX idx_company_company ON article_company(company);
""")

# articles / labels：直接整表写入
con.executemany(
    "INSERT INTO articles VALUES (?,?,?,?,?,?,?)",
    df[["url", "title", "publish_date", "tags", "word_count", "week", "title_len"]].itertuples(index=False),
)
con.executemany(
    "INSERT INTO labels VALUES (?,?,?)",
    [(u, t, int(a)) for u, t, a in zip(df["url"], df["topic"], df["is_agent_related"])],
)

# article_tech：「大模型|Agent」拆成两行
tech_rows = [(u, t) for u, s in zip(df["url"], df["tech_direction"].fillna(""))
             for t in s.split("|") if t]
con.executemany("INSERT INTO article_tech VALUES (?,?)", tech_rows)

# article_company：「阿里|字节跳动」拆成两行，并把不同叫法归一（阿里巴巴→阿里、Google→谷歌…）
comp_rows = []
for u, s in zip(df["url"], df["companies"].fillna("")):
    names = {ALIASES.get(c.strip(), c.strip()) for c in s.split("|") if c.strip()}
    comp_rows += [(u, n) for n in sorted(names)]
con.executemany("INSERT INTO article_company VALUES (?,?)", comp_rows)
con.commit()

for t in ["articles", "labels", "article_tech", "article_company"]:
    print(f"{t}: {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} 行")
con.close()
print("数据库已生成:", DB)

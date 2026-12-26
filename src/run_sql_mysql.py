# MySQL 版：执行 sql/analysis_mysql.sql 里的每条查询，打印并保存到 results/sql_results_mysql.txt
# 用法：python src/run_sql_mysql.py（先运行 python src/export_to_mysql.py 导入数据）
import os
import re
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SQL_FILE = ROOT / "sql" / "analysis_mysql.sql"
OUT_FILE = ROOT / "results" / "sql_results_mysql.txt"

load_dotenv(ROOT / ".env")

text = SQL_FILE.read_text(encoding="utf-8")
conn = pymysql.connect(
    host=os.getenv("MYSQL_HOST", "127.0.0.1"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE", "qbitai"),
    charset="utf8mb4",
)
cur = conn.cursor()

out_lines = []
for chunk in text.split(";"):
    sql_lines, title = [], ""
    for line in chunk.splitlines():
        s = line.strip()
        if s.startswith("--"):
            # 取形如 "-- Q1 周发文量趋势" 的注释当小标题
            if re.match(r"--\s*Q\d+", s):
                title = s.lstrip("- ").strip()
        elif s:
            sql_lines.append(line)
    if not sql_lines:
        continue
    sql = "\n".join(sql_lines)
    cur.execute(sql)
    cols = [d[0] for d in cur.description]
    df = pd.DataFrame(cur.fetchall(), columns=cols)
    header = f"\n===== {title or '结果'} ({len(df)} 行) ====="
    body = df.to_string(index=False)
    print(header)
    print(body)
    out_lines += [header, body, ""]

conn.close()
OUT_FILE.write_text("\n".join(out_lines), encoding="utf-8")
print("\n结果已保存:", OUT_FILE)

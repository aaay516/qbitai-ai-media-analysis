# 加强包 ①：执行 sql/analysis.sql 里的每条查询，打印并保存到 results/sql_results.txt
# 用法：python src/run_sql.py（先运行 python src/export_to_sqlite.py 生成 data/qbitai.db）
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "qbitai.db"
SQL_FILE = ROOT / "sql" / "analysis.sql"
OUT_FILE = ROOT / "results" / "sql_results.txt"

text = SQL_FILE.read_text(encoding="utf-8")
con = sqlite3.connect(DB)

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
    df = pd.read_sql_query(sql, con)
    header = f"\n===== {title or '结果'} ({len(df)} 行) ====="
    body = df.to_string(index=False)
    print(header)
    print(body)
    out_lines += [header, body, ""]

con.close()
OUT_FILE.write_text("\n".join(out_lines), encoding="utf-8")
print("\n结果已保存:", OUT_FILE)

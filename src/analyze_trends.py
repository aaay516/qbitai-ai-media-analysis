# 加强包 ②：交叉 / 趋势分析 → results/*.csv
#   1) 月度走势：各技术方向占比、Agent（两种口径）占比
#   2) 主题 × Agent：哪类主题里 Agent 最多
#   3) 主题 × 标题/正文特征：平均标题长度、含数字比例、问句比例、平均字数
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"

df = pd.read_csv(ROOT / "data" / "articles_clean.csv", encoding="utf-8")
labels = pd.read_csv(ROOT / "data" / "labels.csv", encoding="utf-8")
df = df.merge(labels, on="url", how="left", validate="one_to_one")

TECHS = ["大模型", "Agent", "具身智能", "多模态", "芯片/算力", "AI4Science"]
df["month"] = df["publish_date"].str[:7]
df["has_agent"] = df["tech_direction"].fillna("").str.contains("Agent")
df["has_number"] = df["title"].str.contains(r"\d")
df["is_question"] = df["title"].str.contains(r"[?？]")

# ---------- 1) 月度走势 ----------
rows = []
for month, sub in df.groupby("month"):
    n = len(sub)
    row = {"month": month, "total": n}
    for t in TECHS:
        row[f"{t}_pct"] = round(sub["tech_direction"].fillna("").str.contains(t).sum() / n * 100, 1)
    row["agent_flag_pct"] = round(sub["is_agent_related"].sum() / n * 100, 1)
    rows.append(row)
monthly = pd.DataFrame(rows)
monthly.to_csv(OUT / "monthly_trend.csv", index=False)
print("== 1. 月度走势（各技术方向占比 %，月度篇数见 total）==")
print(monthly.to_string(index=False))
print("注：2026-04（自 4/13 起）和 2026-12（截至 12/23）为不完整月，占比不受影响\n")

# ---------- 2) 主题 × Agent ----------
cross = df.groupby("topic").agg(articles=("url", "count"), agent_articles=("has_agent", "sum")).reset_index()
cross["agent_pct"] = (cross["agent_articles"] / cross["articles"] * 100).round(1)
cross = cross.sort_values("agent_pct", ascending=False)
cross.to_csv(OUT / "topic_agent_cross.csv", index=False)
print("== 2. 各主题中「技术方向含 Agent」的比例 ==")
print(cross.to_string(index=False), "\n")

# ---------- 3) 主题 × 标题 / 正文特征 ----------
title = df.groupby("topic").agg(
    articles=("url", "count"),
    avg_title_len=("title_len", "mean"),
    number_pct=("has_number", lambda s: round(s.mean() * 100, 1)),
    question_pct=("is_question", lambda s: round(s.mean() * 100, 1)),
    avg_word_count=("word_count", "mean"),
).reset_index()
title["avg_title_len"] = title["avg_title_len"].round(1)
title["avg_word_count"] = title["avg_word_count"].round(0).astype(int)
title = title.sort_values("articles", ascending=False)
title.to_csv(OUT / "topic_title_features.csv", index=False)
print("== 3. 各主题的标题 / 正文特征 ==")
print(title.to_string(index=False))

print("\n结果已保存到:", OUT)

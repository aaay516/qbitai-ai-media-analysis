# 第 4 步（D2）：用 Pandas 清洗 articles.csv → articles_clean.csv
# 做了 5 件事：查缺失 → 去重 → 日期转类型 → 加 week / title_len 列 → 删正文过短的行
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "articles.csv"
OUT = ROOT / "data" / "articles_clean.csv"

df = pd.read_csv(SRC, encoding="utf-8")
print("原始数据:", df.shape[0], "行,", df.shape[1], "列")
print("\n每列缺失值个数:")
print(df.isna().sum().to_string())

# 1) 删掉 标题/正文/日期 为空的行
before = len(df)
df = df.dropna(subset=["url", "title", "publish_date", "content"])
df = df[(df["title"].str.strip() != "") & (df["content"].str.strip() != "")]
print("\n删除缺失行:", before - len(df))

# 2) 按 url 去重（同一篇文章只留一条）
before = len(df)
df = df.drop_duplicates(subset="url")
print("删除重复 url:", before - len(df))

# 3) 日期从字符串转成日期类型；转不了的（坏日期）删掉
df["publish_date"] = pd.to_datetime(df["publish_date"], errors="coerce")
bad = df["publish_date"].isna().sum()
print("日期解析失败:", bad)
df = df.dropna(subset=["publish_date"])

# 3.5) 只保留采集窗口内（2026-04 起）的文章：有 2 篇是更早的旧文（sitemap 的 lastmod 被更新过才混进来）
before = len(df)
df = df[df["publish_date"] >= "2026-04-01"]
print("删除窗口外旧文(<2026-04):", before - len(df))

# 4) 新增两列：
#    week = 该日期所在周的周一（如 2026-11-02），后面画"周发文量趋势"用
#    title_len = 标题字数，后面做"标题特征"分析用
monday = df["publish_date"] - pd.to_timedelta(df["publish_date"].dt.weekday, unit="D")
df["week"] = monday.dt.strftime("%Y-%m-%d")
df["title_len"] = df["title"].str.strip().str.len()

# 5) 正文太短（< 50 字）的行不要（多半是图片/视频页，没分析价值）
before = len(df)
df = df[df["word_count"] >= 50].copy()
print("删除正文过短(<50字):", before - len(df))

# tags 有些文章没有，缺失的填成空字符串（后面按 | 切分时好处理）
df["tags"] = df["tags"].fillna("")

df = df.sort_values("publish_date").reset_index(drop=True)
df.to_csv(OUT, index=False, encoding="utf-8")

print("\n清洗后:", df.shape[0], "行,", df.shape[1], "列")
print("日期范围:", df["publish_date"].min().date(), "~", df["publish_date"].max().date())
print("覆盖周数:", df["week"].nunique())
print("字数统计: 平均", round(df["word_count"].mean()),
      "| 中位数", int(df["word_count"].median()),
      "| 最长", int(df["word_count"].max()))
print("保存到:", OUT)

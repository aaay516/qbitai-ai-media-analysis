# 第 7 步（D4）：用 Pandas 做分析 → 结果表存 results/
# 分析内容：周发文量趋势、主题分布、技术方向占比、公司提及 Top10、标题特征、jieba 正文词频 Top20
import collections
import re
from pathlib import Path

import jieba
import pandas as pd

from company_aliases import ALIASES

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(ROOT / "data" / "articles_clean.csv", encoding="utf-8")
labels = pd.read_csv(ROOT / "data" / "labels.csv", encoding="utf-8")
df = df.merge(labels, on="url", how="left", validate="one_to_one")
print("合并后数据:", df.shape[0], "篇,", df.shape[1], "列 | 缺标签:", df["topic"].isna().sum())
print("总字数约:", f"{df['word_count'].sum()/10000:.0f} 万字")

# ---------- 1) 周发文量趋势 ----------
weekly = df.groupby("week").size().reset_index(name="count")
weekly.to_csv(OUT / "weekly_counts.csv", index=False)
print("\n== 1. 周发文量（", len(weekly), "周）==")
print("周均", round(weekly["count"].mean(), 1), "篇 | 最多:", weekly.loc[weekly["count"].idxmax(), ["week", "count"]].tolist(),
      "| 最少:", weekly.loc[weekly["count"].idxmin(), ["week", "count"]].tolist())

# ---------- 2) 主题分布 ----------
topic = df["topic"].value_counts().reset_index()
topic.columns = ["topic", "count"]
topic["pct"] = (topic["count"] / len(df) * 100).round(1)
topic.to_csv(OUT / "topic_dist.csv", index=False)
print("\n== 2. 主题分布 ==")
print(topic.to_string(index=False))

# ---------- 3) 技术方向占比（多选，一篇可占多个方向）----------
tech = df["tech_direction"].fillna("").str.split("|").explode().str.strip()
tech = tech[tech != ""]
tech_cnt = tech.value_counts().reset_index()
tech_cnt.columns = ["tech_direction", "count"]
tech_cnt["pct"] = (tech_cnt["count"] / len(df) * 100).round(1)
tech_cnt.to_csv(OUT / "tech_dist.csv", index=False)
agent_by_tech = df["tech_direction"].fillna("").str.contains("Agent").mean() * 100
agent_by_flag = df["is_agent_related"].mean() * 100
print("\n== 3. 技术方向占比 ==")
print(tech_cnt.to_string(index=False))
print(f"Agent 相关：tech_direction 含 Agent {agent_by_tech:.1f}% | is_agent_related=True {agent_by_flag:.1f}%")

# ---------- 4) 公司提及 Top10（先把同一公司的不同叫法归一）----------
comp = collections.Counter()
for s in df["companies"].fillna(""):
    names = {ALIASES.get(c.strip(), c.strip()) for c in s.split("|") if c.strip()}
    comp.update(names)  # 同一篇里同一公司只算 1 次
comp_df = pd.DataFrame(comp.most_common(10), columns=["company", "count"])
comp_df["pct"] = (comp_df["count"] / len(df) * 100).round(1)
comp_df.to_csv(OUT / "company_top10.csv", index=False)
print("\n== 4. 公司提及 Top10 ==")
print(comp_df.to_string(index=False))

# ---------- 5) 标题特征 ----------
tl = df["title_len"]
q_pct = df["title"].str.contains(r"[?？]").mean() * 100
d_pct = df["title"].str.contains(r"\d").mean() * 100
title_info = (
    f"平均标题长度: {tl.mean():.1f} 字 | 中位数: {tl.median():.0f} | 最短: {tl.min()} | 最长: {tl.max()}\n"
    f"问句标题（含 ? / ？）: {q_pct:.1f}%\n"
    f"含数字标题: {d_pct:.1f}%\n"
)
(OUT / "title_features.txt").write_text(title_info, encoding="utf-8")
print("\n== 5. 标题特征 ==")
print(title_info.strip())

# ---------- 6) jieba 正文词频 Top20 ----------
# 自定义词：让 jieba 把 AI 术语当整词，不拆碎
for w in ["大模型", "智能体", "具身智能", "多模态", "算力", "开源", "世界模型",
          "机器学习", "深度学习", "强化学习", "量子位", "人工智能"]:
    jieba.add_word(w)

STOP = set("""
一个 一款 一批 一场 一种 一次 一些 一点 一直 一定 一样 一起 一套 两个 三个 几个 第一 第二 第三
我们 你们 他们 它们 自己 大家 这个 那个 这些 那些 这种 那种 这样 那样 什么 怎么 如何 为什么 哪里 其中 其他 另外
此外 同时 以及 或者 还是 而是 但是 不过 虽然 因为 所以 如果 即使 只要 只有 由于 关于 对于 根据 按照 通过 经过 随着 为了
作为 成为 进行 已经 正在 曾经 将要 可以 能够 可能 应该 必须 需要 没有 不是 就是 只是 还有 并且 而且 甚至 尤其 比如 例如
包括 等等 以上 以下 之后 之前 之间 当中 时候 现在 目前 如今 今天 昨天 明天 今年 去年 明年 刚刚 最近 此前 随后 最终 最后
首先 其次 然后 接着 这里 那里 这么 那么 多少 很多 许多 大量 不少 更多 更大 更高 更快 更强 最好 最新 最大 最小 最高 最低
真正 真实 直接 持续 核心 关键 主要 重要 基本 简单 复杂 容易 困难 明显 显著 全面 完整 完全 非常 十分 特别 极其 相当 比较
更加 越来越 几乎 大约 左右 超过 达到 接近 不到 以来 以后 以前 方面 过程 方式 方法 情况 问题 结果 原因 内容 部分 整体 全部
所有 每个 各个 任何 各种 各类 多项 多个 多次 首次 再次 重新 针对 围绕 基于 利用 使用 采用 推出 提供 支持 实现 帮助
带来 打造 获得 完成 看到 发现 显示 告诉 表示 认为 指出 介绍 分享 说道 声称 透露 宣布 举行 举办 开展 参与 参加 加入
本身 无法 不会 不能 不再 不断 并不 并非 不同 不要 不想 不知 相比 对比 开始 进入 未来 中国 过去 时间 方向 变化
基础 解决 判断 发布 设计 学习 执行 验证 操作 环境 协同 交互 运行 测试 量子 量子位 凹非寺 公众号 https 科技 全球
层面 角度 维度 领域 行业 产业 市场 企业 公司 团队 用户 客户 产品 服务 业务 需求 信息 系统 平台 技术 场景 任务 工作
研究 研发 应用 项目 方案 模式 生态 趋势 机会 挑战 价值 作用 影响 意义 效果 体验 效率 质量 水平 标准 规模 速度 成本 能力
提升 提高 降低 减少 增加 增长 扩大 加速 推动 促进 助力 赋能 落地 部署 上线 智能
""".split())

cnt = collections.Counter()
for text in df["content"].fillna(""):
    text = re.sub(r"https?://\S+", " ", text)  # 去掉正文里夹带的网址
    for w in jieba.cut(text):
        w = w.strip()
        if len(w) < 2 or w in STOP:
            continue
        if re.fullmatch(r"[\W\d_]+", w):
            continue
        cnt[w] += 1

top20 = pd.DataFrame(cnt.most_common(20), columns=["word", "count"])
top20.to_csv(OUT / "word_freq_top20.csv", index=False)
print("\n== 6. jieba 正文词频 Top20 ==")
print(top20.to_string(index=False))

print("\n全部结果已保存到:", OUT)

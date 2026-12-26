# 第 8 步（D5）：用 matplotlib 画 4 张图 → results/fig*.png
# 图1 周发文量折线 / 图2 主题分布 / 图3 技术方向占比（高亮 Agent）/ 图4 公司提及 Top10
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"

# 中文字体 + 配色（取自数据可视化规范的已验证调色板）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

BLUE = "#257de0"      # 主色（所有条形/折线同色）
INK = "#191919"       # 主文字
INK2 = "#666666"      # 次要文字
GRID = "#e7e7e7"      # 网格
NOTE = "#9c9c9c"      # 脚注
SURFACE = "#ffffff"


def finish(fig, ax, title, subtitle, note):
    """统一标题 / 副标题 / 脚注 / 边框样式"""
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=INK, pad=26)
    ax.text(0, 1.015, subtitle, transform=ax.transAxes, fontsize=10, color=INK2, va="bottom")
    fig.text(0.01, -0.02, note, fontsize=8.5, color=NOTE, va="top")


# ---------------- 图1：周发文量趋势（折线，单系列）----------------
wk = pd.read_csv(RES / "weekly_counts.csv")
wk["date"] = pd.to_datetime(wk["week"])
peak = wk.loc[wk["count"].idxmax()]
trough = wk.loc[wk["count"].idxmin()]

fig, ax = plt.subplots(figsize=(8, 4.0), dpi=200)
fig.patch.set_facecolor(SURFACE)
ax.set_facecolor(SURFACE)
ax.plot(wk["date"], wk["count"], color=BLUE, lw=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
ax.fill_between(wk["date"], wk["count"], color=BLUE, alpha=0.10, zorder=2)

# 只标最高点、最低点（其余交给坐标轴）
for row, va, dy in [(peak, "bottom", 9), (trough, "top", -9)]:
    ax.plot(row["date"], row["count"], "o", ms=7, color=BLUE, mec=SURFACE, mew=2, zorder=4)
    ax.annotate(f"{int(row['count'])} 篇（{row['date'].strftime('%m/%d')} 周）",
                (row["date"], row["count"]), textcoords="offset points", xytext=(0, dy),
                ha="center", va=va, fontsize=9.5, color=INK)

ax.set_ylim(0, 100)
ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_ylabel("发文篇数", fontsize=10, color=INK2)
ax.set_xticks(pd.to_datetime([f"2026-{m:02d}-01" for m in range(5, 13)]))
ax.set_xticklabels([f"{m}月" for m in range(5, 13)])
ax.set_xlim(wk["date"].min() - pd.Timedelta(days=4), wk["date"].max() + pd.Timedelta(days=4))
ax.yaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#c2c2c2")
ax.tick_params(colors=INK2, labelsize=10, length=0)
finish(fig, ax, "量子位周发文量趋势",
       "2026-04-13 ~ 2026-12-23，共 37 周 · 周均 58 篇",
       "数据：量子位 sitemap 中 2026-04 ~ 2026-12 文章，共 2146 篇；首周（4/13 起）与末周（截至 12/23）为不完整周")
plt.tight_layout()
fig.savefig(RES / "fig1_weekly_trend.png", dpi=200, bbox_inches="tight", facecolor=SURFACE)
plt.close(fig)


# ---------------- 横向条形图通用函数 ----------------
def hbar(labels, values, end_labels, colors, title, subtitle, note, fname, xlim_right):
    n = len(labels)
    fig, ax = plt.subplots(figsize=(8, 0.5 * n + 1.7), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    y = np.arange(n)[::-1]  # 第一个标签排最上面
    ax.barh(y, values, height=0.5, color=colors, edgecolor="none")
    for yi, v, lab in zip(y, values, end_labels):
        ax.text(v + xlim_right * 0.012, yi, lab, va="center", ha="left", fontsize=10.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=11, color=INK)
    ax.set_xlim(0, xlim_right)
    ax.xaxis.set_visible(False)
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)
    finish(fig, ax, title, subtitle, note)
    plt.tight_layout()
    fig.savefig(RES / fname, dpi=200, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


# ---------------- 图2：主题分布（排名条形，单色）----------------
topic = pd.read_csv(RES / "topic_dist.csv")
hbar(topic["topic"].tolist(), topic["count"].tolist(),
     [f"{p}%" for p in topic["pct"]], [BLUE] * len(topic),
     "文章主题分布", "8 类主题 · 共 2146 篇 · 标签为 1 篇 1 个主题",
     "数据：LLM 打标结果（DeepSeek），人工抽检 20 条字段级一致率 96.2%",
     "fig2_topic_dist.png", xlim_right=topic["count"].max() * 1.22)

# ---------------- 图3：技术方向占比（排名条形，单色）----------------
tech = pd.read_csv(RES / "tech_dist.csv")
hbar(tech["tech_direction"].tolist(), tech["pct"].tolist(),
     [f"{p}%" for p in tech["pct"]], [BLUE] * len(tech),
     "文章技术方向占比", "多选标签：一篇可属于多个方向，合计大于 100%",
     "数据：LLM 打标结果（DeepSeek）· 占比 = 涉及该方向的篇数 / 2146 篇",
     "fig3_tech_direction.png", xlim_right=tech["pct"].max() * 1.18)

# ---------------- 图4：公司提及 Top10 ----------------
comp = pd.read_csv(RES / "company_top10.csv")
hbar(comp["company"].tolist(), comp["count"].tolist(),
     [f"{c}" for c in comp["count"]], [BLUE] * len(comp),
     "公司提及 Top10（篇数）", "同一篇里同一家公司只计 1 次 · 已合并同一公司的不同叫法",
     "数据：LLM 打标 companies 字段（如 阿里巴巴→阿里、Google→谷歌）· 总篇数 2146",
     "fig4_company_top10.png", xlim_right=comp["count"].max() * 1.16)

# ---------------- 图5：月度走势（两联图：Agent 稳定 vs AI4Science 升温）----------------
m = pd.read_csv(RES / "monthly_trend.csv")
m["date"] = pd.to_datetime(m["month"] + "-01")
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7), dpi=200)
fig.patch.set_facecolor(SURFACE)

panels = [
    (axes[0], "Agent_pct", "Agent 相关文章占比（月度）", 50, 10, ["max", "last"], None),
    (axes[1], "AI4Science_pct", "AI4Science 相关文章占比（月度）", 18, 6, ["last"], "4 月 1.6% → 12 月 14.2%"),
]
for ax, col, title, ymax, ystep, marks, sub in panels:
    v = m[col]
    ax.set_facecolor(SURFACE)
    ax.plot(m["date"], v, color=BLUE, lw=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax.fill_between(m["date"], v, color=BLUE, alpha=0.10, zorder=2)
    ax.set_ylim(0, ymax)
    ax.set_yticks(range(0, ymax + 1, ystep))
    ax.set_xticks(m["date"])
    ax.set_xticklabels([f"{int(x.month)}月" for x in m["date"]])
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
    ax.tick_params(colors=INK2, labelsize=9.5, length=0)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK, pad=22)
    if sub:
        ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=9.5, color=INK2, va="bottom")

    def mark(i, dx, dy, ha):
        ax.plot(m["date"][i], v[i], "o", ms=6.5, color=BLUE, mec=SURFACE, mew=2, zorder=4)
        ax.annotate(f"{v[i]:.1f}%（{int(m['date'][i].month)}月）", (m["date"][i], v[i]),
                    textcoords="offset points", xytext=(dx, dy), ha=ha, va="bottom", fontsize=9, color=INK)

    if "max" in marks:
        mark(v.idxmax(), 0, 9, "center")
    if "last" in marks:
        mark(len(m) - 1, 0, 9, "right")

fig.text(0.01, 0.985, "月度走势：Agent 占比保持稳定，AI4Science 明显升温",
         fontsize=15, fontweight="bold", color=INK, ha="left", va="top")
fig.text(0.01, -0.02,
         "注：2026-04（自 4/13 起）与 2026-12（截至 12/23）为不完整月，占比不受影响 · 占比 = 当月涉及该方向的篇数 / 当月总篇数 · 2146 篇 LLM 标签",
         fontsize=8.5, color=NOTE, ha="left", va="top")
plt.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(RES / "fig5_monthly_trend.png", dpi=200, bbox_inches="tight", facecolor=SURFACE)
plt.close(fig)

print("已生成 5 张图：")
for f in ["fig1_weekly_trend.png", "fig2_topic_dist.png", "fig3_tech_direction.png",
          "fig4_company_top10.png", "fig5_monthly_trend.png"]:
    print(" ", RES / f)

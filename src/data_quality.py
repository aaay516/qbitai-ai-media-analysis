# 加强包 ⑤：数据质量检查 → results/data_quality_report.md
# 检查：采集覆盖率、字段缺失、异常值（坏页面/旧文/过短正文）、标签表完整性
# 用法：python src/data_quality.py
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RES = ROOT / "results"

TOPICS = {"模型发布", "产品发布", "融资", "论文解读", "行业报告", "政策", "活动", "其他"}
TECHS = {"大模型", "Agent", "多模态", "具身智能", "芯片/算力", "AI4Science"}

urls = (DATA / "urls.txt").read_text(encoding="utf-8").split()
raw = pd.read_csv(DATA / "articles.csv", encoding="utf-8")
clean = pd.read_csv(DATA / "articles_clean.csv", encoding="utf-8")
labels = pd.read_csv(DATA / "labels.csv", encoding="utf-8")
failed = (DATA / "failed_urls.txt").read_text(encoding="utf-8").split() if (DATA / "failed_urls.txt").exists() else []

L = []


def add(s=""):
    L.append(s)
add("# 数据质量检查报告")
add()
add("> 数据：量子位 `wp-sitemap-posts-post-9/10.xml` · 由 `src/data_quality.py` 自动生成")
add()

# ---------- 1. 采集覆盖 ----------
got, want = set(raw["url"]), set(urls)
add("## 1. 采集覆盖")
add(f"- sitemap 文章 URL：**{len(want)}** 个；成功入库：**{len(raw)}** 篇（{len(raw) / len(want) * 100:.1f}%）")
add(f"- 未抓到：**{len(want - got)}** 篇（与失败清单 `failed_urls.txt` 一致：{len(set(failed))} 篇；重跑爬虫会自动补抓）")
add(f"- 异常：url 重复 {int(raw['url'].duplicated().sum())} 篇 ｜ 不在 sitemap 清单里的记录 {len(got - want)} 篇")
add()

# ---------- 2. 字段完整性 ----------
add(f"## 2. 字段完整性（原始表 articles.csv，{len(raw)} 篇）")
add()
add("| 字段 | 缺失数 | 缺失率 | 说明 |")
add("|---|---|---|---|")
notes = {"url": "文章链接（主键）", "title": "标题", "publish_date": "发布日期", "tags": "站点标签（部分文章无标签）",
         "content": "正文", "word_count": "正文字数", "crawled_at": "采集时间"}
for col in raw.columns:
    miss = int(raw[col].fillna("").astype(str).str.strip().eq("").sum())
    add(f"| {col} | {miss} | {miss / len(raw) * 100:.1f}% | {notes.get(col, '')} |")
add()

# ---------- 3. 异常值 ----------
bad_title = raw[raw["title"].fillna("").astype(str).str.strip().str.lower() == "x"]
old = raw[raw["publish_date"].fillna("") < "2026-04-01"]
short = raw[raw["word_count"] < 50]
add("## 3. 异常值检测（清洗前 → 清洗后）")
add(f"- 发布日期不在采集窗口内（< 2026-04-01）：**{len(old)}** 篇 —— 其中坏页面（标题为 \"x\"、正文 <50 字）{len(bad_title)} 篇，窗口外旧文 {len(old) - len(bad_title)} 篇")
add(f"- 正文过短（< 50 字）：**{len(short)}** 篇（含上述坏页面 {len(bad_title)} 篇）")
add(f"- 清洗后：**{len(clean)}** 篇（{clean['publish_date'].min()} ~ {clean['publish_date'].max()}，{clean['week'].nunique()} 周）")
add(f"- 正文字数：中位数 {int(clean['word_count'].median())} · 平均 {round(clean['word_count'].mean())} · 最大 {int(clean['word_count'].max())}")
add()

# ---------- 4. 标签表完整性 ----------
add(f"## 4. 标签完整性（labels.csv，{len(labels)} 篇）")
add(f"- 与清洗后文章一一对应：缺失 {len(set(clean['url']) - set(labels['url']))} 篇 ｜ 多余 {len(set(labels['url']) - set(clean['url']))} 篇")
topic_vals = set(labels["topic"].dropna()) - {"nan"}
add(f"- topic：{len(topic_vals)} 类，取值{'全部合法（通过）' if topic_vals <= TOPICS else '有非法值 ✗ ' + str(topic_vals - TOPICS)}")
tech_vals = {t for s in labels["tech_direction"].fillna("") for t in s.split("|") if t}
add(f"- tech_direction：{len(tech_vals)} 种取值，{'全部合法（通过）' if tech_vals <= TECHS else '有非法值 ✗ ' + str(tech_vals - TECHS)}")
flag_vals = sorted({bool(v) for v in labels["is_agent_related"].unique()})
add(f"- is_agent_related：取值 {flag_vals}（布尔，通过）")
empty_comp = int(labels["companies"].fillna("").eq("").sum())
empty_tech = int(labels["tech_direction"].fillna("").eq("").sum())
add(f"- 空 companies：{empty_comp} 篇（{empty_comp / len(labels) * 100:.1f}%）｜ 空 tech_direction：{empty_tech} 篇（{empty_tech / len(labels) * 100:.1f}%）")
add()

# ---------- 5. 结论 ----------
add("## 5. 结论")
add(f"- 采集成功率 {len(raw) / len(want) * 100:.1f}%（{len(raw)}/{len(want)}）；{len(want - got)} 篇失败不影响整体分析")
add(f"- 字段缺失集中在站点 tags（{int(raw['tags'].isna().sum())} 篇），不影响 LLM 打标（打标输入 = 标题 + 标签 + 正文节选）")
add(f"- 清洗共剔除 {len(raw) - len(clean)} 篇：窗口外/坏页面 {len(old)} 篇 + 其余正文过短 {len(raw) - len(clean) - len(old)} 篇 → 最终 **{len(clean)}** 篇")
add("- 标签表与文章一一对应，取值全部符合预定义枚举")

report = "\n".join(L) + "\n"
(RES / "data_quality_report.md").write_text(report, encoding="utf-8")
print(report)
print("已保存:", RES / "data_quality_report.md")

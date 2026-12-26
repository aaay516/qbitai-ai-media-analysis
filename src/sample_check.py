# 第 6 步（D3 质检）：随机抽 20 条标注结果，生成人工核对清单 results/check_20.md
# 用法：python src/sample_check.py
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_CSV = ROOT / "data" / "articles_clean.csv"
LABELS_CSV = ROOT / "data" / "labels.csv"
OUT_MD = ROOT / "results" / "check_20.md"

N = 20
random.seed(42)  # 固定随机种子，保证结果可复现

clean = {r["url"]: r for r in csv.DictReader(open(CLEAN_CSV, encoding="utf-8", newline=""))}
labels = list(csv.DictReader(open(LABELS_CSV, encoding="utf-8", newline="")))
sample = random.sample(labels, N)

lines = [
    "# LLM 标注人工抽检（20 条）",
    "",
    "**怎么核对**：逐条读「标题 + 正文节选」，判断 LLM 标注的 4 个字段对不对。",
    "对的保持 ✅，错的把 ✅ 改成 ❌（只改最后一个「待核对」行，其他别动）：",
    "",
    "- `topic`：文章主题（8 类）选得对不对",
    "- `tech_direction`：技术方向，有明显多余或漏掉就算错",
    "- `companies`：主要公司，明显错/漏就算错（写“—”表示没有）",
    "- `is_agent_related`：是否与 AI Agent 直接相关",
    "",
    "核对完保存文件，告诉我即可自动算一致率。",
    "",
    "---",
    "",
]

for i, lab in enumerate(sample, 1):
    row = clean[lab["url"]]
    excerpt = " ".join(row["content"].split())[:280]
    lines += [
        f"### {i:02d}",
        f"**标题**：{row['title']}",
        f"**发布时间**：{row['publish_date']}",
        f"**正文节选**：{excerpt}…",
        f"**LLM 标注**：topic = {lab['topic']} ｜ tech_direction = {lab['tech_direction'] or '—'} ｜ companies = {lab['companies'] or '—'} ｜ is_agent_related = {lab['is_agent_related']}",
        "**待核对**：topic: ✅ ｜ tech_direction: ✅ ｜ companies: ✅ ｜ is_agent_related: ✅",
        "",
        "---",
        "",
    ]

OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print("已生成核对清单:", OUT_MD)
print("抽样条数:", len(sample))

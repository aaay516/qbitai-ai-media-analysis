# 第 6 步（D3 质检）：读取 results/check_20.md 里的人工核对结果，算一致率
# 用法：python src/check_agreement.py（先手动把 check_20.md 里错的 ✅ 改成 ❌）
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK_MD = ROOT / "results" / "check_20.md"
OUT_MD = ROOT / "results" / "check_20_result.md"

text = CHECK_MD.read_text(encoding="utf-8")
items = re.findall(r"### (\d+)\n(.*?)(?=\n### |\Z)", text, re.S)

total_fields = 0
ok_fields = 0
bad = []          # [(题号, [(字段, 对错), ...])]
full_ok_posts = 0

for num, body in items:
    line = next((l for l in body.splitlines() if l.startswith("**待核对**")), None)
    if not line:
        continue
    marks = re.findall(r"(\w+):\s*(✅|❌)", line)
    if len(marks) != 4:
        print(f"[警告] 第 {num} 条的待核对行格式不对，跳过:", line[:80])
        continue
    total_fields += 4
    oks = sum(1 for _, m in marks if m == "✅")
    ok_fields += oks
    if oks == 4:
        full_ok_posts += 1
    else:
        bad.append((num, marks))

field_rate = ok_fields / total_fields * 100
post_rate = full_ok_posts / len(items) * 100

print(f"抽检 {len(items)} 篇 × 4 字段 = {total_fields} 个判断")
print(f"字段级一致率: {ok_fields}/{total_fields} = {field_rate:.1f}%")
print(f"文章级一致率（4 字段全对）: {full_ok_posts}/{len(items)} = {post_rate:.1f}%")

lines = [
    "# LLM 标注人工抽检结果",
    "",
    f"- 抽检样本：随机 20 篇 × 4 个字段 = {total_fields} 个判断",
    f"- **字段级一致率：{ok_fields}/{total_fields} = {field_rate:.1f}%**",
    f"- 文章级一致率（4 字段全对）：{full_ok_posts}/{len(items)} = {post_rate:.1f}%",
    "",
]
if bad:
    lines.append("## 不一致明细（badcase）")
    lines.append("")
    for num, marks in bad:
        wrong = [f for f, m in marks if m == "❌"]
        badcase = next((l for l in next(b for n, b in items if n == num).splitlines() if l.startswith("**标题**")), "")
        lines.append(f"- 第 {num} 条（{badcase.replace('**标题**：', '')}）：{'、'.join(wrong)} 判断不一致")
else:
    lines.append("全部一致，无不一致明细。")

OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("结果已保存:", OUT_MD)

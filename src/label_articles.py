# 第 5 步（D3）：调用 DeepSeek（OpenAI 兼容接口）给每篇文章打标签 → data/labels.csv
# 用法：
#   python src/label_articles.py --limit 5   # 先试 5 篇，看输出对不对
#   python src/label_articles.py             # 全量（自动跳过已打过的，可中断续跑）
import argparse
import csv
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")  # 从 .env 读 API Key 等配置

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

CLEAN_CSV = ROOT / "data" / "articles_clean.csv"
LABELS_CSV = ROOT / "data" / "labels.csv"
FIELDS = ["url", "topic", "tech_direction", "companies", "is_agent_related"]

TOPICS = ["模型发布", "产品发布", "融资", "论文解读", "行业报告", "政策", "活动", "其他"]
TECHS = ["大模型", "Agent", "多模态", "具身智能", "芯片/算力", "AI4Science"]

SYSTEM_PROMPT = """你是一名 AI 行业资讯数据标注员。请阅读下面这篇量子位（AI 科技媒体）文章，只输出一个 JSON 对象，不要输出其他任何文字。JSON 字段要求：

- "topic"：文章主题，必须从以下 8 个里选 1 个最贴切的：
  模型发布（新模型/新版本发布）/ 产品发布（AI 产品、工具、应用上线或更新）/ 融资（融资、估值、并购、IPO）/ 论文解读（论文、研究成果、技术原理）/ 行业报告（市场报告、榜单、数据统计、行业综述）/ 政策（监管、法规、政府政策、标准）/ 活动（大会、发布会、比赛、展会、招聘）/ 其他（以上都不是）
- "tech_direction"：涉及的技术方向，数组，可多选（没涉及就输出 []），元素只能取自：
  "大模型"（LLM 训练/推理/应用）、"Agent"（智能体、Agent 框架/协议/产品）、"多模态"（图文音视频跨模态）、"具身智能"（机器人、物理世界交互）、"芯片/算力"（GPU/芯片/算力基础设施）、"AI4Science"（AI 用于生物、医药、材料、物理、数学等科学研究）
- "companies"：文中明确提到的主要公司名称，数组，用广为人知的简称（如 "OpenAI"、"Anthropic"、"谷歌"、"阿里"、"字节跳动"、"腾讯"、"百度"、"英伟达"、"华为"、"DeepSeek"、"月之暗面"、"智谱"、"MiniMax"），最多 5 个，没有就 []；不要写"行业"、"市场"等非公司词；不要列发布媒体「量子位」自身，也不要把作者/来源署名当公司
- "is_agent_related"：布尔值 true/false，文章是否与 AI Agent（智能体）直接相关（Agent 产品、框架、协议、应用、评测、智能体技术等）"""


def build_messages(row):
    user = f"标题：{row['title']}\n标签：{row['tags']}\n正文节选：{row['content'][:1000]}"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


def classify(client, row):
    """给一篇文章打标签；失败自动重试 3 次，最终失败返回 None"""
    for attempt in range(1, 4):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=build_messages(row),
                response_format={"type": "json_object"},
                temperature=0,
                timeout=60,
            )
            obj = json.loads(resp.choices[0].message.content)

            topic = obj.get("topic", "其他")
            if topic not in TOPICS:
                topic = "其他"
            tech = [t for t in obj.get("tech_direction", []) if t in TECHS]
            companies = [str(c).strip() for c in obj.get("companies", []) if str(c).strip()][:5]
            is_agent = bool(obj.get("is_agent_related", False))

            return {
                "url": row["url"],
                "topic": topic,
                "tech_direction": "|".join(tech),
                "companies": "|".join(companies),
                "is_agent_related": is_agent,
            }
        except Exception as e:
            print(f"  出错({type(e).__name__}: {e})，第 {attempt} 次重试")
            time.sleep(3 * attempt)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="只打前 N 篇（测试用）")
    parser.add_argument("--workers", type=int, default=8, help="并发线程数，默认 8")
    args = parser.parse_args()

    if not API_KEY:
        raise SystemExit("没读到 DEEPSEEK_API_KEY，请检查项目根目录下的 .env 文件")

    rows = list(csv.DictReader(open(CLEAN_CSV, encoding="utf-8", newline="")))
    if args.limit:
        rows = rows[: args.limit]
    print("清洗后文章:", len(rows), "篇 | 模型:", MODEL, "| 接口:", BASE_URL)

    # 断点续打：labels.csv 里已有的 url 直接跳过
    done = set()
    if LABELS_CSV.exists():
        with open(LABELS_CSV, encoding="utf-8", newline="") as f:
            done = {r["url"] for r in csv.DictReader(f)}
        print("已打过标:", len(done), "篇")
    else:
        with open(LABELS_CSV, "w", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()

    todo = [r for r in rows if r["url"] not in done]
    print("本次待打标:", len(todo), "篇，并发", args.workers)

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    ok, failed = 0, []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(classify, client, r): r for r in todo}
        for i, fut in enumerate(as_completed(futures), 1):
            res = fut.result()
            if res:
                # 每打完一篇立刻追加写盘，中断不丢
                with open(LABELS_CSV, "a", encoding="utf-8", newline="") as f:
                    csv.DictWriter(f, fieldnames=FIELDS).writerow(res)
                ok += 1
                print(f"[{i}/{len(todo)}] {res['topic']:<4} | {res['tech_direction'] or '-'} | {res['companies'] or '-'}")
            else:
                failed.append(futures[fut]["url"])
                print(f"[{i}/{len(todo)}] 失败 {futures[fut]['url']}")
            if i % 50 == 0:
                el = time.time() - t0
                print(f"  —— 进度 {i}/{len(todo)}，已用 {el/60:.1f} 分钟，预计还需 {el/i*(len(todo)-i)/60:.1f} 分钟")

    print(f"完成：成功 {ok} 篇，失败 {len(failed)} 篇，用时 {(time.time()-t0)/60:.1f} 分钟")
    if failed:
        (ROOT / "data" / "labels_failed.txt").write_text("\n".join(failed), encoding="utf-8")
        print("失败清单已存 data/labels_failed.txt；重跑本脚本会自动补打")
    print("标签文件:", LABELS_CSV)


if __name__ == "__main__":
    main()

# 第 3 步：逐篇抓取文章详情页，解析 标题/发布时间/标签/正文/字数 → data/articles.csv
# 用法：
#   python src/scrape_articles.py --limit 5   # 先抓 5 篇验证解析对不对
#   python src/scrape_articles.py             # 抓全部还没抓的（增量 + 断点续爬）
#   python src/scrape_articles.py --dry-run   # 只校验 robots 规则并显示待抓数量，不实际抓取
import argparse
import csv
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}
UA = HEADERS["User-Agent"]
ROBOTS_URL = "https://www.qbitai.com/robots.txt"

ROOT = Path(__file__).resolve().parent.parent
URLS_FILE = ROOT / "data" / "urls.txt"
CSV_FILE = ROOT / "data" / "articles.csv"
FIELDS = ["url", "title", "publish_date", "tags", "content", "word_count", "crawled_at"]


def parse_article(html):
    """从一篇文章的 HTML 里解析出各个字段"""
    soup = BeautifulSoup(html, "lxml")

    h1 = soup.find("h1")
    title = h1.get_text(strip=True) if h1 else ""

    date_el = soup.select_one("div.article_info span.date")
    publish_date = date_el.get_text(strip=True) if date_el else ""

    # 标签：只要正文顶部 div.tags 里的，去重并保持原顺序
    tags = []
    for a in soup.select("div.tags a[rel=tag]"):
        t = a.get_text(strip=True)
        if t and t not in tags:
            tags.append(t)

    # 正文：div.article 里所有 <p> 段落，按顺序拼起来
    art = soup.find("div", class_="article")
    paras = [p.get_text(" ", strip=True) for p in art.find_all("p")] if art else []
    content = "\n".join(t for t in paras if t)

    # 字数：去掉空白后还剩多少个字符
    word_count = len(re.sub(r"\s", "", content))

    return {
        "title": title,
        "publish_date": publish_date,
        "tags": "|".join(tags),  # 多个标签用 | 隔开，方便存 CSV
        "content": content,
        "word_count": word_count,
    }


def fetch(url, retries=3):
    """抓一个网页；失败/被限速就等一会儿重试，最多 retries 次，最终失败返回 None"""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code == 200:
                return resp.text
            if resp.status_code in (403, 429):  # 被限速：等更久再试
                wait = 10 * attempt
                print(f"  {resp.status_code}，等 {wait}s 后重试（第 {attempt} 次）")
                time.sleep(wait)
            else:
                print(f"  状态码 {resp.status_code}，放弃")
                return None
        except requests.RequestException as e:
            print(f"  请求出错：{type(e).__name__}（第 {attempt} 次）")
            time.sleep(3 * attempt)
    return None


def load_robots():
    """下载 robots.txt 并解析（用浏览器 UA 下载）；抓每个 URL 前用 can_fetch 校验是否允许"""
    resp = requests.get(ROBOTS_URL, headers=HEADERS, timeout=15)
    rp = RobotFileParser()
    rp.parse(resp.text.splitlines())
    return rp


def migrate_csv():
    """旧版 articles.csv 没有 crawled_at 列时，原地升级并给旧数据回填采集日期 2026-12-24"""
    if not CSV_FILE.exists():
        return
    with open(CSV_FILE, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if "crawled_at" in (reader.fieldnames or []):
            return
        rows = list(reader)
    for r in rows:
        r["crawled_at"] = "2026-12-24"
    with open(CSV_FILE, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("已将 articles.csv 升级为含 crawled_at 列（旧数据回填 2026-12-24）")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="只抓前 N 篇（测试用）")
    parser.add_argument("--dry-run", action="store_true", help="只校验 robots 并显示待抓数量，不实际抓取")
    args = parser.parse_args()

    urls = URLS_FILE.read_text(encoding="utf-8").split()
    if args.limit:
        urls = urls[: args.limit]
    print("urls.txt 里共", len(urls), "个网址")

    # robots.txt 自动校验：被禁止的 URL 直接跳过
    rp = load_robots()
    print("robots.txt 校验：/wp-admin/ 被禁止 =", not rp.can_fetch(UA, "https://www.qbitai.com/wp-admin/"))
    allowed = [u for u in urls if rp.can_fetch(UA, u)]
    if len(allowed) < len(urls):
        print(f"robots 禁止抓取 {len(urls) - len(allowed)} 个，已跳过")
    urls = allowed

    # 增量 / 断点续爬：CSV 里已经有的网址直接跳过，只抓新出现的
    migrate_csv()
    done = set()
    if CSV_FILE.exists():
        with open(CSV_FILE, encoding="utf-8", newline="") as f:
            done = {row["url"] for row in csv.DictReader(f)}
        print("CSV 里已有", len(done), "篇，跳过已抓过的")
    else:
        with open(CSV_FILE, "w", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()

    todo = [u for u in urls if u not in done]
    print("本次待抓:", len(todo), "篇（每篇间隔 1 秒，预计约", round(len(todo) * 1.5 / 60), "分钟）")
    if args.dry_run:
        print("dry-run：只检查，不实际抓取")
        return

    failed = []
    for i, url in enumerate(todo, 1):
        html = fetch(url)
        row = parse_article(html) if html else None
        if row and row["title"] and row["content"]:
            row["url"] = url
            row["crawled_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(CSV_FILE, "a", encoding="utf-8", newline="") as f:
                csv.DictWriter(f, fieldnames=FIELDS).writerow(row)
            print(f"[{i}/{len(todo)}] OK  {row['publish_date']} {row['word_count']:>5}字  {row['title'][:26]}")
        else:
            failed.append(url)
            print(f"[{i}/{len(todo)}] 失败 {url}")
        time.sleep(1)  # 礼仪：每篇之间停 1 秒

    print(f"完成：成功 {len(todo) - len(failed)} 篇，失败 {len(failed)} 篇")
    if failed:
        (ROOT / "data" / "failed_urls.txt").write_text("\n".join(failed), encoding="utf-8")
        print("失败清单已存 data/failed_urls.txt；重新运行本脚本会自动补抓")
    print("数据文件:", CSV_FILE)


if __name__ == "__main__":
    main()

# 第 2 步：从两个文章 sitemap 里提取网址 → 去重 → 只留最近发布的 → 存到 data/urls.txt
import re
import time
from pathlib import Path

import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

# 两个文章地图：post-10 是最新的，post-9 是次新的，合起来覆盖 2026-04 至今
SITEMAPS = [
    "https://www.qbitai.com/wp-sitemap-posts-post-9.xml",
    "https://www.qbitai.com/wp-sitemap-posts-post-10.xml",
]

# 只保留 2026-04-01 及以后发布的文章（即两个地图里的全部 2174 篇）
SINCE = "2026-04-01"

urls = {}  # {网址: 最后修改日期}，用字典顺便去重（同一个网址只留一份）
for sm in SITEMAPS:
    resp = requests.get(sm, headers=HEADERS, timeout=15)
    print(sm.split("-")[-1], "状态码:", resp.status_code)

    # 每条记录长这样：<loc>网址</loc><lastmod>日期时间</lastmod>，两个一起抠出来
    pairs = re.findall(r"<loc>(.*?)</loc><lastmod>(.*?)</lastmod>", resp.text)
    print("  文章数:", len(pairs))
    for url, lastmod in pairs:
        urls[url] = lastmod
    time.sleep(1)  # 礼貌限速，每次请求之间停 1 秒

print("两个地图合计（去重后）:", len(urls))

# 只留 2026-11-01 之后的；日期取前 10 位 "YYYY-MM-DD" 比较
kept = [(u, d) for u, d in urls.items() if d[:10] >= SINCE]
kept.sort(key=lambda x: x[1], reverse=True)  # 最新的排最前面
print("保留", SINCE, "之后:", len(kept), "篇")
print("  最新:", kept[0][1][:10], kept[0][0])
print("  最旧:", kept[-1][1][:10], kept[-1][0])

# 存成纯文本，每行一个网址；路径固定为项目根目录下的 data/urls.txt
out = Path(__file__).resolve().parent.parent / "data" / "urls.txt"
out.write_text("\n".join(u for u, _ in kept) + "\n", encoding="utf-8")
print("已保存到:", out)

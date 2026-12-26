# 第 1 步：确认能访问量子位的 sitemap（站点地图，里面列着所有子地图的地址）
import re

import requests

# 1) 伪装成浏览器：不带这个 UA，站点会返回 403（拒绝访问）
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

# 2) 请求 sitemap 索引页
url = "https://www.qbitai.com/wp-sitemap.xml"
resp = requests.get(url, headers=HEADERS, timeout=15)

# 3) 状态码 200 = 成功
print("状态码:", resp.status_code)

# 4) 从返回的 XML 里提取所有 <loc>…</loc> 中的网址
locs = re.findall(r"<loc>(.*?)</loc>", resp.text)
print("子 sitemap 数量:", len(locs))

# 5) 只看文章相关的（posts-post），能看出文章被分成了 10 个地图
for u in locs:
    if "posts-post" in u:
        print(u)

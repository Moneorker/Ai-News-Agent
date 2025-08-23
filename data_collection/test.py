import os
import requests
import json

# —— 1. 清除环境变量中的所有代理设置 —— 
for v in ("HTTP_PROXY","http_proxy","HTTPS_PROXY","https_proxy","ALL_PROXY","all_proxy"):
    os.environ.pop(v, None)

# —— 2. 建立一个不信任环境变量的 Session —— 
session = requests.Session()
session.trust_env = False

API = "https://i.news.qq.com/web_feed/getCollectionArticles"
params = {
    "tagId":       "aUWpxLNdg2c=",  # URL‑decode 后的 tagId
    "page_offset": 0,
    "page_size":   20
}
headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    ),
    "Referer": "https://news.qq.com/edu/"
}

# —— 3. 发请求：不走代理 + 不验证证书 —— 
resp = session.get(
    API,
    params=params,
    headers=headers,
    timeout=10,
    verify=False,       # 关闭 SSL 证书验证
    proxies={}          # 不使用任何代理
)
resp.raise_for_status()

data = resp.json()
print(data)
items = data.get("data", {}).get("list", [])

articles = [{
    "title":        it.get("title"),
    "url":          it.get("url"),
    "publish_time": it.get("publish_time"),
    "intro":        it.get("intro")
} for it in items]

print(f"共抓取到 {len(articles)} 篇文章")
for a in articles:
    print(f"- [{a['publish_time']}] {a['title']}")

# （可选）写入文件
with open("articles.json","w",encoding="utf-8") as f:
    json.dump(articles, f, ensure_ascii=False, indent=2)

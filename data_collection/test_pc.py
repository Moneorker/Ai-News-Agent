import os
import requests
import json
from get_info_1 import get_article_info

#关闭代理 & SSL 验证警告
for v in ("HTTP_PROXY","http_proxy","HTTPS_PROXY","https_proxy","ALL_PROXY","all_proxy"):
    os.environ.pop(v, None)
requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)

session = requests.Session()
session.trust_env = False

# 接口与完整 JSON payload 
API = "https://i.news.qq.com/web_feed/getPCList"

payload = {
    "base_req":        {"from": "pc"},
    "forward":         "2",
    "qimei36":         "0_G1f7JNYrt38A1",
    "device_id":       "0_G1f7JNYrt38A1",
    "flush_num":       1,
    "channel_id":      "news_news_tech",  # 科技频道
    "item_count":      12,
    "is_local_chlid":  "0"
}

headers = {
    "User-Agent":   "Mozilla/5.0 (Windows NT 10.0; Win64; x64) " 
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "Content-Type": "application/json;charset=UTF-8",
    "Referer":      "https://news.qq.com/tech/",
    "Origin":       "https://news.qq.com"
}

# 发起 POST 请求
resp = session.post(
    API,
    json=payload,
    headers=headers,
    timeout=10,
    verify=False,
    proxies={}      # 完全不走代理
)
resp.raise_for_status()

# 打印原始返回（调试用）
print("Raw response:\n", resp.text, "\n")

# 解析 JSON 并提取 data
data = resp.json()
items = data.get("data") or []
print(len(items))

# 过滤掉模块条目（比如“热点精选”之类没有 link_info 的）
articles = [it for it in items if it.get("link_info")]

print(f"共抓取到 {len(articles)} 条文章：\n")

# 打印结果
all_infos = []
for i, it in enumerate(articles, 1):
    title = it.get("title", "").strip()
    t     = it.get("publish_time") or it.get("time", "")
    url   = it["link_info"].get("share_url")
    print(f"{i}. [{t}] {title}\n    → {url}\n")

    try:
        info = get_article_info(url)
    except KeyError as e:
        # originContent 不存在就跳过或返回空 dict
        print(f"  ⚠️ 无法解析 originContent: {e}, 跳过正文抓取")
        info = {}
    except Exception as e:
        # 其他异常也捕获一下
        print(f"  ⚠️ 抓取详情时出错: {e}")
        info = {}
    all_infos.append(info)

with open("detailed_tech_articles.json", "w", encoding="utf-8") as f:
    json.dump(all_infos, f, ensure_ascii=False, indent=2)


'''      
这部分保存的是文章列表（文章的一些基础信息）

with open("tech_articles.json", "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)
    
'''



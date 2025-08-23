import requests
import re
import json
from bs4 import BeautifulSoup
from typing import Dict, List, Any

#获取一篇具体文章的内容
def get_article_info(url: str, timeout: int = 10) -> Dict[str, Any]:
    """
    抓取腾讯新闻的具体的一篇新闻，提取标题、正文等信息。

    参数:
      url: 文章的简化版 URL，比如 https://view.inews.qq.com/a/20250725A02WNY00
      timeout: 请求超时时间，单位秒

    返回:
      {
        "title": str,
        "metas": Dict[str, str],
        "paragraphs": List[str]
      }
    """
    # 建立不走代理且关闭证书校验的 Session
    session = requests.Session()
    session.trust_env = False
    session.verify = False
    session.proxies = {}

    #请求页面
    resp = session.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
    resp.raise_for_status()
    html = resp.text

    # 用 BeautifulSoup 拿 <title> 和 <meta>
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True)

    metas: Dict[str, str] = {}
    for m in soup.find_all("meta"):
        key = m.get("name") or m.get("property")
        if key and m.get("content"):
            metas[key] = m["content"].strip()

    # 抽取 window.DATA JSON
    m = re.search(r'window\.DATA\s*=\s*({.+?})\s*;', html, flags=re.S)
    if not m:
        raise RuntimeError("no window.DATA")
    data = json.loads(m.group(1))

    # 解析正文 HTML 
    content_html = data["originContent"]["text"]
    content_soup = BeautifulSoup(content_html, "html.parser")
    paragraphs: List[str] = [p.get_text(strip=True) for p in content_soup.find_all("p")]

    return {
        "title": title,
        "metas": metas,
        "paragraphs": paragraphs
    }

if __name__ == "__main__":
    # 测试
    test_url = "https://view.inews.qq.com/a/20250725A02WNY00"
    info = get_article_info(test_url)
    print(info)

   
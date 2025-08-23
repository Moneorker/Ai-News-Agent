# services/fastgpt_client.py
import json, requests
from typing import Optional, Dict, Any
from config import FASTGPT_BASE, FASTGPT_API_KEY, FASTGPT_CHAT_PATH

HEADERS = {
    "Authorization": f"Bearer {FASTGPT_API_KEY.strip()}",
    "Content-Type": "application/json"
}

def ask_fastgpt(question: str,
                chat_id: str = "default",
                custom_uid: Optional[str] = None,
                stream: bool = False,
                detail: bool = False,
                timeout: int = 20) -> Dict[str, Any]:
    """
    调用 FastGPT /v1/chat/completions，返回解析后的内容
    期望工作流最终返回 JSON 字符串（包含 sql/columns/rows/chart_html 等字段）
    若返回纯文本，这里会以 {"answer": "..."} 
    """
    payload: Dict[str, Any] = {
        "chatId": chat_id,
        "stream": stream,
        "detail": detail,
        "messages": [
            {"content": question, "role": "user"}
        ]
    }
    if custom_uid:
        payload["customUid"] = custom_uid

    url = f"{FASTGPT_BASE.rstrip('/')}{FASTGPT_CHAT_PATH}"

    try:
        r = requests.post(url, headers=HEADERS, json=payload, timeout=timeout)
    except requests.RequestException as e:
        # 网络/超时/证书等问题
        return {"error": f"request_error: {e}", "url": url}

    text = r.text  # 先留住原始响应文本
    # ❶ 非 2xx：把错误详情原样透出，方便定位
    if not r.ok:
        try:
            err_json = r.json()
        except Exception:
            err_json = None
        # 不要把 Authorization 暴露出去
        debug_payload = {k: v for k, v in payload.items() if k != "messages"}
        return {
            "error": f"{r.status_code} {r.reason}",
            "url": url,
            "payload": debug_payload,
            "response": err_json if isinstance(err_json, dict) else text
        }

    # ❷ 2xx：解析 JSON
    try:
        resp = r.json()
    except Exception:
        # 返回的不是 JSON（少见），直接兜底
        return {"answer": text}

    # ❸ 兼容多种返回结构
    content = None
    if isinstance(resp, dict):
        # OpenAI 兼容格式
        if "choices" in resp:
            try:
                content = resp["choices"][0]["message"]["content"]
            except Exception:
                content = None
        # FastGPT 一些应用会把内容放 data/content
        if content is None:
            content = resp.get("data") or resp.get("content") or resp

    # ❹ 期望内容为 JSON 字符串；否则包成 {"answer": "..."}
    if isinstance(content, str):
        try:
            return json.loads(content)
        except Exception:
            return {"answer": content}
    if isinstance(content, dict):
        return content
    return {"answer": str(content)}

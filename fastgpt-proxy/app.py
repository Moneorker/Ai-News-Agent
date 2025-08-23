# app.py
from flask import Flask, request, jsonify
from services.fastgpt_client import ask_fastgpt
import json, re, requests
from utils.charts import auto_chart
import logging
logging.basicConfig(level=logging.DEBUG)


app = Flask(__name__)

app.logger.setLevel(logging.DEBUG)

# 去掉 ```sql / ```json 代码块 
CODE_FENCE_RE = re.compile(r'^\s*```(?:json|sql)?\s*([\s\S]*?)\s*```\s*$', re.I)
def strip_code_fences(text: str) -> str:
    m = CODE_FENCE_RE.match(text.strip())
    return m.group(1) if m else text

#抓出第一段 JSON 数组
ARRAY_RE = re.compile(r'\[[\s\S]*\]')

def extract_array(text: str):
    """从混合文本中抓出第一段 JSON 数组并解析"""
    text = strip_code_fences(text)
    m = ARRAY_RE.search(text)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
        return data if isinstance(data, list) else None
    except Exception:
        return None

def to_cols_rows(arr):
    """对象数组 -> (columns, rows)"""
    if not arr:
        return [], []
    cols = list(arr[0].keys())
    all_keys = set()
    for o in arr:
        all_keys.update(o.keys())
    extra = [k for k in all_keys if k not in cols]
    cols += sorted(extra)
    rows = [[o.get(c) for c in cols] for o in arr]
    return cols, rows

def extract_sql_prefix(text: str):
    """把 SQL（到分号）截出；没有分号就取到 '[' 之前"""
    text = strip_code_fences(text)
    i = text.find('[')
    sql = text[:i].strip() if i != -1 else text.strip()
    j = sql.rfind(';')
    if j != -1:
        sql = sql[:j+1]
    return sql


def normalize_fastgpt_output(raw):
    """
    归一化 FastGPT 返回：
    - "SQL + JSON数组" → {type:'sql', columns, rows, chart_html}
    - dict.answer/content 若是上述格式，也解析
    - 已结构化 {columns, rows} 直接生成图
    - 其余当作纯文本 {type:'doc'}
    """
    # raw 是字符串：先尝试混合格式解析
    if isinstance(raw, str):
        arr = extract_array(raw)
        if arr is not None:
            cols, rows = to_cols_rows(arr[:200])  # 限行
            sql = extract_sql_prefix(raw)
            return {
                "ok": True, "type": "sql",
                "sql": sql, "columns": cols, "rows": rows,
                "chart_html": auto_chart(cols, rows, title=""),
                "nodata": len(rows) == 0
            }

    # 字符串：尝试解析成 JSON，否则当作纯文本
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except Exception:
            return {"ok": True, "type": "doc", "answer": raw}

    # dict：先看 answer/content 里是否是混合格式
    elif isinstance(raw, dict):
        data = raw
        for key in ("answer", "content", "text"):
            val = data.get(key)
            if isinstance(val, str):
                arr = extract_array(val)
                if arr is not None:
                    cols, rows = to_cols_rows(arr[:200])
                    sql = extract_sql_prefix(val)
                    return {
                        "ok": True, "type": "sql",
                        "sql": sql, "columns": cols, "rows": rows,
                        "chart_html": auto_chart(cols, rows, title=""),
                        "nodata": len(rows) == 0
                    }
    else:
        return {"ok": False, "type": "doc", "answer": "Unsupported response type"}

    # 已是结构化 {columns, rows}
    if "columns" in data and "rows" in data:
        sql   = data.get("sql", "")
        cols  = data.get("columns") or []
        rows  = data.get("rows") or []
        if not rows:
            return {"ok": True, "type": "sql", "sql": sql, "columns": cols, "rows": [],
                    "nodata": True, "message": "暂无数据"}
        chart_html = data.get("chart_html") or auto_chart(cols, rows, title=data.get("title", ""))
        return {"ok": True, "type": "sql", "sql": sql, "columns": cols, "rows": rows,
                "chart_html": chart_html, "nodata": False}

    # 4) 纯文本回答
    answer = data.get("answer") or data.get("text") or data.get("content")
    if answer:
        return {"ok": True, "type": "doc", "answer": answer}

    # 5) 兜底
    return {"ok": True, "type": "doc", "answer": json.dumps(data, ensure_ascii=False)}

#  路由 
@app.post("/query")
def query():
    # 优先按 JSON 解析（不会抛异常）
    body = request.get_json(silent=True)

    # JSON 失败时，从原始文本再解析一次
    if body is None:
        try:
            raw = request.get_data(as_text=True)
            body = json.loads(raw) if raw else {}
        except Exception:
            body = {}

    # 再试表单/查询串
    if not body:
        body = request.form.to_dict() or request.args.to_dict()

    q = (body.get("question") or "").strip()
    if not q:
        return jsonify(
            error="missing field: question",
            debug={
                "content_type": request.headers.get("Content-Type"),
                "raw": request.get_data(as_text=True)
            }
        ), 400

    chat_id = body.get("chatId", "demo")
    custom_uid = request.headers.get("X-User-Id") or body.get("customUid")

    try:
        data = ask_fastgpt(
            question=q, chat_id=chat_id, custom_uid=custom_uid,
            stream=False, detail=False
        )
        normalized = normalize_fastgpt_output(data)
        return jsonify(normalized)

    except requests.Timeout:
        return jsonify(ok=False, error_code="UPSTREAM_TIMEOUT", message="FastGPT 请求超时"), 504
    except requests.HTTPError as e:
        return jsonify(ok=False, error_code="UPSTREAM_HTTP", message=str(e)), 502
    except Exception:
        app.logger.exception("Unhandled server error")  # 终端打印完整堆栈
        return jsonify(ok=False, error_code="INTERNAL_ERROR", message="服务器内部错误"), 500

# 查看后端到底收到了什么
@app.post("/echo")
def echo():
    return jsonify(
        content_type=request.headers.get("Content-Type"),
        raw=request.get_data(as_text=True),
        json=request.get_json(silent=True)
    )

# ---------- 极简前端：用 iframe.srcdoc 承载 pyecharts ----------
@app.get("/")
def ui():
    return """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>自然语言查询 → SQL → 图表</title>
  <style>
    body { font-family: system-ui, -apple-system; margin: 24px; }
    #chart { margin-top: 16px; min-height: 320px; }
    textarea {width: 640px; height: 96px;}
    button { padding: 8px 16px; }
    table { border-collapse: collapse; margin-top: 16px;}
    td,th { border:1px solid #ddd; padding:6px 10px; }
  </style>
</head>
<body>
  <h3>自然语言查询 → SQL → 图表</h3>
  <textarea id="q" placeholder="例如：查询点击量 top3 的新闻"></textarea><br/>
  <button id="go">查询</button>
  <div id="msg" style="margin-top:8px;color:#666"></div>
  <div id="chart"></div>
  <div id="table"></div>

  <!-- 只引入外部 JS，避免内联脚本被 </script> 提前截断 -->
  <script src="/static/app.js"></script>
</body>
</html>
"""



if __name__ == "__main__":
    app.run(port=8000, debug=True)

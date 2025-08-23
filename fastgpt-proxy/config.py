import os
from dotenv import load_dotenv

load_dotenv()  # 自动读取 .env

def require_env(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise RuntimeError(f"Missing env var: {name}")
    return v


FASTGPT_BASE = require_env("FASTGPT_BASE").rstrip("/")
FASTGPT_CHAT_PATH = "/v1/chat/completions"  # 固定为官方文档的路径
FASTGPT_API_KEY  = require_env("FASTGPT_API_KEY")   # 必填，缺失就报错
DB_URL           = require_env("DB_URL")

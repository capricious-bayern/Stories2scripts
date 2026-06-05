"""
结构化解析 + 重试：把 LLM 返回的字符串解析为 dict/list，失败时清洗后重试。
"""
import json
import re
import logging
from app.errors import AppError

logger = logging.getLogger(__name__)
MAX_RETRIES = 2


def _clean_json(text: str) -> str:
    """去除 markdown 代码围栏和多余前后缀。"""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # 找到第一个 { 或 [ 
    for i, ch in enumerate(text):
        if ch in ("{", "["):
            text = text[i:]
            break
    for i in range(len(text) - 1, -1, -1):
        if text[i] in ("}", "]"):
            text = text[: i + 1]
            break
    return text


def parse_json(raw: str) -> dict | list:
    """解析 LLM 输出为 JSON 对象。失败时自动清洗再试。"""
    for attempt in range(MAX_RETRIES + 1):
        try:
            cleaned = _clean_json(raw) if attempt > 0 else raw.strip()
            return json.loads(cleaned)
        except json.JSONDecodeError:
            if attempt == MAX_RETRIES:
                logger.error(f"JSON parse failed after {MAX_RETRIES} retries. Raw[:200]: {raw[:200]}")
                raise AppError("MODEL_UNPARSEABLE", f"模型返回内容无法解析为 JSON")
    raise AppError("MODEL_UNPARSEABLE")

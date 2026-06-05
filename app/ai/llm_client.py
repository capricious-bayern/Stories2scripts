"""LLM client — LangChain ChatOpenAI + astream (per DESIGN.md §4)."""
import json
import re
from typing import AsyncIterator
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from app.config import get_settings
from app.errors import LLMServiceUnavailable, ModelUnparseable

settings = get_settings()

# Model name is hardcoded per DESIGN.md §4.1 — change here if switching models
_MODEL_NAME = "deepseek/deepseek-v4-pro"

_PURPOSE_CONFIG: dict[str, dict] = {
    "analysis":                  {"temperature": 0.0, "timeout": 600},
    "script":                    {"temperature": 0.0, "timeout": 600},
    "visual_bible":              {"temperature": 0.0, "timeout": 600},
    "visual_prompt":             {"temperature": 0.0, "timeout": 300},
    "yaml_repair":               {"temperature": 0.0, "timeout": 120},
}


def _make_client(purpose: str) -> ChatOpenAI:
    cfg = _PURPOSE_CONFIG.get(purpose, {"temperature": 0.0, "timeout": 600})
    return ChatOpenAI(
        base_url=settings.llm_api_base,
        api_key=settings.glm_api_key,
        model=_MODEL_NAME,
        temperature=cfg["temperature"],
        timeout=cfg["timeout"],
        streaming=True,
    )


async def stream_complete(
    system_prompt: str,
    user_prompt: str,
    purpose: str = "analysis",
) -> AsyncIterator[str]:
    """Stream tokens. Caller is responsible for accumulation."""
    client = _make_client(purpose)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    try:
        async for chunk in client.astream(messages):
            if chunk.content:
                yield chunk.content
    except Exception as exc:
        raise LLMServiceUnavailable() from exc


async def complete(
    system_prompt: str,
    user_prompt: str,
    purpose: str = "analysis",
) -> str:
    """Non-streaming single completion — accumulates stream internally."""
    buf: list[str] = []
    async for token in stream_complete(system_prompt, user_prompt, purpose):
        buf.append(token)
    return "".join(buf)


def parse_json_output(raw: str) -> dict | list:
    """Extract and parse JSON from LLM output (strips markdown fences)."""
    # Strip markdown code fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ModelUnparseable(f"JSON decode error: {exc}") from exc


async def complete_json(
    system_prompt: str,
    user_prompt: str,
    purpose: str = "analysis",
    retries: int = 2,
) -> dict | list:
    """Complete and parse JSON with retry on parse failure."""
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            raw = await complete(system_prompt, user_prompt, purpose)
            return parse_json_output(raw)
        except ModelUnparseable as exc:
            last_err = exc
            if attempt < retries:
                # Ask model to fix its own output
                repair_prompt = (
                    "Your previous output was not valid JSON. "
                    "Return ONLY the valid JSON without any markdown or commentary.\n\n"
                    f"Previous output:\n{raw[:2000]}"
                )
                user_prompt = repair_prompt
                system_prompt = "You are a JSON formatter. Output valid JSON only."
    raise last_err or ModelUnparseable("Max retries exceeded")

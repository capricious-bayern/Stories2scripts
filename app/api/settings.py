"""Settings endpoints (non-sensitive preferences only)."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.config import get_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])
cfg = get_settings()


class PreferencesUpdate(BaseModel):
    default_language: str | None = None
    prompt_bilingual: bool | None = None
    auto_validate_yaml: bool | None = None
    polling_interval_ms: int | None = None


async def _check_llm_available() -> bool:
    """Quick probe — just checks if base URL is configured (not empty)."""
    return bool(cfg.llm_api_base and cfg.glm_api_key and cfg.glm_api_key != "changeme")


@router.get("")
async def get_settings_api(db: AsyncSession = Depends(get_db)):
    row = await repo.get_settings_row(db)
    available = await _check_llm_available()
    return ApiResponse.ok({
        "llm": {
            "available": available,
            "model_label": "已托管模型" if available else "模型未配置",
            "note": "由服务端统一配置，前端不可修改密钥",
        },
        "preferences": row.preferences_json or {
            "default_language": "zh",
            "prompt_bilingual": True,
            "auto_validate_yaml": True,
            "polling_interval_ms": cfg.task_poll_interval,
        },
    })


@router.put("")
async def update_settings_api(body: PreferencesUpdate, db: AsyncSession = Depends(get_db)):
    row = await repo.get_settings_row(db)
    prefs = dict(row.preferences_json or {})
    updates = body.model_dump(exclude_none=True)
    prefs.update(updates)
    updated = await repo.update_settings_row(db, prefs)
    return ApiResponse.ok({"preferences": updated.preferences_json})

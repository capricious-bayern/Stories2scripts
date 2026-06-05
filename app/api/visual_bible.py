from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update
from app.db.base import get_db
from app.db.models import Project, ScriptDocument, VisualBible as VBModel
from app.schemas.visual import VisualBibleGenerateRequest, CharacterDesignUpdate, LockRequest, UnlockRequest
from app.schemas.common import ApiResponse
from app.errors import AppError
from app.tasks.manager import task_manager
from app.ai.pipelines.visual_bible_pipeline import run_visual_bible_generate
from datetime import datetime, timezone

router = APIRouter(prefix="/api/projects/{projectId}/visual-bible", tags=["visual-bible"])


@router.post("/generate", status_code=202)
async def generate_visual_bible(projectId: str, body: VisualBibleGenerateRequest, db: AsyncSession = Depends(get_db)):
    proj = await db.get(Project, projectId)
    if not proj:
        raise AppError("PROJECT_NOT_FOUND")
    script = await db.get(ScriptDocument, projectId)
    if not script:
        raise AppError("PRECONDITION_FAILED", "请先生成剧本")

    doc = script.document_json or {}
    characters = doc.get("characters", [])
    locations = list({s.get("location_name") for a in doc.get("acts", []) for s in a.get("scenes", []) if s.get("location_name")})
    era = proj.tone or "通用"

    existing_vb = await db.get(VBModel, projectId)
    existing_data = existing_vb.data_json if existing_vb else None

    async def _runner(mgr, tid):
        await run_visual_bible_generate(mgr, tid, projectId, characters, locations, era, proj.tone or "", body.preserveLocked, existing_data)

    task_id = await task_manager.create(projectId, "visual_bible_generate", _runner)
    return ApiResponse.ok({"taskId": task_id, "type": "visual_bible_generate", "status": "pending"})


@router.get("")
async def get_visual_bible(projectId: str, db: AsyncSession = Depends(get_db)):
    vb = await db.get(VBModel, projectId)
    if not vb:
        raise AppError("PROJECT_NOT_FOUND", "视觉设定尚未生成")
    data = vb.data_json or {}
    return ApiResponse.ok({
        "id": vb.id, "projectId": projectId, "status": vb.status,
        "globalStyle": data.get("global_style", {}),
        "characters": data.get("characters", []),
        "locations": data.get("locations", []),
        "createdAt": vb.created_at.isoformat(),
        "updatedAt": vb.updated_at.isoformat(),
    })


@router.put("/characters/{characterId}")
async def update_character_design(projectId: str, characterId: str, body: CharacterDesignUpdate, db: AsyncSession = Depends(get_db)):
    vb = await db.get(VBModel, projectId)
    if not vb:
        raise AppError("PROJECT_NOT_FOUND", "视觉设定不存在")
    data = dict(vb.data_json or {})
    chars = data.get("characters", [])
    char = next((c for c in chars if c.get("id") == characterId or c.get("character_id") == characterId), None)
    if not char:
        raise AppError("PROJECT_NOT_FOUND", f"角色 {characterId} 不存在")
    if char.get("locked"):
        locked_fields = char.get("locked_fields", ["appearance", "visual_anchor", "consistency_prompt", "negative_prompt"])
        for f in locked_fields:
            body_val = getattr(body, f.replace("_", ""), None) or getattr(body, f, None)
            if body_val is not None:
                raise AppError("CONFLICT", f"角色已锁定，请先解锁后修改字段 {f}")
    if body.appearance: char["appearance"] = {**char.get("appearance", {}), **body.appearance}
    if body.visualAnchor is not None: char["visual_anchor"] = body.visualAnchor
    if body.consistencyPrompt is not None: char["consistency_prompt"] = body.consistencyPrompt
    if body.negativePrompt is not None: char["negative_prompt"] = body.negativePrompt
    if body.promptZh is not None: char["prompt_zh"] = body.promptZh
    if body.promptEn is not None: char["prompt_en"] = body.promptEn
    if body.variants is not None: char["variants"] = body.variants
    vb.data_json = data
    vb.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return ApiResponse.ok({**char, "downstreamPromptsStale": True})


@router.post("/characters/{characterId}/lock")
async def lock_character(projectId: str, characterId: str, body: LockRequest, db: AsyncSession = Depends(get_db)):
    vb = await db.get(VBModel, projectId)
    if not vb:
        raise AppError("PROJECT_NOT_FOUND")
    data = dict(vb.data_json or {})
    char = next((c for c in data.get("characters", []) if c.get("id") == characterId or c.get("character_id") == characterId), None)
    if not char:
        raise AppError("PROJECT_NOT_FOUND", "角色不存在")
    char["locked"] = True
    char["locked_fields"] = body.fields or ["appearance", "visual_anchor", "consistency_prompt", "negative_prompt"]
    vb.data_json = data
    vb.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return ApiResponse.ok({"locked": True, "lockedFields": char["locked_fields"]})


@router.post("/characters/{characterId}/unlock")
async def unlock_character(projectId: str, characterId: str, body: UnlockRequest, db: AsyncSession = Depends(get_db)):
    if not body.confirm:
        raise AppError("VALIDATION_ERROR", "请确认解锁（confirm=true）")
    vb = await db.get(VBModel, projectId)
    if not vb:
        raise AppError("PROJECT_NOT_FOUND")
    data = dict(vb.data_json or {})
    char = next((c for c in data.get("characters", []) if c.get("id") == characterId or c.get("character_id") == characterId), None)
    if not char:
        raise AppError("PROJECT_NOT_FOUND", "角色不存在")
    char["locked"] = False
    char["locked_fields"] = []
    vb.data_json = data
    vb.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return ApiResponse.ok({"locked": False})

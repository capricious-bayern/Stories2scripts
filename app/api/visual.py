"""Visual Bible and Visual Prompts endpoints."""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.schemas.visual import (
    VisualBibleGenerateRequest, VisualBibleOut,
    CharacterDesignUpdate, LockRequest, UnlockRequest,
    VisualPromptsGenerateRequest, RegenerateSceneRequest, RegenerateKeyframeRequest
)
from app.schemas.task import TaskCreateResponse
from app.errors import ProjectNotFound, PreconditionFailed, ConflictError
from app.tasks import manager as task_mgr
from app.ai.pipelines import visual_bible_pipeline, visual_prompt_pipeline
from app.services.export_service import prompts_to_json

router = APIRouter(prefix="/api/projects/{project_id}", tags=["visual"])


# ── Visual Bible ───────────────────────────────────────────────────────────
@router.post("/visual-bible/generate")
async def generate_visual_bible(project_id: str, body: VisualBibleGenerateRequest,
                                db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    if not (proj.flags_json or {}).get("script_generated"):
        raise PreconditionFailed("Please generate the script before visual bible")

    existing = await repo.find_running_task(db, project_id, "visual_bible_generate")
    if existing:
        return ApiResponse.ok(TaskCreateResponse(
            task_id=existing.id, type="visual_bible_generate", status=existing.status
        ))

    task_id = await task_mgr.create_task(project_id, "visual_bible_generate")
    opts = body.model_dump()

    async def _run(tid: str):
        await visual_bible_pipeline.run(tid, project_id, opts)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="visual_bible_generate"))


@router.get("/visual-bible")
async def get_visual_bible(project_id: str, db: AsyncSession = Depends(get_db)):
    vb = await repo.get_visual_bible(db, project_id)
    if not vb:
        return ApiResponse.fail("NOT_FOUND", "Visual Bible not yet generated")
    return ApiResponse.ok({
        "id": vb.id, "project_id": vb.project_id,
        "status": vb.status, "data": vb.data_json,
        "created_at": vb.created_at.isoformat(),
        "updated_at": vb.updated_at.isoformat(),
    })


@router.put("/visual-bible/characters/{character_id}")
async def update_character_design(project_id: str, character_id: str,
                                   body: CharacterDesignUpdate,
                                   db: AsyncSession = Depends(get_db)):
    vb = await repo.get_visual_bible(db, project_id)
    if not vb:
        raise PreconditionFailed("Visual Bible not generated")

    data = vb.data_json.copy()
    chars = data.get("characters", [])
    char = next((c for c in chars if c.get("id") == character_id), None)
    if not char:
        return ApiResponse.fail("NOT_FOUND", f"Character design {character_id} not found")

    if char.get("locked"):
        locked_fields = char.get("locked_fields", [
            "appearance", "visual_anchor", "consistency_prompt", "negative_prompt"
        ])
        update_dict = body.model_dump(exclude_none=True)
        for field in locked_fields:
            if field in update_dict:
                return ApiResponse.fail("CONFLICT",
                                        f"Field '{field}' is locked. Please unlock first.", 409)

    update_dict = body.model_dump(exclude_none=True, exclude={"version"})
    char.update(update_dict)

    await repo.upsert_visual_bible(db, project_id, {"data_json": data})

    # Mark downstream prompts as stale
    prompts = await repo.list_visual_prompts(db, project_id)
    for vp in prompts:
        vp_data = vp.data_json or {}
        if character_id in vp_data.get("referenced_characters", []) or \
           char.get("character_id", "") in vp_data.get("referenced_characters", []):
            await repo.upsert_visual_prompt(db, project_id, vp.scene_id,
                                             {"stale": True, "data_json": {**vp_data, "stale": True}})

    await repo.update_project(db, project_id, {
        "flags_json": {**(vb.data_json or {}), "visual_prompts_stale": True}
    })

    return ApiResponse.ok({**char, "downstream_prompts_stale": True})


@router.post("/visual-bible/characters/{character_id}/lock")
async def lock_character(project_id: str, character_id: str,
                          body: LockRequest, db: AsyncSession = Depends(get_db)):
    vb = await repo.get_visual_bible(db, project_id)
    if not vb:
        raise PreconditionFailed("Visual Bible not generated")
    data = vb.data_json.copy()
    chars = data.get("characters", [])
    char = next((c for c in chars if c.get("id") == character_id), None)
    if not char:
        return ApiResponse.fail("NOT_FOUND", f"Character {character_id} not found")
    char["locked"] = True
    if body.fields:
        char["locked_fields"] = body.fields
    await repo.upsert_visual_bible(db, project_id, {"data_json": data})
    return ApiResponse.ok({"locked": True, "locked_fields": char.get("locked_fields", [])})


@router.post("/visual-bible/characters/{character_id}/unlock")
async def unlock_character(project_id: str, character_id: str,
                            body: UnlockRequest, db: AsyncSession = Depends(get_db)):
    if not body.confirm:
        return ApiResponse.fail("VALIDATION_ERROR", "Please confirm unlock (confirm=true)")
    vb = await repo.get_visual_bible(db, project_id)
    if not vb:
        raise PreconditionFailed("Visual Bible not generated")
    data = vb.data_json.copy()
    chars = data.get("characters", [])
    char = next((c for c in chars if c.get("id") == character_id), None)
    if not char:
        return ApiResponse.fail("NOT_FOUND", f"Character {character_id} not found")
    char["locked"] = False
    char["locked_fields"] = []
    await repo.upsert_visual_bible(db, project_id, {"data_json": data})
    return ApiResponse.ok({"locked": False})


# ── Visual Prompts ─────────────────────────────────────────────────────────
@router.post("/visual-prompts/generate")
async def generate_visual_prompts(project_id: str, body: VisualPromptsGenerateRequest,
                                   db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    if not (proj.flags_json or {}).get("visual_bible_generated"):
        raise PreconditionFailed("Please generate Visual Bible before prompts")

    existing = await repo.find_running_task(db, project_id, "visual_prompts_generate")
    if existing:
        return ApiResponse.ok(TaskCreateResponse(
            task_id=existing.id, type="visual_prompts_generate", status=existing.status
        ))

    task_id = await task_mgr.create_task(project_id, "visual_prompts_generate")
    opts = body.model_dump()

    async def _run(tid: str):
        await visual_prompt_pipeline.run(tid, project_id, opts)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="visual_prompts_generate"))


@router.get("/visual-prompts")
async def get_visual_prompts(project_id: str,
                              scene_id: str | None = Query(None),
                              language: str = Query("both"),
                              db: AsyncSession = Depends(get_db)):
    vps = await repo.list_visual_prompts(db, project_id, scene_id)
    if not vps:
        return ApiResponse.fail("NOT_FOUND", "Visual Prompts not yet generated")
    result = []
    for vp in vps:
        d = vp.data_json or {}
        result.append({
            "scene_id": vp.scene_id,
            "scene_title": d.get("scene_title", ""),
            "referenced_characters": d.get("referenced_characters", []),
            "referenced_locations": d.get("referenced_locations", []),
            "scene_cover": d.get("scene_cover", {}),
            "keyframes": d.get("keyframes", []),
            "stale": vp.stale,
            "generated_at": vp.generated_at.isoformat() if vp.generated_at else None,
        })
    return ApiResponse.ok({
        "generated_at": vps[0].generated_at.isoformat() if vps[0].generated_at else None,
        "stale": any(v.stale for v in vps),
        "scenes": result,
    })


@router.post("/scenes/{scene_id}/visual-prompts/regenerate")
async def regenerate_scene_prompts(project_id: str, scene_id: str,
                                    body: RegenerateSceneRequest,
                                    db: AsyncSession = Depends(get_db)):
    task_id = await task_mgr.create_task(project_id, "visual_prompts_generate")
    opts = {"scene_ids": [scene_id], **body.model_dump()}

    async def _run(tid: str):
        await visual_prompt_pipeline.run(tid, project_id, opts)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="visual_prompts_generate"))


@router.post("/scenes/{scene_id}/keyframes/{keyframe_id}/regenerate")
async def regenerate_keyframe(project_id: str, scene_id: str, keyframe_id: str,
                               body: RegenerateKeyframeRequest,
                               db: AsyncSession = Depends(get_db)):
    # For single keyframe, we regenerate the scene and the caller picks the updated keyframe
    task_id = await task_mgr.create_task(project_id, "visual_prompts_generate")
    opts = {"scene_ids": [scene_id], "language": body.language,
            "target_keyframe_id": keyframe_id, "variant_ids": body.variant_ids}

    async def _run(tid: str):
        await visual_prompt_pipeline.run(tid, project_id, opts)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="visual_prompts_generate"))


@router.get("/export/prompts")
async def export_prompts(project_id: str,
                          format: str = Query("json"),
                          language: str = Query("both"),
                          db: AsyncSession = Depends(get_db)):
    vps = await repo.list_visual_prompts(db, project_id)
    if not vps:
        raise PreconditionFailed("配图 Prompt 尚未生成。请先生成视觉设定，再生成配图 Prompt。")
    proj = await repo.get_project(db, project_id)
    slug = (proj.name if proj else project_id)[:30]
    data = prompts_to_json([{"scene_id": v.scene_id, **v.data_json} for v in vps], language)
    content = json.dumps(data, ensure_ascii=False, indent=2)
    from urllib.parse import quote
    filename = f"{slug}-prompts.json"
    disp = f'attachment; filename="{filename.encode("ascii","ignore").decode()}"; filename*=UTF-8\'\'{quote(filename)}'
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": disp},
    )

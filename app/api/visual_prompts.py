from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.base import get_db
from app.db.models import Project, ScriptDocument, VisualBible, VisualPrompt
from app.schemas.visual import VisualPromptsGenerateRequest, SceneRegenerateRequest, KeyframeRegenerateRequest
from app.schemas.common import ApiResponse
from app.errors import AppError
from app.tasks.manager import task_manager
from app.ai.pipelines.visual_prompt_pipeline import run_visual_prompts_generate

router = APIRouter(prefix="/api/projects/{projectId}", tags=["visual-prompts"])


@router.post("/visual-prompts/generate", status_code=202)
async def generate_visual_prompts(projectId: str, body: VisualPromptsGenerateRequest, db: AsyncSession = Depends(get_db)):
    vb = await db.get(VisualBible, projectId)
    if not vb or vb.status != "generated":
        raise AppError("PRECONDITION_FAILED", "请先生成视觉设定")
    script = await db.get(ScriptDocument, projectId)
    if not script:
        raise AppError("PRECONDITION_FAILED", "请先生成剧本")

    doc = script.document_json or {}
    scenes = [s for a in doc.get("acts", []) for s in a.get("scenes", [])]
    vb_data = vb.data_json or {}

    async def _runner(mgr, tid):
        await run_visual_prompts_generate(mgr, tid, projectId, scenes, vb_data, body.keyframesPerScene)

    task_id = await task_manager.create(projectId, "visual_prompts_generate", _runner)
    return ApiResponse.ok({"taskId": task_id, "type": "visual_prompts_generate", "status": "pending"})


@router.get("/visual-prompts")
async def get_visual_prompts(projectId: str, sceneId: str | None = None, db: AsyncSession = Depends(get_db)):
    stmt = select(VisualPrompt).where(VisualPrompt.project_id == projectId)
    if sceneId:
        stmt = stmt.where(VisualPrompt.scene_id == sceneId)
    result = await db.execute(stmt)
    prompts = result.scalars().all()
    scenes_data = [p.data_json for p in prompts]
    return ApiResponse.ok({"stale": False, "scenes": scenes_data})


@router.post("/scenes/{sceneId}/visual-prompts/regenerate")
async def regenerate_scene_prompts(projectId: str, sceneId: str, body: SceneRegenerateRequest, db: AsyncSession = Depends(get_db)):
    vb = await db.get(VisualBible, projectId)
    if not vb:
        raise AppError("PRECONDITION_FAILED", "视觉设定不存在")
    script = await db.get(ScriptDocument, projectId)
    if not script:
        raise AppError("PRECONDITION_FAILED", "剧本不存在")

    doc = script.document_json or {}
    scene = next((s for a in doc.get("acts", []) for s in a.get("scenes", []) if s.get("id") == sceneId), None)
    if not scene:
        raise AppError("PROJECT_NOT_FOUND", f"场景 {sceneId} 不存在")

    async def _runner(mgr, tid):
        await run_visual_prompts_generate(mgr, tid, projectId, [scene], vb.data_json or {}, 3)

    task_id = await task_manager.create(projectId, "visual_prompts_generate", _runner)
    return ApiResponse.ok({"taskId": task_id, "status": "pending"})


@router.post("/scenes/{sceneId}/keyframes/{keyframeId}/regenerate")
async def regenerate_keyframe(projectId: str, sceneId: str, keyframeId: str, body: KeyframeRegenerateRequest, db: AsyncSession = Depends(get_db)):
    # Simplified: reuse scene regeneration, the pipeline will regenerate all keyframes
    vb = await db.get(VisualBible, projectId)
    script = await db.get(ScriptDocument, projectId)
    if not vb or not script:
        raise AppError("PRECONDITION_FAILED", "视觉设定或剧本不存在")
    doc = script.document_json or {}
    scene = next((s for a in doc.get("acts", []) for s in a.get("scenes", []) if s.get("id") == sceneId), None)
    if not scene:
        raise AppError("PROJECT_NOT_FOUND", "场景不存在")

    async def _runner(mgr, tid):
        await run_visual_prompts_generate(mgr, tid, projectId, [scene], vb.data_json or {}, 3)

    task_id = await task_manager.create(projectId, "visual_prompts_generate", _runner)
    return ApiResponse.ok({"taskId": task_id, "status": "pending"})

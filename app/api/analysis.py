"""Analysis endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.schemas.analysis import AnalysisOut, AnalysisConfirmRequest
from app.schemas.task import TaskCreateResponse
from app.errors import ProjectNotFound, ChapterCountInsufficient, PreconditionFailed
from app.tasks import manager as task_mgr
from app.ai.pipelines import analysis_pipeline

router = APIRouter(prefix="/api/projects/{project_id}", tags=["analysis"])


def _to_analysis_out(analysis) -> AnalysisOut:
    data = analysis.data_json or {}
    # Remap relationship keys: 'from'/'to' → 'from_character_id'/'to_character_id'
    relationships = []
    for r in data.get("relationships", []):
        r2 = dict(r)
        if "from" in r2 and "from_character_id" not in r2:
            r2["from_character_id"] = r2.pop("from")
        if "to" in r2 and "to_character_id" not in r2:
            r2["to_character_id"] = r2.pop("to")
        relationships.append(r2)
    return AnalysisOut(
        id=analysis.id,
        project_id=analysis.project_id,
        status=analysis.status,
        summary=analysis.summary,
        characters=data.get("characters", []),
        relationships=relationships,
        key_events=data.get("key_events", []),
        scene_candidates=data.get("scene_candidates", []),
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
    )


@router.post("/analysis")
async def start_analysis(project_id: str, db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)

    chapter_count = await repo.count_chapters(db, project_id)
    if chapter_count < 3:
        raise ChapterCountInsufficient(chapter_count)

    # Idempotent: return existing running task
    existing = await repo.find_running_task(db, project_id, "analysis")
    if existing:
        return ApiResponse.ok(TaskCreateResponse(
            task_id=existing.id, type="analysis", status=existing.status
        ))

    task_id = await task_mgr.create_task(project_id, "analysis")

    async def _run(tid: str):
        await analysis_pipeline.run(tid, project_id)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="analysis"))


@router.get("/analysis")
async def get_analysis(project_id: str, db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    analysis = await repo.get_analysis(db, project_id)
    if not analysis:
        return ApiResponse.fail("NOT_FOUND", "Analysis not yet generated", retryable=False)
    return ApiResponse.ok(_to_analysis_out(analysis))


@router.post("/analysis/confirm")
async def confirm_analysis(project_id: str, body: AnalysisConfirmRequest,
                           db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    analysis = await repo.get_analysis(db, project_id)
    if not analysis:
        raise PreconditionFailed("Analysis not generated yet")

    # Apply optional edits to data_json
    if body.edits:
        data = analysis.data_json.copy()
        data.update(body.edits)
        await repo.upsert_analysis(db, project_id, {"data_json": data})

    updated = await repo.upsert_analysis(db, project_id, {"status": "confirmed"})
    await repo.update_project(db, project_id, {
        "stage": "analysis_confirmed",
        "flags_json": {**(proj.flags_json or {}), "analysis_confirmed": True},
    })
    return ApiResponse.ok(_to_analysis_out(updated))

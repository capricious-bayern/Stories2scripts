"""Project CRUD endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.db.models import Project as ProjectModel
from app.schemas.common import ApiResponse, PaginatedData
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectOut, ProjectListItem, ProjectSettings, ProjectFlags, TaskSummary
)
from app.schemas.task import TaskOut
from app.errors import ProjectNotFound, ConflictError
import re

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _stage_progress(project: ProjectModel, active_tasks: list) -> int:
    if active_tasks:
        return active_tasks[0].progress
    stage_map = {
        "draft": 5, "input_ready": 15, "analyzed": 30,
        "analysis_confirmed": 40, "script_ready": 60,
        "yaml_validated": 70, "visual_bible_ready": 85,
        "visual_prompts_ready": 95, "exported": 100,
    }
    return stage_map.get(project.stage, 0)


def _to_project_out(project: ProjectModel, active_tasks: list) -> ProjectOut:
    settings_data = project.settings_json or {}
    flags_data = project.flags_json or {}
    return ProjectOut(
        id=project.id,
        name=project.name,
        source_title=project.source_title,
        adaptation_type=project.adaptation_type,
        target_episodes=project.target_episodes,
        target_duration_min=project.target_duration_min,
        tone=project.tone,
        note=project.note,
        stage=project.stage,
        stage_progress=_stage_progress(project, active_tasks),
        settings=ProjectSettings(**settings_data),
        flags=ProjectFlags(**flags_data),
        chapter_count=project.chapter_count,  # type: ignore[attr-defined]
        is_example=project.is_example,
        cover_image=project.cover_image,
        active_tasks=[TaskSummary(
            id=t.id, type=t.type, status=t.status,
            progress=t.progress, stage=t.stage, stage_label=t.stage_label
        ) for t in active_tasks],
        version=project.version,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.post("", status_code=201)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    slug = re.sub(r"[^\w]", "-", body.name.lower())[:40]
    data = body.model_dump()
    settings_dict = data.pop("settings", {})
    proj = await repo.create_project(db, {
        **data,
        "settings_json": settings_dict,
        "flags_json": {},
    })
    chapters = await repo.list_chapters(db, proj.id)
    proj.chapter_count = len(chapters)  # type: ignore[attr-defined]
    return ApiResponse.ok(_to_project_out(proj, []))


@router.get("")
async def list_projects(
    q: str = Query(""),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_examples: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    items, total = await repo.list_projects(db, q=q, page=page, page_size=page_size,
                                             include_examples=include_examples)
    result = []
    for p in items:
        chapters = await repo.list_chapters(db, p.id)
        active_tasks = await repo.list_active_tasks(db, p.id)
        active_status = active_tasks[0].status if active_tasks else None
        result.append(ProjectListItem(
            id=p.id, name=p.name,
            adaptation_type=p.adaptation_type,
            stage=p.stage,
            stage_progress=_stage_progress(p, active_tasks),
            chapter_count=len(chapters),
            is_example=p.is_example,
            cover_image=p.cover_image,
            note=p.note,
            active_task_status=active_status,
            updated_at=p.updated_at,
        ))
    return ApiResponse.ok(PaginatedData(items=result, page=page, page_size=page_size, total=total))


@router.get("/{project_id}")
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    chapters = await repo.list_chapters(db, project_id)
    active_tasks = await repo.list_active_tasks(db, project_id)
    proj.chapter_count = len(chapters)  # type: ignore[attr-defined]
    return ApiResponse.ok(_to_project_out(proj, active_tasks))


@router.put("/{project_id}")
async def update_project(project_id: str, body: ProjectUpdate,
                         db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    if body.version is not None and body.version != proj.version:
        raise ConflictError()
    update_data = body.model_dump(exclude_none=True, exclude={"version"})
    if "settings" in update_data:
        update_data["settings_json"] = update_data.pop("settings")
    update_data["version"] = proj.version + 1
    updated = await repo.update_project(db, project_id, update_data)
    chapters = await repo.list_chapters(db, project_id)
    updated.chapter_count = len(chapters)  # type: ignore[attr-defined]
    return ApiResponse.ok(_to_project_out(updated, []))


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    deleted = await repo.delete_project(db, project_id)
    if not deleted:
        raise ProjectNotFound(project_id)

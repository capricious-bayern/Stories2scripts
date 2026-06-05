"""Task polling and cancel endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.schemas.task import TaskOut
from app.errors import ProjectNotFound, ConflictError
from app.tasks import manager as task_mgr

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def _to_task_out(task) -> TaskOut:
    return TaskOut(
        id=task.id,
        project_id=task.project_id,
        type=task.type,
        status=task.status,
        progress=task.progress,
        stage=task.stage,
        stage_label=task.stage_label,
        cancelable=task.cancelable,
        result=task.result_json,
        error=task.error_json,
        started_at=task.started_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


@router.get("/{task_id}")
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await repo.get_task(db, task_id)
    if not task:
        return ApiResponse.fail("NOT_FOUND", f"Task {task_id} not found")
    return ApiResponse.ok(_to_task_out(task))


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, db: AsyncSession = Depends(get_db)):
    task = await repo.get_task(db, task_id)
    if not task:
        return ApiResponse.fail("NOT_FOUND", f"Task {task_id} not found")
    if task.status in ("succeeded", "failed", "canceled"):
        raise ConflictError(f"Task already in terminal state: {task.status}")
    if not task.cancelable:
        return ApiResponse.fail("VALIDATION_ERROR", "This task cannot be canceled")
    await task_mgr.cancel_task(task_id)
    return ApiResponse.ok({"id": task_id, "status": "canceled"})

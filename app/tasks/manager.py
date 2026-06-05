"""AsyncTaskManager — DB-persisted task state machine with asyncio execution."""
import asyncio
import uuid
from datetime import datetime, timezone
from typing import Callable, Awaitable
from app.db.base import AsyncSessionLocal
from app.db import repositories as repo


STAGE_LABELS: dict[str, dict[str, str]] = {
    "analysis": {
        "reading_chapters": "正在读取章节",
        "extracting_characters": "正在提取角色",
        "building_relationships": "正在构建关系",
        "detecting_events": "正在识别关键事件",
        "selecting_scenes": "正在筛选候选场景",
        "summarizing": "正在生成摘要",
    },
    "script_generate": {
        "planning_structure": "正在规划剧本结构",
        "drafting_acts": "正在起草幕结构",
        "drafting_scenes": "正在编写场景",
        "writing_dialogue": "正在写对白",
        "quality_check": "正在进行质量评估",
        "serializing_yaml": "正在序列化为 YAML",
    },
    "visual_bible_generate": {
        "global_style": "正在生成全局视觉风格",
        "character_designs": "正在生成角色视觉设定",
        "location_designs": "正在生成地点设定",
        "consistency_prompts": "正在生成一致性 Prompt",
    },
    "visual_prompts_generate": {
        "scene_cover": "正在生成场景封面 Prompt",
        "keyframes": "正在生成关键镜头 Prompt",
        "consistency_merge": "正在合并一致性描述",
    },
    "yaml_repair": {
        "parsing": "正在解析 YAML",
        "fixing_syntax": "正在修复语法",
        "fixing_schema": "正在修复 Schema 问题",
        "fixing_refs": "正在修复引用",
    },
}

# Active asyncio tasks: task_id -> asyncio.Task
_running: dict[str, asyncio.Task] = {}
# Cancel flags
_cancel_flags: dict[str, bool] = {}


async def create_task(project_id: str, task_type: str, cancelable: bool = True) -> str:
    task_id = f"task_{uuid.uuid4().hex[:16]}"
    async with AsyncSessionLocal() as db:
        await repo.create_task(db, {
            "id": task_id,
            "project_id": project_id,
            "type": task_type,
            "status": "pending",
            "progress": 0,
            "cancelable": cancelable,
        })
    return task_id


async def submit(task_id: str, coro_factory: Callable[[str], Awaitable[None]]) -> None:
    """Submit a coroutine to run the task. Fire-and-forget."""
    _cancel_flags[task_id] = False
    loop = asyncio.get_event_loop()
    t = loop.create_task(_run(task_id, coro_factory))
    _running[task_id] = t


async def _run(task_id: str, coro_factory: Callable[[str], Awaitable[None]]) -> None:
    async with AsyncSessionLocal() as db:
        await repo.update_task(db, task_id, {
            "status": "running",
            "started_at": datetime.now(timezone.utc),
        })
    try:
        await coro_factory(task_id)
        async with AsyncSessionLocal() as db:
            await repo.update_task(db, task_id, {
                "status": "succeeded",
                "progress": 100,
            })
    except asyncio.CancelledError:
        async with AsyncSessionLocal() as db:
            await repo.update_task(db, task_id, {"status": "canceled"})
    except Exception as exc:
        async with AsyncSessionLocal() as db:
            await repo.update_task(db, task_id, {
                "status": "failed",
                "error_json": {"code": "TASK_FAILED", "message": str(exc), "retryable": True},
            })
    finally:
        _running.pop(task_id, None)
        _cancel_flags.pop(task_id, None)


async def update_progress(task_id: str, progress: int, stage: str,
                          task_type: str = "") -> None:
    label = STAGE_LABELS.get(task_type, {}).get(stage, stage)
    async with AsyncSessionLocal() as db:
        await repo.update_task(db, task_id, {
            "progress": progress,
            "stage": stage,
            "stage_label": label,
        })


def should_cancel(task_id: str) -> bool:
    return _cancel_flags.get(task_id, False)


async def cancel_task(task_id: str) -> bool:
    _cancel_flags[task_id] = True
    t = _running.get(task_id)
    if t:
        t.cancel()
        return True
    # Task might be pending in DB but not yet submitted to asyncio
    async with AsyncSessionLocal() as db:
        await repo.update_task(db, task_id, {"status": "canceled"})
    return True

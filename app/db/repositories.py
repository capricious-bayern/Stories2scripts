"""Data access layer — thin wrappers over SQLAlchemy sessions."""
from datetime import datetime, timezone
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Project, Chapter, NovelAnalysis, ScriptDocument, VisualBible, VisualPrompt, Task, Settings


# ── Project ────────────────────────────────────────────────────────────────
async def create_project(db: AsyncSession, data: dict) -> Project:
    proj = Project(**data)
    db.add(proj)
    await db.commit()
    await db.refresh(proj)
    return proj


async def get_project(db: AsyncSession, project_id: str) -> Project | None:
    return await db.get(Project, project_id)


async def list_projects(db: AsyncSession, q: str = "", page: int = 1,
                        page_size: int = 20, include_examples: bool = True):
    stmt = select(Project)
    if q:
        stmt = stmt.where(Project.name.contains(q))
    if not include_examples:
        stmt = stmt.where(Project.is_example == False)  # noqa: E712
    stmt = stmt.order_by(Project.updated_at.desc())
    total_stmt = select(Project)
    if q:
        total_stmt = total_stmt.where(Project.name.contains(q))
    result = await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
    total_result = await db.execute(total_stmt)
    items = result.scalars().all()
    total = len(total_result.scalars().all())
    return items, total


async def update_project(db: AsyncSession, project_id: str, data: dict) -> Project | None:
    proj = await db.get(Project, project_id)
    if not proj:
        return None
    for k, v in data.items():
        setattr(proj, k, v)
    proj.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(proj)
    return proj


async def delete_project(db: AsyncSession, project_id: str) -> bool:
    proj = await db.get(Project, project_id)
    if not proj:
        return False
    await db.delete(proj)
    await db.commit()
    return True


# ── Chapter ────────────────────────────────────────────────────────────────
async def create_chapter(db: AsyncSession, data: dict) -> Chapter:
    ch = Chapter(**data)
    db.add(ch)
    await db.commit()
    await db.refresh(ch)
    return ch


async def get_chapter(db: AsyncSession, chapter_id: str) -> Chapter | None:
    return await db.get(Chapter, chapter_id)


async def list_chapters(db: AsyncSession, project_id: str) -> list[Chapter]:
    result = await db.execute(
        select(Chapter).where(Chapter.project_id == project_id).order_by(Chapter.order)
    )
    return list(result.scalars().all())


async def update_chapter(db: AsyncSession, chapter_id: str, data: dict) -> Chapter | None:
    ch = await db.get(Chapter, chapter_id)
    if not ch:
        return None
    for k, v in data.items():
        setattr(ch, k, v)
    ch.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(ch)
    return ch


async def delete_chapter(db: AsyncSession, chapter_id: str) -> bool:
    ch = await db.get(Chapter, chapter_id)
    if not ch:
        return False
    await db.delete(ch)
    await db.commit()
    return True


async def count_chapters(db: AsyncSession, project_id: str) -> int:
    result = await db.execute(
        select(Chapter).where(Chapter.project_id == project_id)
    )
    return len(result.scalars().all())


# ── Analysis ───────────────────────────────────────────────────────────────
async def upsert_analysis(db: AsyncSession, project_id: str, data: dict) -> NovelAnalysis:
    result = await db.execute(
        select(NovelAnalysis).where(NovelAnalysis.project_id == project_id)
    )
    analysis = result.scalar_one_or_none()
    if analysis:
        for k, v in data.items():
            setattr(analysis, k, v)
        analysis.updated_at = datetime.now(timezone.utc)
    else:
        analysis = NovelAnalysis(project_id=project_id, **data)
        db.add(analysis)
    await db.commit()
    await db.refresh(analysis)
    return analysis


async def get_analysis(db: AsyncSession, project_id: str) -> NovelAnalysis | None:
    result = await db.execute(
        select(NovelAnalysis).where(NovelAnalysis.project_id == project_id)
    )
    return result.scalar_one_or_none()


# ── Script ─────────────────────────────────────────────────────────────────
async def upsert_script(db: AsyncSession, project_id: str, data: dict) -> ScriptDocument:
    result = await db.execute(
        select(ScriptDocument).where(ScriptDocument.project_id == project_id)
    )
    script = result.scalar_one_or_none()
    if script:
        for k, v in data.items():
            setattr(script, k, v)
        script.updated_at = datetime.now(timezone.utc)
    else:
        script = ScriptDocument(project_id=project_id, **data)
        db.add(script)
    await db.commit()
    await db.refresh(script)
    return script


async def get_script(db: AsyncSession, project_id: str) -> ScriptDocument | None:
    result = await db.execute(
        select(ScriptDocument).where(ScriptDocument.project_id == project_id)
    )
    return result.scalar_one_or_none()


# ── Visual Bible ───────────────────────────────────────────────────────────
async def upsert_visual_bible(db: AsyncSession, project_id: str, data: dict) -> VisualBible:
    result = await db.execute(
        select(VisualBible).where(VisualBible.project_id == project_id)
    )
    vb = result.scalar_one_or_none()
    if vb:
        for k, v in data.items():
            setattr(vb, k, v)
        vb.updated_at = datetime.now(timezone.utc)
    else:
        vb = VisualBible(project_id=project_id, **data)
        db.add(vb)
    await db.commit()
    await db.refresh(vb)
    return vb


async def get_visual_bible(db: AsyncSession, project_id: str) -> VisualBible | None:
    result = await db.execute(
        select(VisualBible).where(VisualBible.project_id == project_id)
    )
    return result.scalar_one_or_none()


# ── Visual Prompts ─────────────────────────────────────────────────────────
async def upsert_visual_prompt(db: AsyncSession, project_id: str, scene_id: str,
                                data: dict) -> VisualPrompt:
    result = await db.execute(
        select(VisualPrompt).where(
            VisualPrompt.project_id == project_id,
            VisualPrompt.scene_id == scene_id
        )
    )
    vp = result.scalar_one_or_none()
    if vp:
        for k, v in data.items():
            setattr(vp, k, v)
    else:
        vp = VisualPrompt(project_id=project_id, scene_id=scene_id, **data)
        db.add(vp)
    await db.commit()
    await db.refresh(vp)
    return vp


async def list_visual_prompts(db: AsyncSession, project_id: str,
                               scene_id: str | None = None) -> list[VisualPrompt]:
    stmt = select(VisualPrompt).where(VisualPrompt.project_id == project_id)
    if scene_id:
        stmt = stmt.where(VisualPrompt.scene_id == scene_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


# ── Tasks ──────────────────────────────────────────────────────────────────
async def create_task(db: AsyncSession, data: dict) -> Task:
    task = Task(**data)
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def get_task(db: AsyncSession, task_id: str) -> Task | None:
    return await db.get(Task, task_id)


async def update_task(db: AsyncSession, task_id: str, data: dict) -> Task | None:
    task = await db.get(Task, task_id)
    if not task:
        return None
    for k, v in data.items():
        setattr(task, k, v)
    task.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(task)
    return task


async def list_active_tasks(db: AsyncSession, project_id: str) -> list[Task]:
    result = await db.execute(
        select(Task).where(
            Task.project_id == project_id,
            Task.status.in_(["pending", "running"])
        )
    )
    return list(result.scalars().all())


async def find_running_task(db: AsyncSession, project_id: str, task_type: str) -> Task | None:
    result = await db.execute(
        select(Task).where(
            Task.project_id == project_id,
            Task.type == task_type,
            Task.status.in_(["pending", "running"])
        )
    )
    return result.scalar_one_or_none()


# ── Settings ───────────────────────────────────────────────────────────────
async def get_settings_row(db: AsyncSession) -> Settings:
    row = await db.get(Settings, 1)
    if not row:
        row = Settings(id=1, preferences_json={})
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


async def update_settings_row(db: AsyncSession, preferences: dict) -> Settings:
    row = await get_settings_row(db)
    row.preferences_json = preferences
    row.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(row)
    return row

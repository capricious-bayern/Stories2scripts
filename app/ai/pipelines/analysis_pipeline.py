"""Novel analysis pipeline."""
import re
from app.ai import llm_client
from app.ai.prompts import analysis as prompts
from app.tasks import manager as task_mgr
from app.db.base import AsyncSessionLocal
from app.db import repositories as repo


def _make_slug(name: str) -> str:
    """Simple slug from Chinese/English name."""
    import unicodedata
    # Basic: strip non-alnum, lowercase
    slug = re.sub(r"[^\w]", "_", name.lower()).strip("_")
    return slug or "char"


def _ensure_ids(data: dict) -> dict:
    """Ensure all characters/relationships have stable IDs."""
    used_slugs: dict[str, int] = {}
    for char in data.get("characters", []):
        if not char.get("id"):
            base = _make_slug(char.get("name", "char"))
            count = used_slugs.get(base, 0)
            used_slugs[base] = count + 1
            char["id"] = f"char_{base}" if count == 0 else f"char_{base}_{count}"
    for i, evt in enumerate(data.get("key_events", []), 1):
        if not evt.get("id"):
            evt["id"] = f"evt_{i}"
    for i, rel in enumerate(data.get("relationships", []), 1):
        if not rel.get("id"):
            rel["id"] = f"rel_{i}"
    for i, sc in enumerate(data.get("scene_candidates", []), 1):
        if not sc.get("id"):
            sc["id"] = f"scn_c{i}"
    return data


async def run(task_id: str, project_id: str) -> None:
    """Full analysis pipeline, called by task runner."""
    async with AsyncSessionLocal() as db:
        chapters = await repo.list_chapters(db, project_id)
        project = await repo.get_project(db, project_id)

    if len(chapters) < 3:
        raise ValueError(f"Need at least 3 chapters, got {len(chapters)}")

    await task_mgr.update_progress(task_id, 5, "reading_chapters", "analysis")

    chapters_text = "\n\n".join(
        f"=== 第{ch.order}章：{ch.title} ===\n{ch.content[:3000]}"
        for ch in chapters
    )

    await task_mgr.update_progress(task_id, 20, "extracting_characters", "analysis")

    result = await llm_client.complete_json(
        system_prompt=prompts.SYSTEM_PROMPT,
        user_prompt=prompts.ANALYSIS_USER_PROMPT.format(
            chapters_text=chapters_text,
            adaptation_type=project.adaptation_type if project else "series",
            tone=project.tone if project else "",
            language=(project.settings_json or {}).get("default_language", "zh"),
        ),
        purpose="analysis",
    )

    await task_mgr.update_progress(task_id, 60, "building_relationships", "analysis")
    result = _ensure_ids(result)

    await task_mgr.update_progress(task_id, 80, "detecting_events", "analysis")

    async with AsyncSessionLocal() as db:
        await repo.upsert_analysis(db, project_id, {
            "status": "generated",
            "summary": result.get("summary", ""),
            "data_json": {
                "characters": result.get("characters", []),
                "relationships": result.get("relationships", []),
                "key_events": result.get("key_events", []),
                "scene_candidates": result.get("scene_candidates", []),
            },
        })
        await repo.update_project(db, project_id, {"stage": "analyzed"})

    await task_mgr.update_progress(task_id, 95, "summarizing", "analysis")
    async with AsyncSessionLocal() as db:
        await repo.update_task(db, task_id, {
            "result_json": {
                "resource_url": f"/api/projects/{project_id}/analysis",
                "summary": f"已识别 {len(result.get('characters', []))} 个角色",
            }
        })

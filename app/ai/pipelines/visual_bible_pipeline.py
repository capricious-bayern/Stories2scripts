"""Visual Bible generation pipeline."""
import json
from app.ai import llm_client
from app.ai.prompts import visual as prompts
from app.tasks import manager as task_mgr
from app.db.base import AsyncSessionLocal
from app.db import repositories as repo


async def run(task_id: str, project_id: str, options: dict | None = None) -> None:
    opts = options or {}
    preserve_locked = opts.get("preserve_locked", True)

    async with AsyncSessionLocal() as db:
        project = await repo.get_project(db, project_id)
        script = await repo.get_script(db, project_id)
        existing_vb = await repo.get_visual_bible(db, project_id)

    doc = script.document_json if script else {}
    characters = doc.get("characters", [])

    # Collect unique locations from scenes
    locations: dict[str, str] = {}
    for act in doc.get("acts", []):
        for scene in act.get("scenes", []):
            loc = scene.get("location_name") or scene.get("location_id", "")
            if loc:
                locations[loc] = loc

    await task_mgr.update_progress(task_id, 15, "global_style", "visual_bible_generate")

    result = await llm_client.complete_json(
        system_prompt=prompts.VISUAL_BIBLE_SYSTEM,
        user_prompt=prompts.VISUAL_BIBLE_PROMPT.format(
            title=(project.name if project else ""),
            adaptation_type=(project.adaptation_type if project else "series"),
            tone=(project.tone if project else ""),
            characters_json=json.dumps(characters, ensure_ascii=False),
            locations_json=json.dumps(list(locations.keys()), ensure_ascii=False),
        ),
        purpose="visual_bible",
    )

    await task_mgr.update_progress(task_id, 70, "character_designs", "visual_bible_generate")

    # Preserve locked characters if requested
    if preserve_locked and existing_vb:
        existing_chars = {
            c["character_id"]: c
            for c in existing_vb.data_json.get("characters", [])
            if c.get("locked")
        }
        for char in result.get("characters", []):
            cid = char.get("character_id", "")
            if cid in existing_chars:
                locked = existing_chars[cid]
                char.update({k: v for k, v in locked.items()
                              if k in locked.get("locked_fields", [
                                  "appearance", "visual_anchor",
                                  "consistency_prompt", "negative_prompt"
                              ])})
                char["locked"] = True

    await task_mgr.update_progress(task_id, 90, "consistency_prompts", "visual_bible_generate")

    async with AsyncSessionLocal() as db:
        await repo.upsert_visual_bible(db, project_id, {
            "status": "generated",
            "data_json": result,
        })
        await repo.update_project(db, project_id, {
            "stage": "visual_bible_ready",
            "flags_json": {
                **(project.flags_json if project else {}),
                "visual_bible_generated": True,
            }
        })
        await repo.update_task(db, task_id, {
            "result_json": {
                "resource_url": f"/api/projects/{project_id}/visual-bible",
                "summary": f"已生成 {len(result.get('characters', []))} 个角色视觉设定",
            }
        })

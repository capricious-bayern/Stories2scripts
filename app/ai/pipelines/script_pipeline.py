"""Script generation pipeline."""
import json
from app.ai import llm_client
from app.ai.prompts import script as prompts
from app.tasks import manager as task_mgr
from app.db.base import AsyncSessionLocal
from app.db import repositories as repo
from app.yaml_schema.serializer import serialize_script
from app.yaml_schema.validator import validate_yaml


async def run(task_id: str, project_id: str, options: dict | None = None) -> None:
    opts = options or {}
    language = opts.get("language", "zh")
    structure = opts.get("structure", "three_act")
    episode_count = opts.get("episode_count", 12)

    async with AsyncSessionLocal() as db:
        project = await repo.get_project(db, project_id)
        analysis = await repo.get_analysis(db, project_id)
        chapters = await repo.list_chapters(db, project_id)

    data = analysis.data_json if analysis else {}

    await task_mgr.update_progress(task_id, 10, "planning_structure", "script_generate")

    script_result = await llm_client.complete_json(
        system_prompt=prompts.SYSTEM_PROMPT,
        user_prompt=prompts.SCRIPT_USER_PROMPT.format(
            summary=analysis.summary if analysis else "",
            characters_json=json.dumps(data.get("characters", []), ensure_ascii=False),
            scenes_json=json.dumps(data.get("scene_candidates", []), ensure_ascii=False),
            events_json=json.dumps(data.get("key_events", []), ensure_ascii=False),
            language=language,
            source_title=project.source_title if project else "",
            chapter_count=len(chapters),
            adaptation_type=project.adaptation_type if project else "series",
            tone=project.tone if project else "",
            structure=structure,
            episode_count=episode_count,
        ),
        purpose="script",
    )

    await task_mgr.update_progress(task_id, 60, "quality_check", "script_generate")

    # Quality report
    try:
        acts = script_result.get("acts", [])
        scenes_summary = [
            {"scene_id": sc.get("id"), "title": sc.get("title")}
            for act in acts for sc in act.get("scenes", [])
        ]
        quality = await llm_client.complete_json(
            system_prompt="你是剧本质量评估专家。",
            user_prompt=prompts.QUALITY_CHECK_PROMPT.format(
                script_summary=script_result.get("metadata", {}).get("logline", ""),
                scenes_summary=json.dumps(scenes_summary[:10], ensure_ascii=False),
            ),
            purpose="script",
        )
    except Exception:
        quality = {"score": 0, "issues": [], "stats": {}, "scene_reports": []}

    await task_mgr.update_progress(task_id, 80, "serializing_yaml", "script_generate")

    # Add characters from analysis to script document
    script_result.setdefault("characters", data.get("characters", []))
    script_result.setdefault("relationships", data.get("relationships", []))

    yaml_text = serialize_script(script_result)
    validation = validate_yaml(yaml_text)

    async with AsyncSessionLocal() as db:
        await repo.upsert_script(db, project_id, {
            "yaml": yaml_text,
            "document_json": script_result,
            "quality_report_json": quality,
            "validation_json": {
                "valid": validation["valid"],
                "issues": validation["issues"],
                "summary": validation.get("summary", {}),
            },
            "yaml_dirty": False,
        })
        await repo.update_project(db, project_id, {
            "stage": "script_ready",
            "flags_json": {
                **(project.flags_json if project else {}),
                "script_generated": True,
            }
        })
        await repo.update_task(db, task_id, {
            "result_json": {
                "resource_url": f"/api/projects/{project_id}/script",
                "summary": f"已生成 {len(acts)} 幕剧本",
            }
        })

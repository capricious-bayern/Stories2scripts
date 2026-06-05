"""Visual Prompt generation pipeline — injects character consistency."""
import json
from datetime import datetime, timezone
from app.ai import llm_client
from app.ai.prompts import visual as prompts
from app.tasks import manager as task_mgr
from app.db.base import AsyncSessionLocal
from app.db import repositories as repo


async def run(task_id: str, project_id: str, options: dict | None = None) -> None:
    opts = options or {}
    language = opts.get("language", "both")
    keyframes_per_scene = opts.get("keyframes_per_scene", 3)
    scene_ids_filter = opts.get("scene_ids")

    async with AsyncSessionLocal() as db:
        script = await repo.get_script(db, project_id)
        vb = await repo.get_visual_bible(db, project_id)

    doc = script.document_json if script else {}
    vb_data = vb.data_json if vb else {}

    char_map = {
        c["character_id"]: c
        for c in vb_data.get("characters", [])
    }
    loc_map = {
        loc["id"]: loc
        for loc in vb_data.get("locations", [])
    }
    global_style = vb_data.get("global_style", {})

    all_scenes = [
        (act, scene)
        for act in doc.get("acts", [])
        for scene in act.get("scenes", [])
    ]
    if scene_ids_filter:
        all_scenes = [(a, s) for a, s in all_scenes if s.get("id") in scene_ids_filter]

    total = max(len(all_scenes), 1)
    await task_mgr.update_progress(task_id, 5, "scene_cover", "visual_prompts_generate")

    for idx, (act, scene) in enumerate(all_scenes):
        scene_id = scene.get("id", f"scn_{idx}")
        present_chars = scene.get("present_characters", [])

        # Build consistency context for this scene
        char_consistency = {
            cid: char_map[cid]["consistency_prompt"]
            for cid in present_chars
            if cid in char_map
        }
        location_id = scene.get("location_id", "")
        location_data = loc_map.get(location_id, {"name": scene.get("location_name", "")})

        try:
            result = await llm_client.complete_json(
                system_prompt=prompts.VISUAL_PROMPTS_SYSTEM,
                user_prompt=prompts.VISUAL_PROMPTS_USER.format(
                    scene_json=json.dumps(scene, ensure_ascii=False),
                    character_consistency_json=json.dumps(char_consistency, ensure_ascii=False),
                    location_json=json.dumps(location_data, ensure_ascii=False),
                    global_style_json=json.dumps(global_style, ensure_ascii=False),
                    language=language,
                    keyframes_per_scene=keyframes_per_scene,
                ),
                purpose="visual_prompt",
            )
        except Exception:
            result = {
                "scene_cover": {
                    "id": f"vp_cover_{scene_id}",
                    "type": "scene_cover",
                    "prompt_zh": f"场景：{scene.get('title', '')}",
                    "prompt_en": f"Scene: {scene.get('title', '')}",
                    "negative_prompt": global_style.get("negative_prompt", ""),
                    "consistency_prompt_refs": list(char_consistency.keys()),
                    "referenced_characters": present_chars,
                    "parameters": {"aspect_ratio": "16:9"},
                },
                "keyframes": [],
            }

        vp_data = {
            "scene_title": scene.get("title", ""),
            "referenced_characters": present_chars,
            "referenced_locations": [location_id] if location_id else [],
            "scene_cover": result.get("scene_cover", {}),
            "keyframes": result.get("keyframes", []),
            "stale": False,
        }

        async with AsyncSessionLocal() as db:
            await repo.upsert_visual_prompt(db, project_id, scene_id, {
                "data_json": vp_data,
                "stale": False,
                "generated_at": datetime.now(timezone.utc),
            })

        progress = 10 + int(80 * (idx + 1) / total)
        stage = "keyframes" if idx < total // 2 else "consistency_merge"
        await task_mgr.update_progress(task_id, progress, stage, "visual_prompts_generate")

    async with AsyncSessionLocal() as db:
        project = await repo.get_project(db, project_id)
        await repo.update_project(db, project_id, {
            "stage": "visual_prompts_ready",
            "flags_json": {
                **(project.flags_json if project else {}),
                "visual_prompts_generated": True,
                "visual_prompts_stale": False,
            }
        })
        await repo.update_task(db, task_id, {
            "result_json": {
                "resource_url": f"/api/projects/{project_id}/visual-prompts",
                "summary": f"已为 {len(all_scenes)} 个场景生成配图 Prompt",
            }
        })

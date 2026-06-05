from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.base import get_db
from app.db.models import ScriptDocument, VisualPrompt, Project
from app.schemas.common import ApiResponse
from app.errors import AppError
from app.yaml_schema.validator import validate_yaml
import json, re

router = APIRouter(prefix="/api/projects/{projectId}/export", tags=["export"])


def _slugify(name: str) -> str:
    return re.sub(r"[^\w\-]", "-", name)[:40].strip("-")


@router.get("/yaml")
async def export_yaml(projectId: str, validate: bool = True, db: AsyncSession = Depends(get_db)):
    proj = await db.get(Project, projectId)
    script = await db.get(ScriptDocument, projectId)
    if not script:
        raise AppError("EXPORT_FAILED", "剧本尚未生成")
    if validate:
        result = validate_yaml(script.yaml_text)
        if not result["valid"]:
            raise AppError("YAML_INVALID", "YAML 校验未通过，请修复后导出", details={"issues": result["issues"]})
    slug = _slugify(proj.name if proj else "script")
    headers = {"Content-Disposition": f'attachment; filename="{slug}-script.yaml"'}
    return Response(content=script.yaml_text, media_type="text/yaml", headers=headers)


@router.get("/markdown")
async def export_markdown(projectId: str, includePrompts: bool = False, db: AsyncSession = Depends(get_db)):
    proj = await db.get(Project, projectId)
    script = await db.get(ScriptDocument, projectId)
    if not script:
        raise AppError("EXPORT_FAILED", "剧本尚未生成")
    md = _to_markdown(script.document_json or {})
    if includePrompts:
        result = await db.execute(select(VisualPrompt).where(VisualPrompt.project_id == projectId))
        prompts = result.scalars().all()
        if prompts:
            md += "\n\n---\n\n## 配图 Prompt 附录\n\n"
            for vp in prompts:
                d = vp.data_json or {}
                md += f"### {d.get('sceneTitle', vp.scene_id)}\n\n"
                cover = d.get("sceneCover") or d.get("scene_cover", {})
                if cover.get("prompt_zh"):
                    md += f"**封面 Prompt（中）**: {cover.get('prompt_zh')}\n\n"
                for kf in d.get("keyframes", []):
                    md += f"**{kf.get('title', '镜头')}**: {kf.get('prompt_zh', '')}\n\n"
    slug = _slugify(proj.name if proj else "script")
    headers = {"Content-Disposition": f'attachment; filename="{slug}-script.md"'}
    return Response(content=md, media_type="text/markdown", headers=headers)


@router.get("/prompts")
async def export_prompts(projectId: str, format: str = "json", language: str = "both", db: AsyncSession = Depends(get_db)):
    proj = await db.get(Project, projectId)
    result = await db.execute(select(VisualPrompt).where(VisualPrompt.project_id == projectId))
    prompts = [vp.data_json for vp in result.scalars().all()]
    if not prompts:
        raise AppError("EXPORT_FAILED", "配图 Prompt 尚未生成")
    slug = _slugify(proj.name if proj else "script")
    content = json.dumps({"scenes": prompts}, ensure_ascii=False, indent=2)
    headers = {"Content-Disposition": f'attachment; filename="{slug}-prompts.json"'}
    return Response(content=content, media_type="application/json", headers=headers)


def _to_markdown(doc: dict) -> str:
    lines = []
    meta = doc.get("metadata", {})
    lines.append(f"# {meta.get('title', '剧本')}\n")
    if meta.get("logline"):
        lines.append(f"_{meta['logline']}_\n")
    for act in doc.get("acts", []):
        lines.append(f"\n## {act.get('title', '幕')}\n")
        if act.get("summary"):
            lines.append(f"> {act['summary']}\n")
        for scene in act.get("scenes", []):
            loc = scene.get("location_name", "")
            ie = scene.get("int_ext", "")
            tod = scene.get("time_of_day", "")
            lines.append(f"\n### {scene.get('index', '')}. {ie}. {loc} - {tod}\n")
            for action in scene.get("action", []):
                lines.append(f"\n{action.get('text', '')}\n")
            for dlg in scene.get("dialogue", []):
                lines.append(f"\n**{dlg.get('speaker_name', dlg.get('speaker_id', ''))}**\n")
                if dlg.get("parenthetical"):
                    lines.append(f"*({dlg['parenthetical']})*\n")
                lines.append(f"\n> {dlg.get('text', '')}\n")
    return "\n".join(lines)

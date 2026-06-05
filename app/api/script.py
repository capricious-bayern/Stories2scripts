"""Script generation, YAML edit, validate, repair, export endpoints."""
import json
from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.db import repositories as repo
from app.schemas.common import ApiResponse
from app.schemas.script import (
    ScriptGenerateRequest, ScriptOut, YamlSaveRequest,
    YamlValidateRequest, RepairRequest, YamlValidationOut
)
from app.schemas.task import TaskCreateResponse
from app.errors import ProjectNotFound, PreconditionFailed, ConflictError, ExportFailed
from app.tasks import manager as task_mgr
from app.ai.pipelines import script_pipeline
from app.yaml_schema.validator import validate_yaml
from app.yaml_schema.repair import repair_yaml
from urllib.parse import quote
from app.services.export_service import export_yaml, script_to_markdown


def _content_disposition(filename: str) -> str:
    """Return Content-Disposition header value safe for unicode filenames."""
    ascii_name = filename.encode("ascii", "ignore").decode("ascii") or "script"
    utf8_name = quote(filename, safe="")
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{utf8_name}'

router = APIRouter(prefix="/api/projects/{project_id}", tags=["script"])


def _to_script_out(script) -> ScriptOut:
    val = script.validation_json or {}
    validation = YamlValidationOut(
        valid=val.get("valid", True),
        issues=val.get("issues", []),
        summary=val.get("summary", {}),
    ) if val else None
    return ScriptOut(
        id=script.id,
        project_id=script.project_id,
        version=script.version,
        yaml=script.yaml,
        document=script.document_json or {},
        quality_report=script.quality_report_json,
        validation=validation,
        yaml_dirty=script.yaml_dirty,
        created_at=script.created_at,
        updated_at=script.updated_at,
    )


@router.post("/script/generate")
async def generate_script(project_id: str, body: ScriptGenerateRequest,
                          db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    flags = proj.flags_json or {}
    if not flags.get("analysis_confirmed"):
        raise PreconditionFailed("Please confirm analysis before generating script")

    existing = await repo.find_running_task(db, project_id, "script_generate")
    if existing:
        return ApiResponse.ok(TaskCreateResponse(
            task_id=existing.id, type="script_generate", status=existing.status
        ))

    task_id = await task_mgr.create_task(project_id, "script_generate")
    opts = body.model_dump()

    async def _run(tid: str):
        await script_pipeline.run(tid, project_id, opts)

    await task_mgr.submit(task_id, _run)
    return ApiResponse.ok(TaskCreateResponse(task_id=task_id, type="script_generate"))


@router.get("/script")
async def get_script(project_id: str,
                     format: str = Query("both"),
                     db: AsyncSession = Depends(get_db)):
    proj = await repo.get_project(db, project_id)
    if not proj:
        raise ProjectNotFound(project_id)
    script = await repo.get_script(db, project_id)
    if not script:
        return ApiResponse.fail("NOT_FOUND", "Script not yet generated")
    out = _to_script_out(script)
    if format == "yaml":
        out.document = {}
    elif format == "object":
        out.yaml = ""
    return ApiResponse.ok(out)


@router.put("/script/yaml")
async def save_yaml(project_id: str, body: YamlSaveRequest,
                    db: AsyncSession = Depends(get_db)):
    script = await repo.get_script(db, project_id)
    if not script:
        raise PreconditionFailed("Script not yet generated")
    if body.version != script.version:
        raise ConflictError("Version mismatch — please refresh")

    update_data: dict = {
        "yaml": body.yaml,
        "version": script.version + 1,
        "yaml_dirty": False,
    }
    if body.do_validate:
        val = validate_yaml(body.yaml)
        update_data["validation_json"] = val
    updated = await repo.upsert_script(db, project_id, update_data)
    val_json = updated.validation_json or {}
    return ApiResponse.ok({
        "version": updated.version,
        "yaml_dirty": False,
        "validation": val_json,
    })


@router.post("/script/validate")
async def validate_script(project_id: str, body: YamlValidateRequest,
                          db: AsyncSession = Depends(get_db)):
    if body.use_stored:
        script = await repo.get_script(db, project_id)
        if not script:
            raise PreconditionFailed("Script not yet generated")
        yaml_text = script.yaml
    else:
        yaml_text = body.yaml or ""
    result = validate_yaml(yaml_text)
    return ApiResponse.ok(result)


@router.post("/script/repair-yaml")
async def repair_script_yaml(project_id: str, body: RepairRequest,
                              db: AsyncSession = Depends(get_db)):
    if body.use_stored:
        script = await repo.get_script(db, project_id)
        if not script:
            raise PreconditionFailed("Script not yet generated")
        yaml_text = script.yaml
    else:
        raise PreconditionFailed("Must use stored YAML for repair")

    result = repair_yaml(yaml_text, body.scope)

    if result["applied"]:
        await repo.upsert_script(db, project_id, {
            "yaml": result["repaired_yaml"],
            "validation_json": {"valid": result["fully_resolved"],
                                "issues": result["remaining_issues"]},
        })
    return ApiResponse.ok(result)


@router.get("/export/yaml")
async def export_yaml_file(project_id: str,
                           validate: bool = Query(False),
                           db: AsyncSession = Depends(get_db)):
    script = await repo.get_script(db, project_id)
    if not script:
        raise PreconditionFailed("剧本尚未生成，请先生成剧本")
    proj = await repo.get_project(db, project_id)
    # Skip forced validation by default — let user export and fix later
    yaml_text = script.yaml if not validate else export_yaml(script.yaml, force_validate=True)
    slug = (proj.name if proj else project_id)[:30]
    filename = f"{slug}-script.yaml"
    return Response(
        content=yaml_text,
        media_type="text/yaml",
        headers={"Content-Disposition": _content_disposition(filename)},
    )


@router.get("/export/markdown")
async def export_markdown_file(project_id: str,
                               include_prompts: bool = Query(False),
                               db: AsyncSession = Depends(get_db)):
    script = await repo.get_script(db, project_id)
    if not script:
        raise PreconditionFailed("剧本尚未生成，请先生成剧本")
    proj = await repo.get_project(db, project_id)
    md = script_to_markdown(script.document_json or {}, include_prompts)
    slug = (proj.name if proj else project_id)[:30]
    return Response(
        content=md,
        media_type="text/markdown",
        headers={"Content-Disposition": _content_disposition(f"{slug}-script.md")},
    )

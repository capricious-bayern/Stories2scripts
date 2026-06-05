"""Schema doc and example endpoints."""
from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse
from app.schemas.common import ApiResponse
from app.yaml_schema.schema_doc import SCHEMA_DOC
from app.examples.sample import EXAMPLE_YAML, EXAMPLE_PROJECT

router = APIRouter(prefix="/api/schema", tags=["schema"])


@router.get("/yaml")
async def get_schema(format: str = Query("json")):
    if format == "markdown":
        md_lines = [f"# {SCHEMA_DOC['title']}\n\n版本: {SCHEMA_DOC['version']}\n"]
        for section in SCHEMA_DOC["sections"]:
            md_lines.append(f"\n## {section['title']}\n\n**设计原因**: {section['rationale']}\n")
            md_lines.append("| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 |")
            md_lines.append("|---|---|---|---|---|---|")
            for f in section["fields"]:
                md_lines.append(
                    f"| {f['name']} | {f['type']} | {'是' if f['required'] else '否'} "
                    f"| {f['default']} | {f['description']} | {', '.join(f['rules']) if f['rules'] else '-'} |"
                )
        return PlainTextResponse("\n".join(md_lines), media_type="text/markdown")
    return ApiResponse.ok(SCHEMA_DOC)


@router.get("/example")
async def get_example(type: str = Query("yaml")):
    if type == "project":
        return ApiResponse.ok(EXAMPLE_PROJECT)
    return ApiResponse.ok({"yaml": EXAMPLE_YAML})

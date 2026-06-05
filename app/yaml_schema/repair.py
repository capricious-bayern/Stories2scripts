"""Simple YAML auto-repair (syntax + missing required fields)."""
from app.yaml_schema.serializer import parse_yaml, serialize_script
from app.yaml_schema.validator import validate_yaml


def repair_yaml(yaml_text: str, scope: list[str] | None = None) -> dict:
    """Attempt to auto-repair YAML issues. Returns {repaired_yaml, applied, remaining_issues, fully_resolved}."""
    scope = scope or ["syntax", "schema", "refs"]
    applied: list[dict] = []
    remaining: list[dict] = []

    # Try parse
    data, parse_err = parse_yaml(yaml_text)
    if data is None:
        # Cannot auto-repair broken YAML structure
        remaining.append({"code": "YAML_SYNTAX", "severity": "error",
                           "path": None, "message": f"无法自动修复: {parse_err}"})
        return {
            "repaired_yaml": yaml_text,
            "applied": [],
            "remaining_issues": remaining,
            "fully_resolved": False,
        }

    if "schema" in scope:
        # Fill required metadata fields
        if not isinstance(data.get("metadata"), dict):
            data["metadata"] = {}
            applied.append({"code": "SCHEMA_REQUIRED_MISSING", "path": "metadata",
                             "action": "添加空 metadata 对象"})
        if not data["metadata"].get("title"):
            data["metadata"]["title"] = "（待填写）"
            applied.append({"code": "SCHEMA_REQUIRED_MISSING", "path": "metadata.title",
                             "action": "填充占位标题"})
        if not data["metadata"].get("language"):
            data["metadata"]["language"] = "zh"
            applied.append({"code": "SCHEMA_REQUIRED_MISSING", "path": "metadata.language",
                             "action": "填充默认语言 zh"})
        if not data["metadata"].get("schema_version"):
            data["metadata"]["schema_version"] = "1.0.0"
            applied.append({"code": "SCHEMA_REQUIRED_MISSING", "path": "metadata.schema_version",
                             "action": "填充默认 schema_version"})

    repaired_yaml = serialize_script(data)
    # Re-validate to find remaining issues
    result = validate_yaml(repaired_yaml)
    remaining = result["issues"]

    return {
        "repaired_yaml": repaired_yaml,
        "applied": applied,
        "remaining_issues": remaining,
        "fully_resolved": result["valid"],
    }

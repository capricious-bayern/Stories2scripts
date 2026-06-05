"""YAML Schema + reference validator (DESIGN.md §7)."""
from app.yaml_schema.serializer import parse_yaml


def validate_yaml(yaml_text: str) -> dict:
    """Run two-level validation: syntax + reference integrity.
    Returns {valid, issues, summary}."""
    issues: list[dict] = []

    # Level 1 — syntax
    data, parse_err = parse_yaml(yaml_text)
    if parse_err or data is None:
        issues.append({
            "code": "YAML_SYNTAX",
            "severity": "error",
            "path": None,
            "line": None,
            "column": None,
            "message": f"YAML 语法错误: {parse_err}",
            "suggestion": "检查缩进、冒号和引号",
        })
        return _result(issues)

    # Level 2 — required fields
    if not isinstance(data, dict):
        issues.append(_issue("YAML_SYNTAX", "error", None, "根节点必须是对象"))
        return _result(issues)

    meta = data.get("metadata") or {}
    if not meta.get("title"):
        issues.append(_issue("SCHEMA_REQUIRED_MISSING", "error",
                             "metadata.title", "缺少必填字段 metadata.title"))

    # Level 3 — reference integrity
    char_ids = {c["id"] for c in data.get("characters", []) if c.get("id")}
    vb_chars = {
        c.get("character_id")
        for c in (data.get("visual_bible") or {}).get("characters", [])
        if c.get("character_id")
    }
    loc_ids = {
        loc.get("id")
        for loc in (data.get("visual_bible") or {}).get("locations", [])
        if loc.get("id")
    }

    for act in data.get("acts", []):
        for scene in act.get("scenes", []):
            scene_id = scene.get("id", "?")
            path_prefix = f"acts[{act.get('id')}].scenes[{scene_id}]"

            # present_characters references
            for cid in scene.get("present_characters", []):
                if cid not in char_ids:
                    issues.append(_issue("REF_NOT_FOUND", "error",
                                         f"{path_prefix}.present_characters",
                                         f"角色 {cid} 不存在于 characters"))

            # dialogue speaker
            for dlg in scene.get("dialogue", []):
                spk = dlg.get("speaker_id", "")
                if spk and spk not in char_ids:
                    issues.append(_issue("SPEAKER_NOT_FOUND", "error",
                                         f"{path_prefix}.dialogue[{dlg.get('id')}].speaker_id",
                                         f"speaker {spk} 不存在于 characters",
                                         "将 speaker_id 改为已登记角色的 id"))
                # name mismatch (warning only, best-effort)
                name_in_chars = next(
                    (c.get("name") for c in data.get("characters", []) if c.get("id") == spk),
                    None,
                )
                if name_in_chars and dlg.get("speaker_name") and dlg["speaker_name"] != name_in_chars:
                    issues.append(_issue("CHARACTER_NAME_MISMATCH", "warning",
                                         f"{path_prefix}.dialogue[{dlg.get('id')}].speaker_name",
                                         f"speaker_name '{dlg['speaker_name']}' 与 characters 登记名 '{name_in_chars}' 不一致"))

            # visual_prompts references
            vp = scene.get("visual_prompts") or {}
            for cid in vp.get("referenced_characters", []):
                if vb_chars and cid not in vb_chars:
                    issues.append(_issue("REF_NOT_FOUND", "error",
                                         f"{path_prefix}.visual_prompts.referenced_characters",
                                         f"引用角色 {cid} 不存在于 visual_bible.characters"))
            for lid in vp.get("referenced_locations", []):
                if loc_ids and lid not in loc_ids:
                    issues.append(_issue("REF_NOT_FOUND", "warning",
                                         f"{path_prefix}.visual_prompts.referenced_locations",
                                         f"引用地点 {lid} 不存在于 visual_bible.locations"))

    errors = sum(1 for i in issues if i["severity"] == "error")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    return {
        "valid": errors == 0,
        "issues": issues,
        "summary": {"error_count": errors, "warning_count": warnings},
    }


def _issue(code: str, severity: str, path: str | None, message: str,
           suggestion: str | None = None) -> dict:
    return {
        "code": code, "severity": severity,
        "path": path, "line": None, "column": None,
        "message": message, "suggestion": suggestion,
    }


def _result(issues: list[dict]) -> dict:
    errors = sum(1 for i in issues if i["severity"] == "error")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    return {"valid": errors == 0, "issues": issues,
            "summary": {"error_count": errors, "warning_count": warnings}}

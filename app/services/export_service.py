"""Export service — YAML, Markdown, Prompts."""
from app.yaml_schema.validator import validate_yaml
from app.errors import YamlInvalid, ExportFailed


def export_yaml(yaml_text: str, force_validate: bool = True) -> str:
    """Return YAML string, optionally enforcing validation."""
    if force_validate:
        result = validate_yaml(yaml_text)
        if not result["valid"]:
            raise YamlInvalid(result["issues"])
    return yaml_text


def script_to_markdown(document: dict, include_prompts: bool = False) -> str:
    """Convert script document dict to Markdown."""
    lines: list[str] = []
    meta = document.get("metadata", {})
    lines.append(f"# {meta.get('title', '剧本')}\n")
    if meta.get("logline"):
        lines.append(f"> {meta['logline']}\n")

    for act in document.get("acts", []):
        lines.append(f"\n## {act.get('title', '幕')}\n")
        if act.get("summary"):
            lines.append(f"*{act['summary']}*\n")
        for scene in act.get("scenes", []):
            int_ext = scene.get("int_ext", "")
            loc = scene.get("location_name", "")
            tod = scene.get("time_of_day", "")
            heading = f"### {scene.get('index', '')}. {int_ext}. {loc} - {tod}".strip(" .")
            lines.append(f"\n{heading}\n")
            for action in scene.get("action", []):
                lines.append(f"\n{action.get('text', '')}\n")
            for dlg in scene.get("dialogue", []):
                speaker = dlg.get("speaker_name") or dlg.get("speaker_id", "")
                parenthetical = f" *({dlg['parenthetical']})*" if dlg.get("parenthetical") else ""
                lines.append(f"\n**{speaker.upper()}**{parenthetical}  \n{dlg.get('text', '')}\n")

    return "\n".join(lines)


def prompts_to_json(visual_prompts: list[dict], language: str = "both") -> list[dict]:
    """Filter and package prompts for export."""
    result = []
    for vp in visual_prompts:
        data = vp.get("data_json", vp)
        entry = {
            "scene_id": vp.get("scene_id", data.get("scene_id", "")),
            "scene_title": data.get("scene_title", ""),
            "scene_cover": _filter_prompt(data.get("scene_cover", {}), language),
            "keyframes": [_filter_prompt(kf, language) for kf in data.get("keyframes", [])],
        }
        result.append(entry)
    return result


def _filter_prompt(unit: dict, language: str) -> dict:
    if language == "zh":
        unit.pop("prompt_en", None)
    elif language == "en":
        unit.pop("prompt_zh", None)
    return unit

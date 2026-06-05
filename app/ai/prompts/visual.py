"""Prompt templates for visual bible and prompt generation."""

VISUAL_BIBLE_SYSTEM = """你是一位专业的影视视觉设定师。根据剧本信息为角色和场景生成详细的视觉设定，
用于 AI 生图工具的配图 Prompt。请确保角色描述具体、稳定，能在不同场景中保持一致性。
严格按照 JSON 格式输出，不要添加 markdown 或额外说明。"""

VISUAL_BIBLE_PROMPT = """请为以下剧本生成完整的视觉设定（Visual Bible）。

剧本标题：{title}
改编类型：{adaptation_type}
语气风格：{tone}

角色列表：
{characters_json}

地点列表：
{locations_json}

请生成以下 JSON 格式的视觉设定：
{{
  "global_style": {{
    "art_style": "写实/动画/水墨等",
    "era": "时代/世界观",
    "palette": "色彩倾向描述",
    "rendering": "质感/光影描述",
    "prompt_zh": "全局中文 Prompt",
    "prompt_en": "Global style English prompt",
    "negative_prompt": "反向提示词"
  }},
  "characters": [
    {{
      "id": "cd_{{slug}}",
      "character_id": "char_id",
      "name": "角色名",
      "locked": false,
      "locked_fields": [],
      "appearance": {{
        "age": "年龄",
        "gender": "性别",
        "hair": "发型发色",
        "eyes": "眼睛",
        "build": "体型",
        "outfit": "服饰",
        "distinctive_features": ["特征1"]
      }},
      "visual_anchor": ["稳定特征1", "稳定特征2"],
      "consistency_prompt": "char_id | 一致性描述串",
      "negative_prompt": "不希望出现的特征",
      "prompt_zh": "角色中文 Prompt",
      "prompt_en": "Character English prompt",
      "variants": []
    }}
  ],
  "locations": [
    {{
      "id": "loc_{{slug}}",
      "name": "地点名",
      "description": "地点描述",
      "prompt_zh": "地点中文 Prompt",
      "prompt_en": "Location English prompt",
      "negative_prompt": "反向提示词"
    }}
  ]
}}"""

VISUAL_PROMPTS_SYSTEM = """你是一位专业的 AI 生图 Prompt 工程师。
根据剧本场景和角色视觉设定生成高质量的配图 Prompt，确保角色一致性。
生成的 Prompt 应该详细、具体，适合通用 AI 生图工具使用。
严格按照 JSON 格式输出，不要添加 markdown 或额外说明。"""

VISUAL_PROMPTS_USER = """为以下场景生成配图 Prompt。

场景信息：
{scene_json}

出场角色的一致性 Prompt：
{character_consistency_json}

地点设定：
{location_json}

全局风格：
{global_style_json}

请生成以下 JSON 格式的配图 Prompt：
{{
  "scene_cover": {{
    "id": "vp_cover_{{scene_id}}",
    "type": "scene_cover",
    "prompt_zh": "场景中文 Prompt（含角色一致性描述）",
    "prompt_en": "Scene English prompt (with character consistency)",
    "negative_prompt": "反向提示词",
    "consistency_prompt_refs": ["char_id"],
    "referenced_characters": ["char_id"],
    "parameters": {{"aspect_ratio": "16:9"}}
  }},
  "keyframes": [
    {{
      "id": "kf_{{scene_id}}_1",
      "type": "keyframe",
      "order": 1,
      "title": "镜头标题",
      "prompt_zh": "镜头中文 Prompt",
      "prompt_en": "Keyframe English prompt",
      "negative_prompt": "反向提示词",
      "referenced_characters": ["char_id"],
      "applied_variants": [],
      "parameters": {{"aspect_ratio": "16:9"}}
    }}
  ]
}}

要求：
- 语言：{language}
- 每场生成 {keyframes_per_scene} 个关键镜头
- 必须将角色一致性描述融入每个 Prompt"""

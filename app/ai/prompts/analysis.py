"""Prompt templates for novel analysis pipeline."""

SYSTEM_PROMPT = """你是一位专业的剧本改编分析师。你的任务是对小说文本进行结构化分析，
提取角色、人物关系、关键事件和候选场景，以便后续剧本改编。
请严格按照指定的 JSON 格式输出，不要添加任何 markdown 标记或额外说明。"""

ANALYSIS_USER_PROMPT = """请分析以下小说章节，提取改编所需的结构化信息。

小说章节内容：
{chapters_text}

请输出以下 JSON 格式的分析结果：
{{
  "summary": "整体故事概述（200字以内）",
  "characters": [
    {{
      "id": "char_{{slug}}",
      "name": "角色名",
      "aliases": ["别名1"],
      "role": "protagonist|antagonist|supporting|minor",
      "description": "角色描述",
      "first_appear_chapter": 1
    }}
  ],
  "relationships": [
    {{
      "id": "rel_1",
      "from": "char_id",
      "to": "char_id",
      "type": "关系类型",
      "description": "关系描述",
      "bidirectional": true
    }}
  ],
  "key_events": [
    {{
      "id": "evt_1",
      "title": "事件标题",
      "chapter": 1,
      "order": 1,
      "summary": "事件描述",
      "involved_character_ids": ["char_id"]
    }}
  ],
  "scene_candidates": [
    {{
      "id": "scn_c1",
      "title": "场景标题",
      "source_chapter": 1,
      "summary": "场景描述",
      "character_ids": ["char_id"],
      "score": 0.9
    }}
  ]
}}

项目信息：
- 改编目标：{adaptation_type}
- 语气风格：{tone}
- 语言：{language}"""

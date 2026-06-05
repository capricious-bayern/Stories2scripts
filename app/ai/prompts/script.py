"""Prompt templates for script generation pipeline."""

SYSTEM_PROMPT = """你是一位专业的剧本作家，擅长将小说改编为结构化剧本。
你的任务是根据小说分析结果，生成符合标准剧本格式的结构化剧本。
请严格按照指定的 JSON 格式输出，使用正确的剧本元素（场景标题、动作描述、角色、对白）。
不要添加任何 markdown 标记或额外说明。"""

SCRIPT_USER_PROMPT = """根据以下小说分析结果，生成结构化剧本。

分析摘要：{summary}

角色表：
{characters_json}

候选场景：
{scenes_json}

关键事件：
{events_json}

请生成符合以下 JSON 格式的剧本：
{{
  "metadata": {{
    "title": "剧本标题",
    "language": "{language}",
    "genre": ["类型"],
    "logline": "一句话故事",
    "schema_version": "1.0.0"
  }},
  "source": {{
    "title": "{source_title}",
    "chapter_count": {chapter_count}
  }},
  "adaptation": {{
    "type": "{adaptation_type}",
    "tone": "{tone}",
    "structure": "{structure}"
  }},
  "acts": [
    {{
      "id": "act_1",
      "index": 1,
      "title": "幕标题",
      "summary": "幕概要",
      "scenes": [
        {{
          "id": "scn_1_1",
          "index": 1,
          "title": "场景标题",
          "location_name": "地点",
          "int_ext": "INT",
          "time_of_day": "日",
          "present_characters": ["char_id"],
          "action": [
            {{"id": "al_1", "order": 1, "text": "动作描述", "involved_characters": []}}
          ],
          "dialogue": [
            {{
              "id": "dlg_1",
              "order": 1,
              "speaker_id": "char_id",
              "speaker_name": "角色名",
              "text": "台词",
              "emotion": "情绪"
            }}
          ],
          "conflict": {{"summary": "冲突描述", "type": "interpersonal"}}
        }}
      ]
    }}
  ]
}}

改编设定：
- 改编目标：{adaptation_type}
- 集数：{episode_count}
- 结构：{structure}
- 语言：{language}

篇幅要求（重要）：
- 每幕至少包含 4~6 个场景
- 每个场景至少包含 3~5 行动作描写（action）和 6~12 条对白（dialogue）
- 对白要有层次：有开场交代、冲突升级、情感转折、留白结尾
- 动作行要描写具体细节：人物动作、环境氛围、镜头感
- 整部剧本总对白数不少于 80 条，总动作行不少于 40 行
- 每个主要角色在剧本中都应有充分的戏份和个性化台词"""


QUALITY_CHECK_PROMPT = """请对以下剧本进行质量评估，给出每个场景的维度分析。

剧本摘要：{script_summary}

场景列表：{scenes_summary}

请输出以下 JSON 格式：
{{
  "score": 85,
  "issues": [
    {{"type": "pacing", "severity": "warning", "message": "问题描述", "location": "act_1"}}
  ],
  "stats": {{
    "act_count": 3,
    "scene_count": 12,
    "dialogue_count": 80
  }},
  "scene_reports": [
    {{
      "scene_id": "scn_1_1",
      "metrics": [
        {{"key": "pacing", "label": "Pacing", "score": 8.5, "max": 10, "comment": "节奏点评"}},
        {{"key": "character_voice", "label": "Character Voice", "score": 7.0, "max": 10, "comment": "人物点评"}},
        {{"key": "visual_potential", "label": "Visual Potential", "score": 9.0, "max": 10, "comment": "视觉点评"}}
      ]
    }}
  ]
}}"""

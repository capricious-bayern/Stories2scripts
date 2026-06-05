"""Built-in example project data for GET /api/schema/example."""

EXAMPLE_YAML = """schema_version: "1.0.0"
metadata:
  title: "长安十二时辰（剧集版）示例"
  language: zh
  genre: [悬疑, 历史]
  logline: "十二时辰内拯救长安"
  schema_version: "1.0.0"
source:
  title: "长安十二时辰"
  author: "[author]"
  chapter_count: 8
adaptation:
  type: series
  target_episodes: 12
  tone: "悬疑/历史"
  structure: multi_episode
characters:
  - id: char_lyq
    name: 李必
    aliases: [少卿]
    role: protagonist
  - id: char_zx
    name: 张小敬
    role: protagonist
relationships:
  - id: rel_1
    from: char_lyq
    to: char_zx
    type: 盟友
    bidirectional: true
visual_bible:
  global_style:
    art_style: 写实
    era: 唐代长安
    palette: 暖金与青灰
    prompt_zh: 唐代写实风，电影级光影
    prompt_en: Realistic Tang dynasty, cinematic lighting
    negative_prompt: 现代元素, 文字水印
  characters:
    - id: cd_lyq
      character_id: char_lyq
      name: 李必
      locked: true
      locked_fields: [appearance, visual_anchor]
      appearance:
        age: 约25
        gender: 男
        hair: 玄色长发束冠
        outfit: 道袍玄衣
        distinctive_features: [道家发冠, 玉质簪]
      visual_anchor: [young Taoist official, black topknot with jade hairpin]
      consistency_prompt: "char_lyq | 25yo lean male Taoist official, black topknot, jade hairpin"
      negative_prompt: modern clothes, beard, blonde hair
      prompt_zh: 李必：约25岁清瘦男子，道家发冠
      prompt_en: Li Bi: lean man around 25, Taoist hair crown
      variants: []
  locations:
    - id: loc_jingansi
      name: 靖安司
      description: 唐代情报机构官署
      prompt_zh: 靖安司：唐代官署，木构建筑
      prompt_en: Jing'an Si Tang government office
      negative_prompt: 现代建筑
acts:
  - id: act_1
    index: 1
    title: 上元危机
    scenes:
      - id: scn_1_1
        index: 1
        title: 靖安司议事
        location_id: loc_jingansi
        location_name: 靖安司
        int_ext: INT
        time_of_day: 日
        present_characters: [char_lyq, char_zx]
        action:
          - id: al_1
            order: 1
            text: 李必步入大堂，神色凝重
            involved_characters: [char_lyq]
        dialogue:
          - id: dlg_1
            order: 1
            speaker_id: char_lyq
            speaker_name: 李必
            text: 传我命令，全城戒严。
            emotion: 冷静
        conflict:
          summary: 时间紧迫下的信任危机
          type: interpersonal
        visual_prompts:
          referenced_characters: [char_lyq, char_zx]
          referenced_locations: [loc_jingansi]
          stale: false
          scene_cover:
            id: vp_cover_scn_1_1
            type: scene_cover
            prompt_zh: 靖安司大堂内，李必与张小敬对峙
            prompt_en: Inside Jing'an Si hall, Li Bi confronts Zhang Xiaojing
            negative_prompt: modern items, text watermark
            consistency_prompt_refs: [char_lyq, char_zx]
            referenced_characters: [char_lyq, char_zx]
            parameters:
              aspect_ratio: "16:9"
          keyframes:
            - id: kf_scn_1_1_1
              type: keyframe
              order: 1
              title: 李必登场
              prompt_zh: 李必步入大堂，玄色束冠、玉簪、清瘦
              prompt_en: Li Bi enters the hall, topknot, jade hairpin, lean
              negative_prompt: modern clothes, blur
              referenced_characters: [char_lyq]
              applied_variants: []
              parameters:
                aspect_ratio: "16:9"
quality_report:
  score: 86
  issues:
    - type: pacing
      severity: warning
      message: 第一幕结尾节奏可加速
  stats:
    act_count: 1
    scene_count: 1
    dialogue_count: 1
  scene_reports:
    - scene_id: scn_1_1
      metrics:
        - key: pacing
          label: Pacing
          score: 8.5
          max: 10
          comment: Excellent tension building.
        - key: character_voice
          label: Character Voice
          score: 7.0
          max: 10
          comment: Could be more cynical.
        - key: visual_potential
          label: Visual Potential
          score: 9.0
          max: 10
          comment: Strong contrast described clearly.
validation:
  valid: true
  validated_at: "2026-06-05T08:30:00Z"
  issues: []
"""

EXAMPLE_PROJECT = {
    "id": "proj_example_001",
    "name": "长安十二时辰（示例）",
    "source_title": "长安十二时辰",
    "adaptation_type": "series",
    "stage": "visual_prompts_ready",
    "stage_progress": 100,
    "is_example": True,
    "cover_image": "https://lh3.googleusercontent.com/aida-public/AB6AXuCUrXBgDyXUtFDjFu6vBcOx9bugTG5o2MCO8IQwadS38epk9ZpTBwUUxMIeTQEvyQJMXBlG_WU4kfWRadfA0N61_8sjatShNVEhi9CGzhp9n_RNGIV_yGC2isrcfwAYVszBbSWngveBKULD1PXnUAE6NHlKWkc4sVGx5mMWexP54Q62vMTJ3WmsPv5fRj3PBco3A1l1PLsY0r6iAXSseHNn1EWREoVrcD8I1skHsPiFy_9Ci0LHJGZzwwLMcNVEql1nI-5MNPqWqati",
    "chapter_count": 8,
    "tone": "悬疑/历史",
}

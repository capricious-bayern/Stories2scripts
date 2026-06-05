# Novel2Script 剧本 YAML Schema 定义与设计说明

> 版本：1.0.0  
> 项目：Novel2Script AI 小说转剧本工具  
> 对应议题：题目三「AI 小说转剧本工具」

---

## 一、文档目标

本文档定义 Novel2Script 输出的剧本 YAML 结构，说明每个字段的含义与类型，并解释 Schema 的整体设计原因。目标读者包括：评审人员、后续开发者、以及希望二次处理剧本数据的创作者。

---

## 二、为什么选择 YAML 格式

### 2.1 人类可读性
YAML 是一种以缩进表示层级的纯文本格式，无需特殊工具即可直接阅读和手工编辑。对于创作者而言，拿到一份剧本初稿后，可以直接用任何文本编辑器修改台词、调整场景顺序，而不必依赖专用软件。

### 2.2 结构化与可编程性
相比纯文本剧本，YAML 将叙事要素（幕、场景、对白、动作）明确分层，每个元素都有唯一 ID 和语义字段。这使得二次处理变得简单——例如：自动提取所有某角色的台词、统计各幕的场景数量、将剧本导入其他生产工具。

### 2.3 与 JSON 的对比
YAML 是 JSON 的超集，可与 JSON 互转。但 YAML 支持多行字符串、注释，在表示长对白和动作描写时可读性远优于 JSON，更贴合剧本的书写习惯。

---

## 三、Schema 总体设计原则

### 3.1 单一事实来源（Single Source of Truth）
所有角色的定义集中在顶层 `characters[]` 数组中，其他所有引用（对白 speaker、场景出场、关系图、配图 Prompt）均通过 `character_id` 指向这里。这样一来，修改角色名字时只需改一处，不会出现「王生」「书生」「王子敬」混用的不一致问题。

### 3.2 ID 绑定而非名字绑定
所有跨节点引用均使用稳定的字符串 ID（如 `char_wangsheng`），而非直接嵌入人名。ID 一旦生成便不再变动，修改显示名不会破坏引用链，便于脚本校验和自动化处理。

### 3.3 内容与设定分离
`visual_bible`（视觉设定）与剧本正文（`acts`）分离存放。这样剧本本身保持干净，视觉附加信息不污染叙事结构；同时视觉设定可以独立更新（例如修改角色服装描述），不影响对白和动作内容。

### 3.4 可扩展的层级
`acts → scenes → action / dialogue / conflict / visual_prompts` 的层级结构与标准剧本格式对应，同时预留了 `parameters`（扩展参数）等字段，支持在不破坏现有结构的情况下添加新能力（如分镜参数、音效提示）。

### 3.5 可机器校验
Schema 中所有引用型字段均有明确的校验规则（例如 `dialogue.speaker_id` 必须存在于 `characters[].id`），配合内置校验器可自动检测不一致，保证输出的剧本在结构层面是自洽的。

---

## 四、顶层结构总览

```yaml
schema_version: "1.0.0"    # Schema 版本，用于向后兼容
metadata: { }               # 剧本身份信息
source: { }                 # 原作信息
adaptation: { }             # 改编设定
characters: [ ]             # 角色登记表（单一事实来源）
relationships: [ ]          # 人物关系
visual_bible: { }           # 视觉设定（扩展）
acts: [ ]                   # 剧本主体：幕 → 场景 → 内容
quality_report: { }         # AI 质量评估报告
validation: { }             # 校验快照
```

---

## 五、各节详细说明

### 5.1 `metadata` — 元数据

| 字段 | 类型 | 必填 | 说明 | 设计原因 |
|---|---|---|---|---|
| `title` | string | 是 | 剧本标题 | 导出文件命名、检索 |
| `language` | zh/en/both | 是 | 主语言 | 决定 Prompt 和导出的语言策略 |
| `genre` | string[] | 否 | 题材标签 | 便于分类管理 |
| `logline` | string | 否 | 一句话故事 | 快速传达核心冲突，用于导出封面 |
| `schema_version` | string | 是 | Schema 版本号 | 向后兼容，工具升级时识别旧格式 |

**设计原因**：元数据是剧本的「身份证」，与正文内容分开存放，使导出、检索、版本管理不依赖正文解析。

---

### 5.2 `source` — 原作信息

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `title` | string | 是 | 原作名 |
| `author` | string | 否 | 作者（可脱敏） |
| `chapter_count` | integer | 是 | 纳入改编的章节数（≥3） |
| `total_word_count` | integer | 否 | 原文总字数 |

**设计原因**：留存改编溯源，满足「至少 3 章」的硬性要求并在 Schema 层面可被机器验证（`chapter_count ≥ 3`）。

---

### 5.3 `adaptation` — 改编设定

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `type` | movie/series/short_drama/stage | 是 | 改编目标类型 |
| `target_episodes` | integer | 否 | 目标集数（剧集类必填） |
| `target_duration_min` | integer | 否 | 单集/全片时长（分钟） |
| `tone` | string | 否 | 语气风格（如「悬疑/古装」） |
| `structure` | three_act/multi_episode/custom | 否 | 叙事结构 |

**设计原因**：`adaptation` 与 `source` 分离，清晰区分「原作是什么」和「我要改成什么」。改编类型直接影响 AI 生成剧本的结构策略（电影用三幕，剧集用多集段）。

---

### 5.4 `characters` — 角色登记表（核心）

```yaml
characters:
  - id: char_wangsheng        # 唯一 ID，格式 char_{slug}
    name: 王生                 # 显示名
    aliases: [子敬, 书生]      # 别名（用于分析时的名字归一化）
    role: protagonist          # protagonist / antagonist / supporting / minor
    description: 太原书生，好色轻信
    first_appear_chapter: 1
```

**设计原因**：
- `id` 与 `name` 分离：修改显示名不破坏引用链。
- `aliases`：小说中同一人物往往有多个称谓，归一化后才能在分析阶段正确识别出场次数和关系。
- `role`：结构化的角色定位，便于 AI 生成时赋予主角更多对白权重。

---

### 5.5 `relationships` — 人物关系

```yaml
relationships:
  - id: rel_1
    from: char_wangsheng
    to: char_suxin
    type: 迷恋
    description: 书生被画皮鬼诱惑，陷入迷恋
    bidirectional: false
```

**设计原因**：以 ID 引用而非名字，避免同名异人或同人异名导致的关系歧义。`bidirectional` 字段减少冗余条目（双向关系只需一条记录）。

---

### 5.6 `visual_bible` — 视觉设定（扩展亮点）

Visual Bible 是本项目「AI 生图 Prompt 生成」扩展功能的核心数据源。

#### 5.6.1 `global_style` — 全局视觉风格

```yaml
global_style:
  art_style: 写实
  era: 唐代
  palette: 暖金与青灰
  prompt_zh: 唐代写实风，电影级光影，暖金色调
  prompt_en: Realistic Tang dynasty, cinematic lighting, warm golden tones
  negative_prompt: 现代元素, 文字水印, 低分辨率
```

#### 5.6.2 `characters[]` — 角色视觉设定

```yaml
characters:
  - id: cd_suxin
    character_id: char_suxin      # 绑定 characters[].id
    name: 素心（画皮鬼）
    locked: true                  # 锁定：防止重新生成时覆盖
    locked_fields: [appearance, visual_anchor]
    appearance:
      age: 看似十七八岁
      hair: 乌黑长发，松散垂肩
      outfit: 素白衣裙
      distinctive_features: [眼神冰冷而饥渴, 肤色异常白皙]
    visual_anchor:                 # 视觉锚点：跨场景不变的核心特征
      - young woman in white dress
      - unnaturally pale skin
      - cold hungry eyes
    consistency_prompt: >          # 一致性 Prompt：可直接附加到任何场景描述前
      char_suxin | young woman seemingly 17-18, white dress, unnaturally pale skin,
      black loose hair, cold hungry eyes
    negative_prompt: modern clothes, warm smile, healthy complexion
    prompt_zh: 素心：看似十七八岁的女子，素白衣裙，肤色异常白皙，眼神冰冷
    prompt_en: Suxin: seemingly 17-18 woman, white dress, unnaturally pale skin, cold eyes
```

**设计原因（visual_bible）**：
- `character_id` 绑定：视觉设定与角色登记表强关联，修改角色名不影响视觉描述，校验器可自动检测孤立引用。
- `visual_anchor`（视觉锚点）：提炼角色最稳定、最具辨识度的特征短语，作为跨场景复用的「不变量」，是实现 AI 生图人物一致性的核心机制。
- `consistency_prompt`：将所有固定特征组合成一条可直接粘贴到生图工具的描述串，降低使用门槛。
- `locked` + `preserve_locked`：锁定后重新生成不覆盖已确认的设定，防止漂移。
- `negative_prompt`（角色级反向提示）：精确排除与该角色不符的外貌特征，提升生图准确性。

---

### 5.7 `acts` — 幕

```yaml
acts:
  - id: act_1
    index: 1
    title: 邂逅与迷惑
    summary: 王生在晨路遇见素白女子，将其藏入书斋，日渐沉溺。
    scenes: [ ... ]
```

**设计原因**：`acts` 提供顶层叙事骨架。电影对应三幕，剧集对应多集，舞台剧对应多幕，结构一致但内容可变。

---

### 5.8 `scenes` — 场景（叙事最小单元）

```yaml
scenes:
  - id: scn_1_1                    # scn_{actIndex}_{sceneIndex}
    index: 1
    title: 晨路邂逅
    location_id: loc_chengdong_road  # 引用 visual_bible.locations[].id
    location_name: 城东青石板路
    int_ext: EXT
    time_of_day: 日出前
    present_characters: [char_wangsheng, char_suxin]  # 引用 characters[].id
    source_chapter: 1
    action: [ ... ]
    dialogue: [ ... ]
    conflict:
      summary: 王生的好奇心与女子的戒备形成张力
      type: interpersonal
    visual_prompts: { ... }         # 配图 Prompt（见 5.10）
```

**设计原因**：
- `int_ext`（内/外景）、`time_of_day` 是标准剧本标头要素，保留便于导出标准格式。
- `present_characters` 引用 ID：是生成配图 Prompt 时自动注入角色一致性描述的数据来源——系统根据此字段知道该场景需要哪些角色的 `consistency_prompt`。
- `source_chapter`：保留原文溯源，便于创作者对照修改。

---

### 5.9 `action` 与 `dialogue` — 动作行与对白

```yaml
action:
  - id: al_1
    order: 1
    text: 晨雾中，王生快步走过青石板路，远远看到一个白衣身影。
    involved_characters: [char_wangsheng]

dialogue:
  - id: dlg_1
    order: 1
    speaker_id: char_wangsheng   # 必须存在于 characters[].id（校验点）
    speaker_name: 王生            # 冗余展示，须与 speaker_id 对应
    text: 姑娘，何故在此时独行？天尚未亮，路上不太平。
    emotion: 好奇
    parenthetical: 压低声音
```

**设计原因**：
- `speaker_id` 是最关键的一致性校验点：对白 speaker 必须存在于 `characters[]`，校验器自动捕获「幽灵发言人」问题。
- `speaker_name` 冗余保留：方便直接渲染，无需每次查表，但名称不一致时仅给出警告（不强制报错），兼容人工编辑场景。
- `action` 与 `dialogue` 分开数组：符合专业剧本格式习惯（动作行和台词视觉上有不同排版），同时便于独立统计和检索。

---

### 5.10 `visual_prompts` — 场景配图 Prompt

```yaml
visual_prompts:
  referenced_characters: [char_wangsheng, char_suxin]
  referenced_locations: [loc_chengdong_road]
  stale: false
  scene_cover:
    id: vp_cover_scn_1_1
    type: scene_cover
    prompt_zh: >
      城东青石板路，晨雾弥漫，日出前的冷蓝光线。王生（书生打扮，青衫）远远望见
      素心（素白衣裙，乌黑长发，肤色异常白皙，眼神冰冷）独行，画面构图充满悬念。
    prompt_en: >
      Eastern city cobblestone road, morning mist, cold blue pre-dawn light.
      Wang Sheng (scholar in blue robe) spots Su Xin in the distance
      (white dress, black loose hair, unnaturally pale skin, cold eyes), mysterious composition.
    negative_prompt: modern buildings, daylight, crowded street
    consistency_prompt_refs: [char_wangsheng, char_suxin]
    parameters:
      aspect_ratio: "16:9"
  keyframes:
    - id: kf_scn_1_1_1
      type: keyframe
      order: 1
      title: 王生发现素心
      prompt_zh: 王生停步，望向远处的白衣身影，表情从好奇转为怜悯…
      prompt_en: Wang Sheng stops, gazes at the distant white figure, expression shifting from curiosity to pity…
      negative_prompt: close-up, modern setting
      referenced_characters: [char_wangsheng, char_suxin]
      applied_variants: []
      parameters:
        aspect_ratio: "16:9"
```

**设计原因**：
- 配图 Prompt **内联在 scene 下**：使剧本与配图产物一体化，一份 YAML 包含全部创作物料，无需维护额外映射表。
- `referenced_characters` 引用校验：确保 Prompt 里提到的角色在 `visual_bible` 中有明确设定，不会出现「无设定的幽灵角色」。
- `consistency_prompt_refs`：记录该 Prompt 注入了哪些角色的一致性描述，便于追溯和过期重生成。
- `applied_variants`：支持换装、受伤、年龄变化等特殊情况，在不破坏 `visual_anchor` 的前提下叠加局部变化。
- `parameters`（工具中立扩展位）：预留 `aspect_ratio` 等参数，不绑定特定生图工具（Midjourney/SD 均可使用），保持格式通用性。

---

### 5.11 `quality_report` — 质量报告

```yaml
quality_report:
  score: 86          # 0~100，整体评分
  issues:
    - type: pacing
      severity: warning
      message: 第一幕结尾节奏可加速
  stats:
    act_count: 3
    scene_count: 12
    dialogue_count: 86
  scene_reports:
    - scene_id: scn_1_1
      metrics:
        - key: pacing
          label: Pacing
          score: 8.5
          max: 10
          comment: 晨路邂逅节奏自然，悬念建立有效。
        - key: character_voice
          label: Character Voice
          score: 7.0
          max: 10
          comment: 王生的台词略显文绉绉，可更口语化。
        - key: visual_potential
          label: Visual Potential
          score: 9.0
          max: 10
          comment: 晨雾、白衣身影的视觉对比强烈，适合作为开场画面。
```

**设计原因**：质量报告与剧本正文分离，作为辅助信息内嵌在同一文件中。创作者可据此快速定位问题场景，而不影响正文内容的干净性。场景级维度评分（节奏/人物声音/视觉潜力）对应专业剧本评估的三个核心维度。

---

### 5.12 `validation` — 校验快照

```yaml
validation:
  valid: true
  validated_at: "2026-06-05T08:30:00Z"
  issues: []
```

**设计原因**：将校验结果序列化为 YAML 快照，使任何工具在读取文件时都能立即知道该文件是否经过校验、是否合格，而无需重新运行校验逻辑。`validated_at` 时间戳可判断校验结果是否过期。

---

## 六、ID 命名规范

一致的 ID 格式是 Schema 可机器校验的前提。

| 实体 | 规则 | 示例 |
|---|---|---|
| 角色 | `char_{slug}` | `char_wangsheng`、`char_suxin` |
| 角色视觉设定 | `cd_{slug}` | `cd_suxin` |
| 角色变体 | `var_{slug}` | `var_injured` |
| 地点 | `loc_{slug}` | `loc_jingansi` |
| 幕 | `act_{n}` | `act_1`、`act_2` |
| 场景 | `scn_{actIndex}_{sceneIndex}` | `scn_1_1`、`scn_2_3` |
| 动作行 | `al_{n}`（场景内唯一） | `al_1` |
| 对白 | `dlg_{n}`（场景内唯一） | `dlg_1` |
| 场景封面 Prompt | `vp_cover_{sceneId}` | `vp_cover_scn_1_1` |
| 关键镜头 Prompt | `kf_{sceneId}_{order}` | `kf_scn_1_1_1` |

**设计原因**：人类可读（slug 源自角色名拼音/英文）且机器可验证（正则匹配）；ID 中包含结构信息（`scn_1_1` 明确告知是第1幕第1场），便于调试和手工编辑。

---

## 七、引用完整性校验规则

Schema 定义了以下跨节点引用，系统的校验器会自动检测所有违反项：

1. `dialogue[].speaker_id` → 必须存在于 `characters[].id`（错误级）
2. `scene.present_characters[]` → 必须存在于 `characters[].id`（错误级）
3. `relationships[].from` / `.to` → 必须存在于 `characters[].id`（错误级）
4. `visual_bible.characters[].character_id` → 必须存在于 `characters[].id`（错误级）
5. `visual_prompts.referenced_characters[]` → 必须存在于 `visual_bible.characters[].character_id`（错误级）
6. `scene.location_id` → 若使用，必须存在于 `visual_bible.locations[].id`（警告级）
7. `dialogue[].speaker_name` → 若填写，须与 `speaker_id` 对应的 `name` 一致（警告级）

---

## 八、人物一致性保障机制总结

本 Schema 从结构层面解决 AI 生图中最常见的「人物漂移」问题，主要通过以下机制：

1. **ID 绑定**：视觉设定通过 `character_id` 与角色登记表唯一绑定，不依赖名字匹配。
2. **视觉锚点（visual_anchor）**：每个角色必须定义至少一组稳定特征短语，作为跨场景的不变量。
3. **一致性 Prompt（consistency_prompt）**：系统生成配图 Prompt 时自动将相关角色的 `consistency_prompt` 注入每个场景/镜头，保证每次生图都带有相同的角色约束。
4. **锁定机制（locked）**：确认角色视觉设定后可锁定，防止后续重新生成时覆盖已确认的外貌描述。
5. **Negative Prompt（negative_prompt）**：全局 + 角色级 + 场景级三层反向提示，精确排除不符合角色设定的特征。
6. **变体机制（variants）**：换装、受伤、年龄变化等合理变化通过 `variants` 字段叠加表达，不修改核心 `visual_anchor`，保证「变化不失根」。

---

## 九、完整示例

完整示例 YAML 见 API 接口 `GET /api/schema/example`，也可查看应用首页的「查看 YAML 模板」功能。

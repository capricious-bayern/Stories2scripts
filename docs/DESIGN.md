# Novel2Script AI 小说转剧本工具 — 系统 / 后端开发设计文档（DESIGN）

> 用途：**本项目的整体开发设计文档，供实现方（我/后端实现）使用**。
> 配套面向前端的三份文档：`FRD.md`（功能需求）、`FRONTEND_API.md`（前端 API 契约）、`FRONTEND_SPEC.md`（页面/组件/数据模型/Schema）。
> 本文负责回答「整个系统怎么搭、后端怎么实现」，与前端文档共同覆盖全栈。

---

## 0. 设计目标与范围

### 0.1 目标
- 将 ≥3 章小说文本，经 AI 流水线转换为结构化剧本并序列化为 **YAML**。
- 在剧本之外生成 **AI 生图 Prompt**（角色/场景/关键镜头），并通过视觉设定保证 **人物一致性**。
- 支持多项目持久化、长耗时 AI 任务的异步执行与恢复。
- 提供 `FRONTEND_API.md` 中定义的全部 REST 接口与异步任务协议。

### 0.2 范围
- **包含**：后端服务、AI 编排流水线、LLM 接入、异步任务系统、持久化、YAML 生成/校验/修复、人物一致性引擎、导出、配置与部署。
- **不包含**：前端实现与视觉风格（见前端三份文档）。

### 0.3 设计原则
- **契约优先**：后端实现严格对齐 `FRONTEND_API.md` 的请求/响应/错误码/状态码与 `FRONTEND_SPEC.md` 第十六章的 YAML Schema。
- **AI 产物可校验**：所有 LLM 产物落地前先结构化校验，失败可重解析/修复，不把脏数据写入。
- **一致性可机器验证**：人物一致性通过 id 引用 + Schema 引用规则强约束（见 §8）。
- **密钥不出后端**：LLM 网关与 Key 仅在后端 `.env`，前端永不接触（见 §9、§11）。

---

## 1. 技术栈选型

| 层 | 选型 | 理由 | 可替换性 |
|---|---|---|---|
| 语言/运行时 | Python 3.11+ | 与 LangChain 生态一致；async 友好 | 固定 |
| Web 框架 | FastAPI + Uvicorn | 原生 async、易做流式与后台任务、自动 OpenAPI | 可换 Starlette/Flask（不推荐） |
| LLM 编排 | LangChain `ChatOpenAI`（OpenAI 兼容）+ `.astream()` | 已确定的接入方式 | 客户端封装隔离，便于替换 |
| 数据校验 | Pydantic v2 | 请求/响应/AI 产物三处统一模型 | 固定 |
| YAML | `ruamel.yaml`（保序、带行号）/ `PyYAML` 兜底 | 校验需要行号定位，ruamel 保留位置信息 | 可调整 |
| Schema 校验 | JSON Schema（由 §15 Schema 生成）+ 自定义引用校验器 | 字段级 + 引用级双重校验 | 固定思路 |
| 持久化 | SQLAlchemy 2.x + SQLite（开发）/ PostgreSQL（生产） | ORM 抽象，平滑切换 | **可替换**（DB URL 配置化） |
| 任务系统 | 进程内 AsyncTaskManager + DB 持久化任务状态（默认）；可升级 Celery/RQ + Redis | 单机即可跑、状态可恢复；规模化再上队列 | **可替换** |
| 配置 | `pydantic-settings` 读 `.env` | 集中、类型安全 | 固定 |

> 说明：任务系统默认走「进程内异步 + DB 落状态」，满足「离开页面后恢复任务」（恢复依赖 DB 而非内存）。若并发量上来，替换为 Celery/RQ + Redis broker，对外协议（taskId 轮询）不变。

---

## 2. 系统架构

### 2.1 分层

```
┌─────────────────────────────────────────────┐
│  前端 SPA（另一个 AI 负责，本文不含）          │
└───────────────┬─────────────────────────────┘
                │ REST + 轮询 (FRONTEND_API.md)
┌───────────────▼─────────────────────────────┐
│  API 层 (FastAPI Routers)                     │
│   projects / chapters / analysis / script /   │
│   visual-bible / visual-prompts / export /    │
│   schema / settings / tasks                   │
├───────────────────────────────────────────────┤
│  Service 层（业务编排）                         │
│   ProjectService, ChapterService,             │
│   AnalysisService, ScriptService,             │
│   VisualBibleService, VisualPromptService,    │
│   YamlService(生成/校验/修复), ExportService   │
├───────────────────────────────────────────────┤
│  AI 编排层 (Pipelines + Prompt Templates)      │
│   AnalysisPipeline / ScriptPipeline /         │
│   VisualBiblePipeline / VisualPromptPipeline  │
│   + OutputParser/Repair（结构化解析与重试）     │
├───────────────────────────────────────────────┤
│  LLM 客户端封装 (llm_client)                   │
│   LangChain ChatOpenAI + astream 流式          │
├───────────────────────────────────────────────┤
│  任务系统 (AsyncTaskManager) + 持久化 (Repo)    │
│   tasks 状态机/进度  |  SQLAlchemy Models       │
└───────────────────────────────────────────────┘
                │
        ┌───────▼────────┐         ┌──────────────┐
        │  DB (SQLite/PG) │         │ 内网 LLM 网关 │
        └────────────────┘         └──────────────┘
```

### 2.2 关键数据流（端到端）

```
章节(≥3) ──► AnalysisPipeline ──► NovelAnalysis(校验落库)
                                      │ 用户确认
                                      ▼
                         ScriptPipeline ──► ScriptDocument(结构化)
                                      │ YamlService.serialize
                                      ▼
                                  剧本 YAML ──► validate(Schema+引用)
                                      ▼
                    VisualBiblePipeline ──► VisualBible(角色/地点/全局)
                                      │ (consistency_prompt / visual_anchor / locked)
                                      ▼
                 VisualPromptPipeline ──► scene_cover + keyframes
                    （注入角色 consistency_prompt，写 referenced_characters）
                                      ▼
                              Export(yaml/md/prompts)
```

---

## 3. 模块与目录结构（建议）

```
app/
  main.py                  # FastAPI 入口、路由挂载、异常处理器
  config.py                # pydantic-settings，读 .env
  db/
    base.py                # engine/session
    models.py              # SQLAlchemy ORM
    repositories.py        # 数据访问
  schemas/                 # Pydantic 模型（API 出入参 + AI 产物）
    project.py chapter.py analysis.py script.py visual.py task.py common.py
  api/                     # FastAPI routers（对齐 FRONTEND_API.md）
    projects.py chapters.py analysis.py script.py visual_bible.py
    visual_prompts.py export.py schema.py settings.py tasks.py
  services/                # 业务编排
    project_service.py chapter_service.py analysis_service.py
    script_service.py visual_bible_service.py visual_prompt_service.py
    yaml_service.py export_service.py
  ai/
    llm_client.py          # ChatOpenAI 封装 + astream
    pipelines/
      analysis_pipeline.py script_pipeline.py
      visual_bible_pipeline.py visual_prompt_pipeline.py
    prompts/               # prompt 模板（系统/用户）
    parsers.py             # 结构化解析 + 重试/修复
  tasks/
    manager.py             # AsyncTaskManager（状态机/进度/恢复/取消）
    runner.py              # 任务执行包装
  yaml_schema/
    schema.json            # §15 字段级 Schema（机器可读）
    validator.py           # JSON Schema + 引用校验器
    repair.py              # 一键修复
  examples/                # 示例项目/示例 YAML
  errors.py                # 统一错误码与异常
tests/
.env.example
```

---

## 4. LLM 接入设计（本项目专属，已修正）

> 本节只用**本项目有效**的连接配置；不包含任何其他项目的「主客队 / glm5·qwen 分工」内容。

### 4.1 连接配置（来自 `.env`）

| 配置项 | 值/来源 | 说明 |
|---|---|---|
| 接入方式 | LangChain `ChatOpenAI`（OpenAI 兼容） | 用 `.astream()` 流式 |
| `LLM_API_BASE` | `.env`（公司内网网关，例 `http://172.16.1.82:40002/v1`） | **内网地址，换环境必须改** |
| 模型名 | `deepseek/deepseek-v4-pro` | **当前在 `llm_client.py` 硬编码；换模型改代码不是改 .env** |
| API Key | `.env` 的 `GLM_API_KEY` / `TONGYI_API_KEY`（当前两值相同） | 仅后端持有 |
| temperature | `0` | 追求稳定可复现产物 |
| timeout | `600s` | 长文流式生成需要 |

> 注意事项（写给后续维护者）：
> - Base URL 是内网，仅公司内网可达；换部署环境必须改 `LLM_API_BASE`。
> - 模型名硬编码，换模型需改 `llm_client.py`。
> - 两个 Key 当前值相同，但保留两个变量名以便将来分离。

### 4.2 客户端封装（llm_client）

- 暴露统一异步接口：`stream_complete(messages, *, purpose) -> AsyncIterator[str]` 与 `complete(messages, *, purpose) -> str`。
- `purpose` 是**本项目自己的逻辑用途枚举**（用于日志/计费/超时微调），与流水线对应：
  `analysis | script | visual_bible | visual_prompt | yaml_repair`。
- 内部统一 `temperature=0`、`timeout=600`，从 `.env` 读 base/key/model。
- 流式：`.astream()` 逐 token 累积，同时驱动任务 progress/stage 更新（见 §6.4）。
- 失败分类：连接/超时/限流 → `LLM_SERVICE_UNAVAILABLE`（retryable）；返回内容无法解析 → `MODEL_UNPARSEABLE`（retryable，触发重解析，见 §5.3）。

### 4.3 为什么仍用「多用途」而非「多角色客户端」
本项目流水线是**串行多阶段**（分析→剧本→视觉→Prompt），各阶段用同一模型不同 prompt 模板即可，无需多模型分工。`purpose` 只做用途标记，不绑定不同模型/Key（当前都指向同一网关同一模型）。这样既符合实际配置，又便于将来按阶段切换模型。

---

## 5. AI 编排流水线

每条 pipeline 统一形态：`输入 → 组装 prompt（system+user，注入 Schema/约束）→ astream 生成 → 结构化解析 → Pydantic 校验 → (失败重解析/修复) → 落库`。

### 5.1 AnalysisPipeline（小说分析）
- **输入**：项目所有章节（≥3，超长按章分段/摘要后汇总）。
- **stage**：`reading_chapters → extracting_characters → building_relationships → detecting_events → selecting_scenes → summarizing`。
- **输出**：`NovelAnalysis`（summary/characters/relationships/keyEvents/sceneCandidates），角色生成稳定 `char_{slug}` id（见 §8 id 生成）。
- **约束**：角色 id 全局唯一；关系 from/to 必须指向已抽取角色。

### 5.2 ScriptPipeline（剧本生成）
- **前置**：`analysis.status=confirmed`。
- **stage**：`planning_structure → drafting_acts → drafting_scenes → writing_dialogue → quality_check → serializing_yaml`。
- **输出**：结构化 `ScriptDocument.document`（metadata/source/adaptation/characters/relationships/acts→scenes→action/dialogue/conflict），随后 `YamlService.serialize` 得 YAML。
- **约束**：`dialogue.speaker_id`、`scene.present_characters` 必须复用 analysis 的角色 id；生成后立即跑校验（§7），不通过则标 issues 但仍落库（允许用户编辑修复）。

### 5.3 结构化解析与重试（parsers）
- 要求 LLM 输出 JSON（或带分隔的结构化），用 Pydantic 解析。
- 解析失败：① 截取/清洗（去除 markdown 围栏等）重试解析；② 仍失败则发「修复 prompt」让模型仅修正格式重出；③ 超过重试上限 → `MODEL_UNPARSEABLE`，任务 failed，保留用户输入。
- 重试上限、退避在 config 配置。

### 5.4 VisualBiblePipeline（人物视觉设定）
- **前置**：剧本已生成（取角色表与场景地点）。
- **stage**：`global_style → character_designs → location_designs → consistency_prompts`。
- **输出**：`VisualBible`：
  - `global_style`（含 prompt_zh/en/negative）；
  - 每角色 `CharacterDesign`：appearance、`visual_anchor`（≥1）、`consistency_prompt`（含 character_id 前缀）、`negative_prompt`、prompt_zh/en、variants；
  - `locations`。
- **`preserve_locked`**：重生成时不覆盖 `locked=true` 角色的受锁字段。

### 5.5 VisualPromptPipeline（配图 Prompt）
- **前置**：VisualBible 已生成。
- **stage**：`scene_cover → keyframes → consistency_merge`。
- **核心逻辑（一致性注入）**：对每个 scene，取 `present_characters` 对应的 `CharacterDesign.consistency_prompt`，合并进 `scene_cover` 与各 `keyframe` 的 `prompt_zh/prompt_en`，并写入 `consistency_prompt_refs` / `referenced_characters`。合并各角色 `negative_prompt` + 全局 negative 进单元 `negative_prompt`。
- **变体**：keyframe 可应用角色 `variants`（换装/受伤/年龄），仅覆盖变化部分，保留 `visual_anchor` 不变特征，记 `applied_variants`。
- **工具中立**：通用结构化 + 中英双语 + Negative；`parameters` 留扩展位（如 aspect_ratio），不写死 MJ/SD 语法。

---

## 6. 异步任务系统

### 6.1 为什么需要
LLM 流式生成单次可达数十秒~600s，同步会超时/阻塞。采用「发起返回 taskId → 轮询」，对齐 `FRONTEND_API.md` §9。

### 6.2 任务模型（持久化）
`tasks` 表字段：`id, project_id, type, status, progress, stage, stage_label, cancelable, result_json, error_json, started_at, created_at, updated_at`。
- `type`：`analysis|script_generate|visual_bible_generate|visual_prompts_generate|yaml_repair`。
- `status`：`pending→running→succeeded|failed|canceled`。

### 6.3 AsyncTaskManager
- `create(type, project_id, payload)`：落库 pending，提交到执行器（asyncio task / 后台 worker），返回 taskId。
- 执行包装：`running` → 周期性更新 progress/stage → 成功写 `result.resourceUrl`（指向资源 GET）→ 失败写 error。
- **恢复**：服务重启或用户重进项目时，从 DB 读 `status in (pending,running)` 的任务；进程内任务若丢失则标记为可重建（或保持 running 由 worker 续跑，取决于执行器实现）。`GET /projects/{id}` 返回 `activeTasks` 供前端恢复轮询。
- **取消**：`cancelable=true` 的任务支持 `cancel`（设置取消标志，pipeline 在 stage 边界检查并安全退出，置 `canceled`）。
- **幂等/防重**：同一 project 同一 type 的进行中任务存在时，再次发起返回现有 taskId（避免重复）。

### 6.4 进度与阶段更新
- pipeline 在每个 stage 切换点调用 `manager.update(taskId, stage, progress)`。
- 流式生成期间可按已产出 token / 已完成子项（如已生成场景数 / 总场景数）估算 progress。

### 6.5 重试
- 失败任务由前端重新调用原发起接口 → 新 taskId（保留用户输入，不复用脏状态）。

---

## 7. YAML 生成 / 校验 / 修复

### 7.1 序列化
- 由结构化 `ScriptDocument.document` 经 `ruamel.yaml` dump，键顺序对齐 §15 Schema 顶层顺序，保证可读与 diff 友好。

### 7.2 校验（两级）
1. **语法级**：YAML parse，失败 → `YAML_SYNTAX`（带 line/column）。
2. **Schema 级**：JSON Schema（`yaml_schema/schema.json`）校验字段/类型/必填/枚举/范围 → `SCHEMA_REQUIRED_MISSING` 等。
3. **引用级**（自定义校验器，§8 规则）：
   - `dialogue.speaker_id` ∈ characters.id，否则 `SPEAKER_NOT_FOUND`；
   - `speaker_name` 与 id 对应名不一致 → `CHARACTER_NAME_MISMATCH`（warning）；
   - `scene.present_characters / relationships.from,to / action.involved_characters` ∈ characters.id；
   - `visual_prompts.referenced_characters` ∈ visual_bible.characters.character_id，否则 `REF_NOT_FOUND`；
   - `scene.location_id / referenced_locations` ∈ visual_bible.locations.id。
- 输出 `YamlValidationResult{valid, issues[], summary}`，issue 带 `path/line/column/suggestion`，供前端定位（`FRONTEND_SPEC.md` §10）。

### 7.3 一键修复（repair）
- 仅处理**可自动解决**项：语法缩进/引号、缺失必填填充占位默认值、明确可解析的引用纠正（如大小写/已知别名映射）。
- 不臆造业务内容；无法自动解决的进 `remainingIssues`。
- 大文档可异步（返回 taskId，type=`yaml_repair`）；小文档同步返回。
- 失败保留原文，返回 `REPAIR_FAILED`。

### 7.4 导出前强制校验
- `GET /export/yaml?validate=true`（默认）：`valid=false` 返回 422 + issues，不产文件。

---

## 8. 人物一致性引擎（工程实现）

### 8.1 单一事实来源
`characters[]` 是角色事实源；`visual_bible.characters[].character_id` 一对一绑定；所有引用以 id 指向，改名只改 `name`。

### 8.2 id 生成
- slug 由角色名（中文→拼音 / 英文小写）规范化，去重加序号，稳定保存。映射：`char_{slug}`、`cd_{slug}`、`loc_{slug}`、`scn_{act}_{idx}`、`kf_{sceneId}_{order}` 等（见 `FRONTEND_SPEC.md` §16.15）。

### 8.3 一致性注入
- 生成 Prompt 时按 §5.5 将 `consistency_prompt`/`visual_anchor` 注入场景与镜头 prompt，记 `consistency_prompt_refs`。

### 8.4 锁定与防漂移
- `locked` + `locked_fields`；重生成 `preserve_locked=true` 跳过受锁字段。

### 8.5 过期（stale）传播
- 修改 `CharacterDesign` 后，标记引用其的 scene `visual_prompts.stale=true` 与 `project.flags.visualPromptsStale=true`；前端提示重生成。
- 修改章节/分析后，标记 `scriptStale`。

### 8.6 变体处理
- `variants`（换装/受伤/年龄）：override 仅覆盖变化部分，保留 anchor；keyframe `applied_variants` 记录，并附一致性风险提示信号。

---

## 9. 持久化设计

### 9.1 ER（概念）

```
projects 1──* chapters
projects 1──1 novel_analysis (含 characters/relationships/events/scene_candidates，可拆表或 JSON 列)
projects 1──1 script_documents (yaml + document_json + quality_report + validation)
projects 1──1 visual_bibles (global_style + characters[] + locations[])
projects 1──* visual_prompts (按 scene 聚合：scene_cover + keyframes)
projects 1──* tasks
settings (全局单行/键值)
```

### 9.2 表与关键列（建议）
- `projects`：id, name, source_title, adaptation_type, target_episodes, target_duration_min, tone, note, stage, settings_json, flags_json, is_example, version, created_at, updated_at。
- `chapters`：id, project_id, title, order, content, word_count, timestamps。
- `novel_analysis`：id, project_id, status, summary, data_json（characters/relationships/events/candidates）, timestamps。
- `script_documents`：id, project_id, version, yaml, document_json, quality_report_json, validation_json, yaml_dirty, timestamps。
- `visual_bibles`：id, project_id, status, data_json, timestamps。
- `visual_prompts`：id, project_id, scene_id, data_json, stale, generated_at。
- `tasks`：见 §6.2。
- `settings`：preferences_json（仅非敏感偏好；**不存任何 Key**）。

> 复杂嵌套（分析/视觉设定/Prompt）默认用 JSON 列存储以贴合 Schema、减少表爆炸；如需按角色/场景查询再范式化拆表。SQLite 用 JSON1，PostgreSQL 用 JSONB。

### 9.3 并发与版本
- `projects`/`script_documents` 带 `version` 乐观锁；冲突返回 409（`CONFLICT`），对齐前端「内容已被更新，请刷新」。

---

## 10. API 实现要点（对齐 FRONTEND_API.md）

- **统一响应信封** `ApiResponse{success,data,error,requestId,timestamp}`：用 FastAPI 依赖/中间件统一包装。
- **统一异常处理器**：把内部异常映射为错误码表（§12 / FRONTEND_API §0.3）+ 正确 HTTP 状态码。
- **requestId**：中间件生成并透传，便于日志追踪。
- **异步发起接口**返回 202 + `{taskId,status:"pending"}`；资源 GET 在任务成功后取最终产物。
- **导出接口**返回文件流 + `Content-Disposition`（命名 `{slug}-script.yaml` 等）。
- **settings**：只暴露 `llm.available/modelLabel`（探测网关可用性）+ 非敏感 preferences；**绝不返回 Key/Base URL**。

---

## 11. 配置与安全

- 所有敏感配置（`LLM_API_BASE`、`GLM_API_KEY`、`TONGYI_API_KEY`）仅在后端 `.env`，提供 `.env.example`（占位、不含真值）。
- `.env` 纳入 `.gitignore`，禁止提交真实 Key。
- 前端无任何密钥入口；`llm.available=false` 时对外统一抽象为「AI 服务不可用」，不泄露内网地址/Key。
- 输入处理：上传文件大小/类型限制、编码探测（UTF-8 优先，失败 `UNSUPPORTED_ENCODING`）。
- LLM 产物视为不可信文本，落库前必经结构化校验，避免注入脏结构。
- 内网网关：生产部署需保证后端可达 `172.16.x` 网关；不可达即 `LLM_SERVICE_UNAVAILABLE`。

---

## 12. 错误码契约（后端侧，对齐前端）

实现统一错误码（与 `FRONTEND_API.md` §0.3 一致）：
`VALIDATION_ERROR, PROJECT_NOT_FOUND, CHAPTER_COUNT_INSUFFICIENT, UPLOAD_FAILED, FILE_TOO_LARGE, UNSUPPORTED_ENCODING, PARSE_FAILED, TASK_FAILED, MODEL_UNPARSEABLE, YAML_INVALID, REPAIR_FAILED, SCHEMA_LOAD_FAILED, EXPORT_FAILED, PRECONDITION_FAILED, CONFLICT, LLM_SERVICE_UNAVAILABLE, RATE_LIMITED, INTERNAL_ERROR`。
- 每个错误对象含 `code/message/details/retryable`。
- `retryable` 决定前端是否展示「重试」。

---

## 13. 测试策略

- **单元**：parsers（结构化解析/重试）、yaml validator（语法/Schema/引用各错误码）、repair、id 生成、一致性注入。
- **契约测试**：每个 API 的请求/响应与 `FRONTEND_API.md` 示例对齐（含错误码与状态码）。
- **Schema 一致性测试**：`yaml_schema/schema.json` 与 `FRONTEND_SPEC.md` §16 字段表保持同步（CI 校验）。
- **流水线集成测试**：用内置示例小说跑 analysis→script→visual_bible→visual_prompts→export 全链路（LLM 可用 mock/录制响应避免内网依赖）。
- **任务系统测试**：状态机流转、恢复（重启后从 DB 续）、取消、防重。
- **LLM 隔离**：测试默认 mock LLM；提供开关跑真实内网（仅内网环境）。

---

## 14. 部署与运行

- **运行**：`uvicorn app.main:app`（生产多 worker；任务执行器需注意多 worker 下的任务归属——单机默认单 worker 或用共享 broker）。
- **DB 迁移**：Alembic 管理 schema 变更。
- **环境切换**：换部署环境务必更新 `LLM_API_BASE`（内网约束）；换模型改 `llm_client.py` 模型名。
- **健康检查**：`/health` + LLM 网关可达性探测（喂给 settings.llm.available）。
- **日志**：结构化日志带 requestId/taskId；记录 LLM 用途(purpose)/耗时/重试次数（不记 Key、不记完整原文以控体积/隐私）。

---

## 15. YAML Schema 落地

- `yaml_schema/schema.json`：机器可读 JSON Schema，**字段定义与 `FRONTEND_SPEC.md` §16 完全一致**（metadata/source/adaptation/characters/relationships/visual_bible/acts/scenes/action/dialogue/conflict/visual_prompts/quality_report/validation）。
- `GET /api/schema/yaml` 返回由该 Schema 派生的结构化文档（含 rationale/idConventions/referenceRules），供前端 SchemaDocViewer 展示，三处（展示/校验/导出）同源。
- `validator.py`：JSON Schema 校验 + §7.2 引用校验器组合。

---

## 16. 实现里程碑（开发顺序建议）

1. 脚手架：FastAPI + config + DB models + ApiResponse/异常处理 + 错误码。
2. 项目/章节 CRUD + 上传/解析（不依赖 LLM，先打通持久化与契约）。
3. 任务系统（AsyncTaskManager + tasks 持久化 + 轮询接口 + 恢复）。
4. llm_client（ChatOpenAI + astream）+ parsers（结构化/重试）。
5. AnalysisPipeline → 分析接口闭环（含确认）。
6. ScriptPipeline + YamlService（序列化）+ 校验器 + repair。
7. VisualBiblePipeline（含 locked/preserve_locked/一致性字段）。
8. VisualPromptPipeline（一致性注入 + 变体 + stale 传播）。
9. 导出（yaml/markdown/prompts）+ 导出前强制校验。
10. schema 接口 + 示例项目 + settings（可用性探测）。
11. 测试补全（契约/Schema 同步/流水线集成）+ 部署配置。

---

> 本文为后端/系统实现依据，与面向前端的三份文档（FRD / FRONTEND_API / FRONTEND_SPEC）共同构成 Novel2Script 的完整开发文档集。LLM 接入仅采用本项目有效的连接配置，未引入任何其他项目的角色分工设定。
```

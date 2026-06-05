# Novel2Script AI 小说转剧本工具 — 功能需求文档（FRD）

> 文档编号：①/③
> 配套文档：`docs/FRONTEND_API.md`（前端 API 文档）、`docs/FRONTEND_SPEC.md`（页面交互 / 组件 / 数据模型 / Schema 文档）

---

## 一、文档目标

本文档面向 **「前端设计与开发 AI」**。它与 `FRONTEND_API.md`、`FRONTEND_SPEC.md` 共同构成完整的前端实现依据。三份文档的分工：

| 文档 | 职责 |
|---|---|
| `FRD.md`（本文） | 产品背景、功能模块清单、用户流程、AI 任务机制概念、验收标准 |
| `FRONTEND_API.md` | 全部 REST 接口、请求/响应示例、状态码、调用时机、异步任务轮询协议 |
| `FRONTEND_SPEC.md` | 页面信息架构、组件规格、TypeScript 数据模型、状态管理、YAML 编辑/校验交互、人物一致性交互、导出、错误与空状态、完整 YAML Schema 字段级草案 |

阅读本文档后，前端 AI 应能据此（结合另两份）完成：

1. 页面结构设计
2. 交互流程设计
3. 前端组件拆分
4. 数据状态管理
5. API 对接
6. 表单校验
7. YAML 编辑与校验展示
8. 配图 Prompt 展示与复制
9. 错误状态与空状态处理

**约束（贯穿三份文档）：**

- 不生成任何视觉风格：不指定配色、字体、圆角、阴影、图标库、动画风格、间距体系。
- 不写具体代码（数据模型用 TypeScript `interface` 仅作结构契约描述，不是实现）。
- 只描述信息架构、组件结构、交互逻辑、状态流转与 API 契约。
- 视觉层（布局密度、风格、主题、响应式断点的具体取值）留空，交由专业前端设计 AI 决定。

---

## 二、项目背景与范围

### 2.1 背景

对应议题「AI 小说转剧本工具」。许多小说作者希望将作品改编为剧本，但人工改编门槛高、耗时长。本产品提供 AI 辅助能力，降低改编门槛、提升效率。

### 2.2 基础要求

- 能将 **3 个章节以上** 的小说文本自动转换为 **结构化剧本**，并输出 **YAML 格式**。
- 额外提供一篇 **YAML Schema 文档**，定义剧本结构并解释 Schema 的设计原因（完整字段级草案见 `FRONTEND_SPEC.md`）。

### 2.3 扩展要求（亮点）

- 在剧本 YAML 之外，额外生成 **「AI 生图 Prompt」**：为角色、场景、关键镜头生成适合 AI 生图工具使用的配图 Prompt。
- 重点解决 **人物一致性**：通过「角色视觉设定 / 视觉锚点 visualAnchor / 角色 ID 绑定 / 锁定人物设定 locked / 一致性 Prompt consistencyPrompt / Negative Prompt」等手段，尽量保证同一角色在不同场景中的外貌一致。

### 2.4 持久化与多项目（已确认）

- 支持 **多项目列表 + 历史项目**，非「刷新即丢」的轻量 demo。
- 支持：新建项目、查看历史项目、编辑项目、删除项目、继续上次未完成的项目、恢复 AI 任务状态。
- 持久化对象：项目基础信息、章节、AI 分析结果、剧本 YAML、人物视觉设定（Visual Bible）、生图 Prompt、任务状态。
- 因此 `GET /api/projects` 返回多个项目；首页/项目页展示项目列表。

### 2.5 LLM 接入形态（影响 Settings 与错误处理，已确认）

- 大模型由 **后端统一托管**：后端使用 LangChain `ChatOpenAI`（OpenAI 兼容接口）+ 流式输出（`.astream()`）。
- 模型与网关、API Key 等敏感配置由后端 `.env` 管理，**前端不配置 API Key、不持有密钥**。
- 因此：
  - 「设置页 / API Key 配置页」对前端为 **可选**，默认降级为「模型与任务偏好查看页」（只读为主，可放置非敏感偏好开关）。
  - 「API Key 未配置 / 模型不可用」是 **服务端错误**，前端只需识别并提示，不提供前端填写 Key 的入口（除非后端显式开放该能力，见 `FRONTEND_API.md` 的 settings 接口约定）。
- 生图 Prompt 面向 **通用结构化格式**（中英双语 prompt + Negative Prompt），不绑定特定生图工具（不强制 Midjourney `--ar` 或 SD 权重语法，但 Schema 预留 `parameters` 扩展位）。

---

## 三、产品功能总览（模块清单）

> 说明格式：每个模块给出「功能目标 / 用户能做什么 / 前端需展示什么 / 依赖数据 / 调用 API / 常见错误状态」。
> API 仅列接口标识，完整契约见 `FRONTEND_API.md`。数据模型名称见 `FRONTEND_SPEC.md` 第六节。

### M1 项目管理模块

- **功能目标**：管理多个改编项目的全生命周期与持久化。
- **用户能做什么**：新建 / 打开 / 编辑 / 删除项目；查看历史项目列表；继续未完成项目；恢复进行中的 AI 任务。
- **前端需展示**：项目列表（名称、改编目标、进度阶段、更新时间、当前任务状态徽标）；项目详情头部（ProjectHeader）。
- **依赖数据**：`Project`、`ProjectSettings`、`AiTask`（用于恢复）。
- **调用 API**：`POST/GET /api/projects`、`GET/PUT/DELETE /api/projects/{projectId}`。
- **常见错误**：列表加载失败、项目不存在（404）、删除失败、并发更新冲突（409）。

### M2 小说输入模块

- **功能目标**：录入或上传待改编的小说原文。
- **用户能做什么**：手动粘贴/编辑章节文本；上传文本文件（.txt/.md）；查看字数统计；增删改章节。
- **前端需展示**：章节编辑器、章节列表、字数面板、上传区、章节数量校验提示（≥3）。
- **依赖数据**：`Chapter[]`、`Project`。
- **调用 API**：`POST/PUT/DELETE /api/projects/{projectId}/chapters`、`POST .../chapters/parse`、`POST .../upload-text`。
- **常见错误**：上传失败、文件过大、编码不支持、章节数量不足、解析失败。

### M3 章节解析模块

- **功能目标**：将整篇粘贴/上传的长文本自动切分为多个章节。
- **用户能做什么**：触发自动切分；预览切分结果；手动合并/拆分/重命名章节后确认。
- **前端需展示**：解析结果预览（章节标题、起止、字数）、可编辑的章节边界、确认按钮。
- **依赖数据**：原始文本、解析返回的 `Chapter[]`。
- **调用 API**：`POST .../chapters/parse`、`POST .../upload-text`（含可选自动解析）。
- **常见错误**：无法识别章节边界、切分数量不足 3、解析超时。

### M4 AI 小说分析模块

- **功能目标**：对小说进行结构化理解，产出角色、关系、关键事件、候选场景等分析结果。
- **用户能做什么**：提交分析任务；查看进度；查看分析结果；确认/驳回分析结果。
- **前端需展示**：分析摘要、角色列表、关系图、事件时间线、候选场景列表；任务进度（TaskProgressIndicator）。
- **依赖数据**：`Chapter[]`、`NovelAnalysis`、`AiTask`。
- **调用 API**：`POST .../analysis`（异步，返回 taskId）、`GET /api/tasks/{taskId}`、`GET .../analysis`。
- **常见错误**：任务失败、模型返回不可解析、章节不足、超时、网关不可用（服务端 Key/模型错误）。

### M5 AI 剧本生成模块

- **功能目标**：基于已确认的分析结果生成结构化剧本，并序列化为 YAML。
- **用户能做什么**：触发生成；查看进度；查看剧本预览（幕/场/对白/动作）；查看质量报告。
- **前端需展示**：剧本预览（ScriptPreview / ActCard / SceneCard / DialogueBlock）、生成进度、质量报告。
- **依赖数据**：`NovelAnalysis`（已确认）、`ScriptDocument`、`AiTask`。
- **调用 API**：`POST .../script/generate`（异步）、`GET /api/tasks/{taskId}`、`GET .../script`。
- **常见错误**：生成失败、产物不符合 Schema、分析未确认即生成、超时。

### M6 YAML 编辑与校验模块

- **功能目标**：让用户直接查看/编辑剧本 YAML，并按 Schema 校验。
- **用户能做什么**：编辑 YAML；保存；手动/自动校验；查看错误并定位；一键修复。
- **前端需展示**：YAML 编辑器、dirty 状态、校验结果面板（错误/警告列表、定位行号、引用错误）。
- **依赖数据**：`ScriptDocument.yaml`、`YamlValidationResult`、Schema。
- **调用 API**：`PUT .../script/yaml`、`POST .../script/validate`、`POST .../script/repair-yaml`。
- **常见错误**：YAML 语法错误、Schema 字段缺失、ID 引用错误、人物名不一致、speaker 不存在、修复失败。

### M7 YAML Schema 文档模块

- **功能目标**：向用户展示剧本 YAML 的结构定义与设计原因，作为编辑/校验的依据。
- **用户能做什么**：浏览字段定义、类型、是否必填、默认值、示例、设计原因、校验规则；查看示例 YAML。
- **前端需展示**：Schema 文档查看器（SchemaDocViewer）、字段表、ID 命名规范、引用关系说明、示例。
- **依赖数据**：Schema 文档（结构化 JSON 或 Markdown）、示例 YAML。
- **调用 API**：`GET /api/schema/yaml`、`GET /api/schema/example`。
- **常见错误**：Schema 加载失败、示例缺失。

### M8 人物视觉设定模块（Character Visual Bible）

- **功能目标**：为每个角色建立稳定的视觉设定，作为人物一致性的「单一事实来源」。
- **用户能做什么**：生成视觉设定；查看/编辑角色外貌字段、visualAnchor、consistencyPrompt、negativePrompt；锁定/解锁角色；维护场景/地点设定。
- **前端需展示**：全局视觉风格、角色设定卡列表、地点设定、锁定状态、修改后「需重新生成场景 Prompt」提示。
- **依赖数据**：`VisualBible`、`GlobalVisualStyle`、`CharacterDesign[]`、`LocationDesign[]`、`Character[]`。
- **调用 API**：`POST .../visual-bible/generate`（异步）、`GET .../visual-bible`、`PUT .../visual-bible/characters/{characterId}`、`POST .../characters/{characterId}/lock`、`.../unlock`。
- **常见错误**：生成失败、锁定字段被编辑、保存冲突、角色与剧本 ID 不一致。

### M9 AI 生图 Prompt 生成模块

- **功能目标**：为角色、场景、关键镜头生成可直接用于 AI 生图工具的结构化 Prompt（中英双语 + Negative）。
- **用户能做什么**：生成 Prompt；查看场景封面 Prompt（scene_cover）与关键镜头 Prompt（keyframes）；中英切换；复制；按场景/镜头重新生成。
- **前端需展示**：VisualPromptPanel、ScenePromptCard、KeyframePromptCard、复制按钮、引用角色徽标。
- **依赖数据**：`VisualPrompt[]`、`KeyframePrompt[]`、`VisualBible`、`Scene[]`。
- **调用 API**：`POST .../visual-prompts/generate`（异步）、`GET .../visual-prompts`、`POST .../scenes/{sceneId}/visual-prompts/regenerate`、`.../keyframes/{keyframeId}/regenerate`。
- **常见错误**：生成失败、引用的角色/地点不存在、视觉设定未生成即生成 Prompt、重新生成失败。

### M10 人物一致性管理模块

- **功能目标**：保证同一角色在不同场景的外貌一致，并对一致性风险进行提示。
- **用户能做什么**：锁定角色设定；查看哪些 Prompt 引用了该角色；当设定变更时收到「下游 Prompt 可能过期」提示并选择批量重生成；处理换装/受伤/年龄变化等特殊情况（通过 variant/override 字段）。
- **前端需展示**：一致性风险提示、引用关系（referencedCharacters）、过期标记、批量重生成入口。
- **依赖数据**：`CharacterDesign.locked/visualAnchor/consistencyPrompt/negativePrompt`、`VisualPrompt.referencedCharacters`。
- **调用 API**：与 M8/M9 相同接口；批量重生成走 `visual-prompts/generate` 或逐场景 regenerate。
- **常见错误**：锁定冲突、过期未刷新、特殊变体覆盖导致一致性下降。

### M11 导出与复制模块

- **功能目标**：导出剧本与 Prompt 包，支持多种粒度的复制。
- **用户能做什么**：导出 YAML / Markdown 剧本 / Prompt 包；复制单条 Prompt、整场景 Prompt、角色一致性 Prompt、Negative Prompt。
- **前端需展示**：导出按钮、复制按钮、成功/失败反馈、导出前校验提示。
- **依赖数据**：`ScriptDocument`、`VisualPrompt[]`、`VisualBible`、`ExportResult`。
- **调用 API**：`GET .../export/yaml`、`.../export/markdown`、`.../export/prompts`；复制为前端本地能力。
- **常见错误**：导出失败、未通过校验、复制失败（剪贴板权限）。

### M12 示例项目模块

- **功能目标**：提供内置示例，帮助用户快速理解产物形态。
- **用户能做什么**：浏览示例项目；以只读方式查看示例的分析/剧本/视觉设定/Prompt；可「基于示例创建副本」。
- **前端需展示**：示例列表、示例详情（复用工作台只读态）。
- **依赖数据**：示例 `Project` 与其产物（来自 schema/example 与示例项目接口）。
- **调用 API**：`GET /api/schema/example`、`GET /api/projects`（带示例标识）或专用示例返回。
- **常见错误**：示例加载失败、示例为空。

### M13 错误处理与任务状态模块

- **功能目标**：统一所有 AI 任务的进度展示与全局错误处理。
- **用户能做什么**：查看任务进度/阶段；取消任务（若支持）；重试失败任务；离开后恢复任务。
- **前端需展示**：TaskProgressIndicator、ErrorMessage、重试入口、恢复提示。
- **依赖数据**：`AiTask`、`ApiResponse.error`。
- **调用 API**：`GET /api/tasks/{taskId}`，及各模块的发起/重试接口。
- **常见错误**：任务失败、轮询中断、网络错误、服务端模型/网关错误。

---

## 四、用户流程（文字流程图）

### 4.1 正常主流程（端到端）

```
进入首页 (Home)
  └─ 查看项目列表 / 示例项目
        │
        ▼
新建项目 (Create Project)
  └─ 填写项目基础信息：项目名、原作名、改编目标(电影/剧集/短剧/舞台剧)、目标集数/时长、语气风格、备注
        │ 校验：项目名必填；改编目标必选
        ▼
小说输入 (Novel Input)
  ├─ 方式A：手动新建章节并粘贴正文
  ├─ 方式B：上传 .txt/.md → 触发章节解析(parse) → 预览/调整章节边界 → 确认
        │ 校验：有效章节数 ≥ 3，且每章正文非空
        ▼
提交 AI 分析 (Submit Analysis)  ──► 创建异步任务 taskId
        │ loading：TaskProgressIndicator 显示 stage + progress（轮询 GET /tasks/{taskId}）
        ▼
查看 AI 分析结果 (Analysis Result)
  └─ 摘要 / 角色列表 / 关系图 / 事件时间线 / 候选场景
        │
        ▼
确认分析结果 (Confirm Analysis)   ── 标记 analysis.status = confirmed
        │
        ▼
生成 YAML 剧本 (Generate Script)  ──► 异步任务
        │ loading：进度
        ▼
查看剧本预览 (Script Preview)     ── 幕/场/对白/动作 + 质量报告
        │
        ▼
编辑 YAML (Edit YAML)  ── dirty 标记
        │
        ▼
执行 YAML 校验 (Validate)  ── 显示错误/警告 + 行号定位 + 引用错误
        │（通过则继续）
        ▼
生成角色视觉设定 (Generate Visual Bible) ──► 异步任务
        │
        ▼
锁定 / 修改人物视觉设定 (Lock / Edit Character Design)
        │
        ▼
生成场景与关键镜头生图 Prompt (Generate Visual Prompts) ──► 异步任务
        │
        ▼
复制 Prompt (Copy)  ── 单条 / 整场景 / 一致性 / Negative
        │
        ▼
导出 YAML (Export)  ── 导出前强制校验
        │
        ▼
（随时）查看 YAML Schema 文档 / 查看示例项目
```

### 4.2 用户返回修改流程

- 任意阶段可通过工作台导航回到上游步骤。
- 若回到「小说输入」并修改章节 → 提示「分析结果与下游产物（剧本/视觉设定/Prompt）可能过期」，需用户确认是否重新分析。
- 若回到「分析结果」并重新确认 → 提示剧本需重新生成或重新校验。
- 若修改「人物视觉设定」→ 提示「引用该角色的场景 Prompt 可能过期」，提供批量重新生成入口（见第十一章交互）。
- 任何「过期」状态以非阻塞徽标 + 可操作按钮呈现，不强制立即重做。

### 4.3 失败重试流程

```
发起任务 → 任务 failed
  ├─ ErrorMessage 显示原因（error.code/message）+ 可读建议
  ├─ 保留用户输入（章节、已编辑 YAML 不丢失）
  ├─ 操作：重试（重新 POST 同一发起接口）/ 修改输入后重试 / 取消
  └─ 若为服务端模型/网关错误 → 提示「服务暂不可用，请稍后重试」，不暴露密钥细节
```

### 4.4 AI 任务进行中（loading）流程

```
POST 发起接口 → 返回 { taskId, status: pending }
  → 前端进入 loading：禁用重复提交，显示 TaskProgressIndicator
  → 轮询 GET /api/tasks/{taskId}（建议 1.5~3s 间隔，指数退避上限）
       status: pending → running(stage/progress 更新) → succeeded | failed | canceled
  → succeeded：拉取结果接口（如 GET .../analysis）并渲染
  → failed：进入 4.3
  → 用户可离开页面；返回后通过项目内 activeTasks 恢复轮询（见第九章）
```

### 4.5 YAML 校验失败后的修复流程

```
校验返回 valid=false + issues[]
  → YamlValidationPanel 列出 issue（severity/path/line/message/code）
  → 点击 issue 跳转编辑器对应行高亮
  → 用户可：
       a) 手动修改 → 重新校验
       b) 一键修复 repair-yaml（异步或同步）→ 返回修复后的 yaml + 仍存在的 issues
           ├─ 修复成功：写回编辑器，提示「已修复 N 项，仍有 M 项需处理」
           └─ 修复失败：保留原文，提示失败原因，引导手动修复
  → 导出前再次强制校验：valid=false 时禁止导出并聚焦首个 error
```

---

## 五、AI 任务机制（概念层）

> 完整字段、轮询协议、`AiTask` JSON 示例见 `FRONTEND_API.md` 第九节。此处只描述产品概念。

- **为什么需要任务机制**：AI 分析、剧本生成、视觉设定生成、Prompt 生成均可能耗时（后端流式生成，单次可达数十秒至数分钟，timeout 600s）。同步请求会阻塞 UI 且易超时，因此采用「发起即返回 taskId + 轮询」的异步模型。
- **任务类型**：`analysis` / `script_generate` / `visual_bible_generate` / `visual_prompts_generate` / `yaml_repair`（可同步）。
- **任务状态**：`pending`（已入队）→ `running`（执行中，带 stage 与 progress）→ `succeeded` / `failed` / `canceled`。
- **stage（阶段）**：每类任务有可读阶段名（如分析：`reading_chapters` → `extracting_characters` → `building_relationships` → `detecting_events` → `selecting_scenes` → `summarizing`）。
- **恢复**：项目详情接口返回该项目的 `activeTasks`，前端进入项目即可恢复轮询；不依赖本地内存。
- **取消**：是否支持取消由后端在 `AiTask.cancelable` 标记；支持时前端提供取消入口。
- **结果拉取**：任务 `succeeded` 后，前端调用对应资源 GET 接口获取最终产物（分析/剧本/视觉设定/Prompt）。

---

## 六、前端验收标准（交付给前端 AI）

前端实现需满足以下可验收条件（与三份文档对应）：

1. **页面覆盖完整**：实现第四章（`FRONTEND_SPEC.md`）列出的全部页面，且每页具备初始/加载/成功/空/错误五态。
2. **用户流程可走通**：第四节正常主流程、返回修改、失败重试、loading、YAML 校验修复五条流程均可在 UI 中完整走通。
3. **所有 API 调用点明确**：每个数据来源都对应 `FRONTEND_API.md` 中明确接口与调用时机，无「凭空数据」。
4. **表单校验完整**：项目表单、章节输入、章节数量（≥3）、视觉设定编辑等校验规则全部实现并有可见反馈。
5. **AI 任务状态展示完整**：发起、轮询、stage/progress、成功、失败、取消、离开恢复均有 UI 表现。
6. **YAML 流程清晰**：编辑（dirty）、保存、自动/手动校验、错误定位、一键修复、导出前强制校验闭环可用。
7. **人物视觉设定**：可展示、编辑、锁定/解锁；锁定字段不可编辑；变更后给出下游 Prompt 过期提示。
8. **Prompt 能力**：scene_cover 与 keyframes 可展示；中英切换；可复制单条/整场景/一致性/Negative；可按场景/镜头重新生成。
9. **错误与空状态完整**：实现第十三、十四章（`FRONTEND_SPEC.md`）的全部错误类型与空状态，含文案、可执行操作、是否重试、是否保留输入。
10. **不引入视觉风格限制**：实现中不得写死配色/字体/圆角/阴影/图标库/动效，视觉层可由设计 AI 自由替换；组件与逻辑解耦于样式。

---

## 七、术语表

| 术语 | 含义 |
|---|---|
| Visual Bible | 人物视觉设定集合，是人物一致性的单一事实来源 |
| visualAnchor | 视觉锚点：角色最稳定、最具辨识度的固定特征短语集合，用于跨场景复用 |
| consistencyPrompt | 一致性 Prompt：由角色固定设定拼装、可直接附加到任意场景 Prompt 前的角色描述串 |
| negativePrompt | 反向 Prompt：声明不希望出现的特征，降低生图偏差 |
| locked | 锁定：固定角色关键视觉字段，防止下游生成/编辑漂移 |
| scene_cover | 场景封面 Prompt：代表整场的一张主图 Prompt |
| keyframe | 关键镜头 Prompt：场景内的若干关键画面 Prompt |
| dirty | 编辑器未保存的脏状态 |
| stale / 过期 | 上游变更后，下游产物可能不再一致的标记 |
```

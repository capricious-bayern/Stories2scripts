# Novel2Script AI 小说转剧本工具 — 页面交互 / 组件 / 数据模型 / Schema 文档

> 文档编号：③/③
> 配套：`docs/FRD.md`（功能需求）、`docs/FRONTEND_API.md`（前端 API）
> 重要约束：本文档**不限定任何视觉风格**（不指定配色/字体/圆角/阴影/图标库/动效/间距具体值），只描述信息架构、组件结构、交互逻辑、状态与数据契约。所有 TypeScript `interface` 仅作数据结构契约，**非实现代码**。

## 目录

- 四、页面信息架构
- 五、前端组件需求
- 六、数据模型设计（TypeScript interface）
- 七、状态管理设计
- 十、YAML 编辑与校验交互
- 十一、人物一致性与配图 Prompt 前端交互
- 十二、导出与复制功能
- 十三、错误处理规范
- 十四、空状态与占位状态
- 十六、YAML Schema 完整字段级草案

---

## 四、页面信息架构

> 通用说明：每个页面均具备五种页面状态（初始 / 加载 / 成功 / 空 / 错误）。下文「页面状态」仅列出该页特有要点。跳转关系中的导航载体（侧栏/步骤条/标签页等具体形态）由设计 AI 决定，这里只约束「可达性」。

### P1 首页（Home）

- **页面用途**：项目入口与总览，展示历史项目与示例项目，提供新建入口。
- **页面入口**：应用根路由 `/`。
- **主要区域**：① 顶部操作区（新建项目、搜索）② 项目列表区 ③ 示例项目区 ④ 文档入口（Schema 文档）。
- **需展示数据**：`ProjectListItem[]`（名称、改编类型、阶段 stage、章节数、更新时间、活动任务徽标）、示例项目列表。
- **核心操作**：新建项目、打开项目、搜索/筛选、删除项目、查看示例、查看 Schema 文档。
- **按钮清单**：`新建项目`、`打开`（每行）、`删除`（每行，触发 ConfirmDialog）、`查看示例`、`Schema 文档`、`重试`（错误态）。
- **表单字段**：搜索框 `q`（可选）。
- **表单校验**：搜索框无强校验。
- **页面状态**：空态=「没有项目」（EmptyState + 新建按钮）；加载=列表骨架；错误=列表区 ErrorMessage + 重试。
- **跳转关系**：→ P2（新建）、→ P5（打开项目进入工作台）、→ P7（Schema 文档）、→ P10（示例项目）。
- **调用 API**：`GET /api/projects`、`DELETE /api/projects/{id}`、`GET /api/schema/example`（示例区）。
- **组件建议**：`ProjectListPanel`(自定义)、`ProjectListItem`、`EmptyState`、`ErrorMessage`、`ConfirmDialog`、`ExampleProjectList`。

### P2 项目创建页（Create Project）

- **用途**：填写项目基础信息并创建项目。
- **入口**：P1「新建项目」、示例页「基于示例创建副本」。
- **主要区域**：① 表单区 ② 操作区。
- **需展示数据**：表单初值（新建为空；副本为示例预填）。
- **核心操作**：填写、提交创建、取消返回。
- **按钮清单**：`创建项目`、`取消`。
- **表单字段**：`name`(项目名)、`sourceTitle`(原作名)、`adaptationType`(改编目标：movie/series/short_drama/stage)、`targetEpisodes`(集数)、`targetDurationMin`(单集/总时长)、`tone`(语气风格)、`note`(备注)、`settings.defaultLanguage`、`settings.promptBilingual`、`settings.autoValidateYaml`。
- **表单校验**：`name` 必填（≤120字）；`adaptationType` 必选；`targetEpisodes`/`targetDurationMin` 为正整数（可选填，与改编类型联动：series 建议填集数）；其余可选。
- **页面状态**：提交中=按钮 loading + 表单禁用；错误=字段内联 + 顶部提示。
- **跳转关系**：创建成功 → P3（小说输入）或 P5（工作台并定位输入步骤）。
- **调用 API**：`POST /api/projects`。
- **组件建议**：`ProjectForm`、`ErrorMessage`。

### P3 小说输入页（Novel Input）

- **用途**：录入/上传小说原文，组织章节，满足 ≥3 章。
- **入口**：P2 创建后、P5 工作台「小说输入」步骤。
- **主要区域**：① 上传区 ② 章节列表 ③ 当前章节编辑器 ④ 字数面板 ⑤ 章节数量校验提示 ⑥ 解析预览（上传/粘贴长文时）。
- **需展示数据**：`Chapter[]`、字数统计、章节数（与 3 的关系）、解析候选 `ParsedChapter[]`。
- **核心操作**：新增章节、编辑章节、删除章节、调整顺序、上传文件、自动切分、确认切分结果、提交分析（满足 ≥3 才可用）。
- **按钮清单**：`新增章节`、`保存章节`、`删除章节`、`上传文件`、`自动切分`、`确认切分`、`提交 AI 分析`（受 ≥3 约束禁用/启用）。
- **表单字段**：章节 `title`、章节 `content`、上传 `file`、解析 `strategy`/`headingPattern`。
- **表单校验**：每章 `content` 非空；有效章节数 ≥ 3（不足则禁用「提交分析」并显示原因）；文件类型限 .txt/.md；文件大小上限（由配置）。
- **页面状态**：空态=「没有章节」（EmptyState + 新增/上传）；加载=上传进度/解析中；错误=上传区/解析区内联，保留已选文件。
- **跳转关系**：→ P4（提交分析后查看结果）；← P2。
- **调用 API**：`POST/PUT/DELETE .../chapters`、`POST .../chapters/parse`、`POST .../upload-text`、`POST .../analysis`。
- **组件建议**：`UploadTextFile`、`ChapterList`、`ChapterEditor`、`WordCountPanel`、`EmptyState`、`ErrorMessage`、`TaskProgressIndicator`（提交后）、`ConfirmDialog`（删除）。

### P4 AI 分析结果页（Analysis Result）

- **用途**：展示并确认 AI 分析产物。
- **入口**：P3 提交分析后、P5 工作台「分析」步骤。
- **主要区域**：① 任务进度区（运行中）② 摘要 ③ 角色列表 ④ 关系图 ⑤ 事件时间线 ⑥ 候选场景。
- **需展示数据**：`AiTask`（运行中）、`NovelAnalysis`（成功后）。
- **核心操作**：查看各分析维度、（可选）人工修订、确认分析、重新分析、返回修改章节。
- **按钮清单**：`开始分析`/`重新分析`、`确认并继续`、`取消任务`（可用时）、`返回修改章节`、`重试`（失败态）。
- **表单字段**：可选的人工修订（角色名/角色定位等内联编辑）。
- **表单校验**：修订时角色名非空、角色 id 唯一。
- **页面状态**：初始=「尚未分析」空态 + 开始按钮；加载=进度（stage/progress）；成功=结果可视化；失败=ErrorMessage + 重试（保留章节输入）。
- **跳转关系**：确认 → P5/P6（剧本生成）；← P3。
- **调用 API**：`POST .../analysis`、`GET /api/tasks/{taskId}`、`GET .../analysis`、`POST .../analysis/confirm`。
- **组件建议**：`AnalysisSummaryPanel`、`CharacterListPanel`、`RelationshipGraphPanel`、`EventTimelinePanel`、`SceneCandidatePanel`、`TaskProgressIndicator`、`ConfirmDialog`、`ErrorMessage`、`EmptyState`。

### P5 剧本工作台页（Script Workspace）

- **用途**：项目主控制台，串联各阶段步骤与剧本预览，承载阶段导航与「过期」提示。
- **入口**：P1 打开项目、各阶段完成后跳转。
- **主要区域**：① ProjectHeader（项目信息/阶段/编辑/删除）② 阶段步骤导航（输入→分析→剧本→YAML→视觉设定→Prompt→导出）③ 剧本预览区 ④ 质量报告 ⑤ 全局任务/过期提示区。
- **需展示数据**：`Project`(含 flags/activeTasks)、`ScriptDocument`(预览)、`QualityReport`、各阶段完成/过期标记。
- **核心操作**：在步骤间导航、触发生成剧本、查看预览、进入 YAML/视觉设定/Prompt 子页、查看过期提示并处理。
- **按钮清单**：`生成剧本`/`重新生成`、`编辑 YAML`（→P6）、`视觉设定`（→P8）、`配图 Prompt`（→P9）、`导出`、`重试`、各「过期-重新生成」按钮。
- **表单字段**：生成选项（结构 `structure`、集数、语言）。
- **表单校验**：生成前需 `analysisConfirmed=true`，否则按钮禁用并提示。
- **页面状态**：初始=「尚未生成剧本」空态；加载=生成进度；成功=预览 + 质量报告；失败=ErrorMessage + 重试。
- **跳转关系**：↔ P3/P4/P6/P8/P9；→ 导出。
- **调用 API**：`GET /api/projects/{id}`、`POST .../script/generate`、`GET .../script`、`GET /api/tasks/{taskId}`、`GET .../export/*`。
- **组件建议**：`ProjectHeader`、`ScriptPreview`、`ActCard`、`SceneCard`、`DialogueBlock`、`QualityReportPanel`、`TaskProgressIndicator`、`RegenerateButton`、`EmptyState`、`ErrorMessage`、`StalenessBanner`(自定义过期提示)。

### P6 YAML 编辑器页（YAML Editor）

- **用途**：直接查看/编辑剧本 YAML 并校验、修复。
- **入口**：P5「编辑 YAML」。
- **主要区域**：① 编辑器区（带行号）② 校验结果面板 ③ 操作区（保存/校验/修复）④ 状态条（dirty/version/校验摘要）。
- **需展示数据**：`ScriptDocument.yaml`、`YamlValidationResult`、dirty 状态、version。
- **核心操作**：编辑、保存、手动校验、一键修复、点击 issue 定位、返回工作台。
- **按钮清单**：`保存`、`校验`、`一键修复`、`撤销修改`、`返回`。
- **表单字段**：YAML 文本（编辑器内容）。
- **表单校验**：导出前强制校验通过；保存时可选即时校验。
- **页面状态**：dirty=未保存提示 + 离开二次确认；加载=保存/校验/修复 loading；校验失败=面板列错误并可定位；修复失败=保留原文 + 提示。
- **跳转关系**：← P5；导出动作可在此或 P5 触发。
- **调用 API**：`PUT .../script/yaml`、`POST .../script/validate`、`POST .../script/repair-yaml`、`GET /api/tasks/{taskId}`（异步修复时）。
- **组件建议**：`YamlEditor`、`YamlValidationPanel`、`ValidationIssueItem`、`TaskProgressIndicator`、`ConfirmDialog`（离开/撤销）、`ErrorMessage`。

### P7 YAML Schema 文档页（Schema Doc）

- **用途**：展示剧本 YAML 的字段定义、规则与设计原因，并提供示例。
- **入口**：P1 文档入口、P6 校验面板「查看 Schema」、全局帮助入口。
- **主要区域**：① Schema 章节导航 ② 字段表（名称/类型/必填/默认/规则/示例）③ 设计原因说明 ④ ID 命名规范 ⑤ 引用关系说明 ⑥ 示例 YAML。
- **需展示数据**：Schema 文档结构（来自 `GET /api/schema/yaml`）、示例（`GET /api/schema/example`）。
- **核心操作**：浏览、锚点跳转、复制示例。
- **按钮清单**：`复制示例 YAML`、`返回`、`重试`。
- **页面状态**：加载=骨架；错误=`SCHEMA_LOAD_FAILED` 提示 + 重试；空=「示例缺失」。
- **跳转关系**：← P1/P6。
- **调用 API**：`GET /api/schema/yaml`、`GET /api/schema/example`。
- **组件建议**：`SchemaDocViewer`、`SchemaSectionNav`、`FieldTable`、`PromptCopyButton`（复制示例）、`ErrorMessage`、`EmptyState`。

### P8 人物视觉设定页（Visual Bible）

- **用途**：管理全局视觉风格、角色视觉设定、地点设定，是人物一致性核心页。
- **入口**：P5「视觉设定」。
- **主要区域**：① 全局风格区 ② 角色设定卡列表 ③ 地点设定区 ④ 生成/重生成操作区 ⑤ 一致性风险/下游过期提示区。
- **需展示数据**：`VisualBible`（`GlobalVisualStyle`、`CharacterDesign[]`、`LocationDesign[]`）、`AiTask`（生成中）。
- **核心操作**：生成视觉设定、编辑角色字段、编辑 visualAnchor/consistencyPrompt/negativePrompt、锁定/解锁、添加变体（换装/受伤/年龄）、复制一致性 Prompt、触发下游 Prompt 重生成。
- **按钮清单**：`生成视觉设定`/`重新生成`、每卡 `编辑`/`保存`/`锁定`/`解锁`/`复制一致性Prompt`/`复制Negative`/`添加变体`、`重试`。
- **表单字段**：角色外貌字段（age/gender/hair/eyes/build/outfit/distinctiveFeatures）、`visualAnchor[]`、`consistencyPrompt`、`negativePrompt`、变体 `label`/`overridePrompt`/`scope`。
- **表单校验**：锁定状态下受锁字段只读；保存时非空校验；version 乐观锁。
- **页面状态**：空=「尚未生成视觉设定」；加载=生成进度/卡片局部 loading；成功=卡片可编辑；错误=ErrorMessage；锁定冲突=提示先解锁。
- **跳转关系**：← P5；→ P9（提示重生成 Prompt）。
- **调用 API**：`POST .../visual-bible/generate`、`GET .../visual-bible`、`PUT .../visual-bible/characters/{id}`、`.../lock`、`.../unlock`、`GET /api/tasks/{taskId}`。
- **组件建议**：`VisualBiblePanel`、`GlobalStylePanel`、`CharacterDesignCard`、`CharacterLockToggle`、`LocationDesignPanel`、`PromptCopyButton`、`VariantEditor`、`TaskProgressIndicator`、`ConfirmDialog`（解锁）、`StalenessBanner`、`ErrorMessage`、`EmptyState`。

### P9 配图 Prompt 页（Visual Prompts）

- **用途**：展示并管理场景封面与关键镜头的生图 Prompt，支持中英切换、复制、重生成。
- **入口**：P5「配图 Prompt」、P8 跳转。
- **主要区域**：① 生成/语言切换操作区 ② 场景列表（每场=ScenePromptCard）③ 每场内 scene_cover + keyframes ④ 引用角色/地点徽标 ⑤ 过期提示。
- **需展示数据**：`VisualPrompt`（按场景聚合）、`KeyframePrompt[]`、`referencedCharacters/Locations`、stale 标记。
- **核心操作**：生成 Prompt、中英切换、复制单条/整场/一致性/Negative、按场景或镜头重生成、应用变体。
- **按钮清单**：`生成 Prompt`/`重新生成全部`、语言切换 `中文/English/双语`、每条 `复制`、整场 `复制整场景`、`复制Negative`、每场/每镜 `重新生成`、`重试`。
- **表单字段**：生成选项（`keyframesPerScene`、`language`、`scope`）、重生成 variant 选择。
- **表单校验**：生成前需 `visualBibleGenerated=true`，否则提示先生成视觉设定。
- **页面状态**：空=「尚未生成 Prompt」；加载=生成进度/卡片局部 loading；成功=可复制；过期=stale 徽标 + 重生成入口；错误=ErrorMessage。
- **跳转关系**：← P5/P8；导出 Prompt 包可在此触发。
- **调用 API**：`POST .../visual-prompts/generate`、`GET .../visual-prompts`、`POST .../scenes/{id}/visual-prompts/regenerate`、`.../keyframes/{id}/regenerate`、`GET .../export/prompts`。
- **组件建议**：`VisualPromptPanel`、`ScenePromptCard`、`KeyframePromptCard`、`PromptCopyButton`、`LanguageToggle`、`RegenerateButton`、`TaskProgressIndicator`、`StalenessBanner`、`ErrorMessage`、`EmptyState`、`ExportButton`。

### P10 示例项目页（Examples）

- **用途**：以只读方式展示内置示例，帮助理解产物形态，支持基于示例创建副本。
- **入口**：P1 示例区。
- **主要区域**：① 示例列表 ② 示例详情（复用工作台只读态：分析/剧本/视觉设定/Prompt）。
- **需展示数据**：示例 `Project` 及其产物（`GET /api/schema/example?type=project`）。
- **核心操作**：浏览示例、只读查看各产物、基于示例创建副本。
- **按钮清单**：`查看详情`、`基于示例创建副本`（→P2 预填）、`返回`。
- **页面状态**：空=「没有示例项目」；加载=骨架；错误=加载失败 + 重试。
- **跳转关系**：→ P2（创建副本）、复用 P4/P5/P8/P9 的只读渲染。
- **调用 API**：`GET /api/schema/example`、`GET /api/projects?includeExamples=true`。
- **组件建议**：`ExampleProjectList`、只读复用上述展示组件、`EmptyState`、`ErrorMessage`。

### P11 设置页 / 模型配置页（可选）

- **用途**：展示服务可用性与非敏感偏好（前端不配置 Key）。
- **入口**：全局菜单。
- **主要区域**：① LLM 服务状态（available/modelLabel，只读）② 偏好设置（默认语言、双语 Prompt、自动校验、轮询间隔）。
- **需展示数据**：`GET /api/settings`。
- **核心操作**：查看服务状态、修改非敏感偏好。
- **按钮清单**：`保存偏好`、`重试`。
- **表单字段**：`defaultLanguage`、`promptBilingual`、`autoValidateYaml`、`pollingIntervalMs`。
- **表单校验**：`pollingIntervalMs` 正整数（建议 1000~5000）。
- **页面状态**：`llm.available=false` → 显眼提示「AI 服务暂不可用（由服务端配置），稍后重试」，不展示任何密钥字段；保存中 loading；错误 ErrorMessage。
- **跳转关系**：全局可达。
- **调用 API**：`GET /api/settings`、`PUT /api/settings`。
- **组件建议**：`SettingsPanel`、`ServiceStatusBadge`、`ErrorMessage`。

### 页面跳转关系总图（文字版）

```
P1 Home ─┬─► P2 Create ─► P3 Input ─► P4 Analysis ─► P5 Workspace ─┬─► P6 YAML Editor
         │                                                          ├─► P8 Visual Bible ─► P9 Visual Prompts
         ├─► P5 Workspace（打开历史项目，按 stage 定位）             └─► 导出（YAML/MD/Prompts）
         ├─► P7 Schema Doc
         └─► P10 Examples ─► P2（基于示例创建副本）
P11 Settings（全局可达，只读为主）
```

---

## 五、前端组件需求

> 规格说明，不含实现代码。每个组件给出：职责 / props（数据结构）/ 输出事件 / 是否 loading / 是否 error / 是否可复用 / 可能子组件。props 类型引用第六节数据模型。

### 1. ProjectHeader
- **职责**：展示项目基础信息与当前阶段，提供编辑/删除入口。
- **props**：`{ project: Project; saving?: boolean }`
- **事件**：`onEdit()`、`onSave(patch: Partial<Project>)`、`onDelete()`、`onNavigateStage(stage)`。
- **loading**：是（保存中）。 **error**：是（保存失败提示）。 **可复用**：是（工作台/示例只读态）。
- **子组件**：`StageBadge`、`ConfirmDialog`。

### 2. ProjectForm
- **职责**：项目创建/编辑表单与校验。
- **props**：`{ initialValue?: Partial<Project>; mode: 'create' | 'edit'; submitting?: boolean }`
- **事件**：`onSubmit(value)`、`onCancel()`、`onChange(value)`。
- **loading**：是。 **error**：是（字段级 + 顶部）。 **可复用**：是。
- **子组件**：字段输入控件、`ErrorMessage`。

### 3. ChapterEditor
- **职责**：编辑单个章节标题与正文，显示字数。
- **props**：`{ chapter: Chapter | null; saving?: boolean }`
- **事件**：`onChange(patch)`、`onSave()`、`onDelete()`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`WordCountPanel`。

### 4. ChapterList
- **职责**：列出章节，支持选择、排序、删除，提示章节数与 ≥3 校验。
- **props**：`{ chapters: Chapter[]; activeChapterId?: string; minRequired: number }`
- **事件**：`onSelect(id)`、`onReorder(orderedIds)`、`onAdd()`、`onDelete(id)`。
- **loading**：否（列表本身）。 **error**：否（由父级）。 **可复用**：是。
- **子组件**：`ChapterListItem`、`ConfirmDialog`、`EmptyState`。

### 5. UploadTextFile
- **职责**：上传 .txt/.md，显示进度，触发可选自动解析。
- **props**：`{ accept: string[]; maxSizeMB: number; autoParse?: boolean; uploading?: boolean; progress?: number }`
- **事件**：`onUpload(file)`、`onParsed(result)`、`onError(error)`。
- **loading**：是（上传进度）。 **error**：是（保留文件名）。 **可复用**：是。
- **子组件**：解析预览列表。

### 6. WordCountPanel
- **职责**：展示单章/全项目字数与章节数统计。
- **props**：`{ wordCount: number; chapterCount: number; minRequired: number }`
- **事件**：无（纯展示）。
- **loading**：否。 **error**：否。 **可复用**：是。

### 7. AnalysisSummaryPanel
- **职责**：展示分析摘要文本。
- **props**：`{ summary: string; loading?: boolean }`
- **事件**：`onEdit(text)`（可选修订）。
- **loading**：是。 **error**：否（父级）。 **可复用**：是。

### 8. CharacterListPanel
- **职责**：展示分析出的角色列表，可内联修订。
- **props**：`{ characters: Character[]; editable?: boolean }`
- **事件**：`onEditCharacter(id, patch)`、`onSelect(id)`。
- **loading**：否。 **error**：否。 **可复用**：是。
- **子组件**：`CharacterListItem`。

### 9. RelationshipGraphPanel
- **职责**：可视化人物关系（图/列表二选一，形态由设计 AI 定）。
- **props**：`{ characters: Character[]; relationships: CharacterRelationship[] }`
- **事件**：`onSelectNode(characterId)`、`onSelectEdge(relationshipId)`。
- **loading**：否。 **error**：是（渲染失败降级为列表）。 **可复用**：是。

### 10. EventTimelinePanel
- **职责**：按章节/顺序展示关键事件时间线。
- **props**：`{ events: KeyEvent[]; characters: Character[] }`
- **事件**：`onSelectEvent(id)`。
- **loading**：否。 **error**：否。 **可复用**：是。

### 11. SceneCandidatePanel
- **职责**：展示候选场景及评分，供确认参考。
- **props**：`{ candidates: SceneCandidate[] }`
- **事件**：`onSelect(id)`、`onToggleInclude(id, included)`。
- **loading**：否。 **error**：否。 **可复用**：是。

### 12. ScriptPreview
- **职责**：渲染结构化剧本预览（幕/场/对白/动作）。
- **props**：`{ document: ScriptDocument['document']; loading?: boolean }`
- **事件**：`onSelectScene(sceneId)`。
- **loading**：是。 **error**：否（父级）。 **可复用**：是。
- **子组件**：`ActCard` → `SceneCard` → `DialogueBlock`/`ActionLine`。

### 13. ActCard
- **职责**：展示一幕及其场景列表。
- **props**：`{ act: Act }`
- **事件**：`onSelectScene(sceneId)`。
- **loading**：否。 **error**：否。 **可复用**：是。
- **子组件**：`SceneCard`。

### 14. SceneCard
- **职责**：展示一个场景（标题/地点/出场角色/动作/对白/冲突摘要）。
- **props**：`{ scene: Scene; characters?: Character[] }`
- **事件**：`onSelect()`、`onJumpToPrompts(sceneId)`。
- **loading**：否。 **error**：否。 **可复用**：是。
- **子组件**：`DialogueBlock`、`ActionLine`。

### 15. DialogueBlock
- **职责**：展示一条对白（说话人 + 台词 + 潜台词/情绪）。
- **props**：`{ dialogue: Dialogue; speakerName?: string }`
- **事件**：无（预览）/ `onEdit`（YAML 联动可选）。
- **loading**：否。 **error**：是（speaker 不存在时高亮提示）。 **可复用**：是。

### 16. YamlEditor
- **职责**：YAML 文本编辑，行号、dirty 跟踪、错误行高亮、定位跳转。
- **props**：`{ value: string; dirty: boolean; issues: ValidationIssue[]; readOnly?: boolean; saving?: boolean }`
- **事件**：`onChange(text)`、`onSave()`、`onValidate()`、`onRepair()`、`onCursorLine(line)`。
- **loading**：是（保存/校验/修复）。 **error**：是。 **可复用**：是（Schema 示例只读复用）。
- **子组件**：`EditorStatusBar`。

### 17. YamlValidationPanel
- **职责**：展示校验结果列表，支持点击定位、过滤错误/警告、触发修复。
- **props**：`{ result: YamlValidationResult; loading?: boolean }`
- **事件**：`onSelectIssue(issue)`、`onRepair()`、`onRevalidate()`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`ValidationIssueItem`。

### 18. SchemaDocViewer
- **职责**：渲染 Schema 文档（章节导航 + 字段表 + 设计原因 + 示例）。
- **props**：`{ schema: SchemaDoc; example?: string; loading?: boolean }`
- **事件**：`onCopyExample()`、`onJumpSection(key)`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`SchemaSectionNav`、`FieldTable`、`PromptCopyButton`。

### 19. VisualBiblePanel
- **职责**：容器，组织全局风格 + 角色卡 + 地点设定 + 生成控制。
- **props**：`{ visualBible: VisualBible | null; generating?: boolean; task?: AiTask | null }`
- **事件**：`onGenerate(options)`、`onRegenerate(options)`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`GlobalStylePanel`、`CharacterDesignCard`、`LocationDesignPanel`、`TaskProgressIndicator`。

### 20. CharacterDesignCard
- **职责**：展示/编辑单个角色视觉设定，含 visualAnchor、一致性 Prompt、Negative、变体、锁定。
- **props**：`{ design: CharacterDesign; editing?: boolean; saving?: boolean }`
- **事件**：`onEditToggle()`、`onChange(patch)`、`onSave()`、`onLock(fields?)`、`onUnlock()`、`onCopyConsistency()`、`onCopyNegative()`、`onAddVariant(variant)`、`onRegenerateDownstream()`。
- **loading**：是（保存/锁定）。 **error**：是（锁定冲突）。 **可复用**：是。
- **子组件**：`CharacterLockToggle`、`PromptCopyButton`、`VariantEditor`、`ConfirmDialog`。

### 21. CharacterLockToggle
- **职责**：切换角色锁定状态，锁定后受锁字段只读，解锁需确认。
- **props**：`{ locked: boolean; lockedFields?: string[]; busy?: boolean }`
- **事件**：`onLock(fields?)`、`onUnlock()`（触发 ConfirmDialog）。
- **loading**：是。 **error**：是。 **可复用**：是。

### 22. LocationDesignPanel
- **职责**：展示/编辑地点设定及其 Prompt。
- **props**：`{ locations: LocationDesign[]; editable?: boolean }`
- **事件**：`onEditLocation(id, patch)`、`onCopyPrompt(id)`。
- **loading**：否。 **error**：否。 **可复用**：是。

### 23. VisualPromptPanel
- **职责**：容器，按场景展示 Prompt，提供语言切换与全局重生成。
- **props**：`{ scenes: VisualPrompt[]; language: 'zh'|'en'|'both'; generating?: boolean; task?: AiTask | null }`
- **事件**：`onGenerate(options)`、`onRegenerateAll()`、`onLanguageChange(lang)`、`onExportPrompts(format)`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`LanguageToggle`、`ScenePromptCard`、`ExportButton`、`TaskProgressIndicator`。

### 24. ScenePromptCard
- **职责**：展示一个场景的封面 Prompt + 关键镜头列表 + 引用角色徽标 + 过期标记。
- **props**：`{ scenePrompt: VisualPrompt; language: 'zh'|'en'|'both' }`
- **事件**：`onCopyCover()`、`onCopyScene()`、`onRegenerateScene()`、`onSelectKeyframe(id)`。
- **loading**：是（重生成）。 **error**：是。 **可复用**：是。
- **子组件**：`KeyframePromptCard`、`PromptCopyButton`、`RegenerateButton`、`StalenessBanner`。

### 25. KeyframePromptCard
- **职责**：展示单个关键镜头 Prompt（中/英/Negative）+ 应用的变体 + 复制/重生成。
- **props**：`{ keyframe: KeyframePrompt; language: 'zh'|'en'|'both' }`
- **事件**：`onCopy()`、`onCopyNegative()`、`onRegenerate(variantIds?)`。
- **loading**：是。 **error**：是。 **可复用**：是。
- **子组件**：`PromptCopyButton`、`RegenerateButton`。

### 26. PromptCopyButton
- **职责**：复制指定文本到剪贴板并给出成功/失败反馈。
- **props**：`{ text: string; label?: string; payloadType?: 'single'|'scene'|'consistency'|'negative' }`
- **事件**：`onCopied()`、`onCopyError(error)`。
- **loading**：否（瞬时）。 **error**：是（剪贴板权限失败 → 降级展示可手动复制文本）。 **可复用**：是。

### 27. ExportButton
- **职责**：触发导出（YAML/MD/Prompt 包），导出前校验，反馈结果。
- **props**：`{ type: 'yaml'|'markdown'|'prompts'; options?: Record<string, unknown>; disabled?: boolean }`
- **事件**：`onExportStart()`、`onExportSuccess(result)`、`onExportError(error)`、`onValidationBlocked(issues)`。
- **loading**：是。 **error**：是。 **可复用**：是。

### 28. TaskProgressIndicator
- **职责**：展示 AI 任务进度（status/stage/progress），支持取消/重试。
- **props**：`{ task: AiTask; cancelable?: boolean }`
- **事件**：`onCancel()`、`onRetry()`。
- **loading**：是（本身即进度态）。 **error**：是（failed 展示）。 **可复用**：是（所有异步任务通用）。

### 29. ErrorMessage
- **职责**：统一错误展示，含文案、错误码、可执行操作、重试。
- **props**：`{ error: ApiError | null; retryable?: boolean; compact?: boolean }`
- **事件**：`onRetry()`、`onDismiss()`。
- **loading**：否。 **error**：自身。 **可复用**：是（全局）。

### 30. EmptyState
- **职责**：统一空态展示，含说明与建议操作按钮。
- **props**：`{ title: string; description?: string; actionLabel?: string }`
- **事件**：`onAction()`。
- **loading**：否。 **error**：否。 **可复用**：是（全局）。

### 31. ConfirmDialog
- **职责**：二次确认（删除、解锁、离开未保存、重新生成覆盖等）。
- **props**：`{ open: boolean; title: string; description?: string; confirmLabel?: string; danger?: boolean }`
- **事件**：`onConfirm()`、`onCancel()`。
- **loading**：是（确认中）。 **error**：否。 **可复用**：是（全局）。

### 32. RegenerateButton
- **职责**：触发重新生成（剧本/视觉设定/场景/镜头 Prompt），可附覆盖确认。
- **props**：`{ scope: 'script'|'visualBible'|'scene'|'keyframe'; busy?: boolean; needsConfirm?: boolean }`
- **事件**：`onRegenerate(options)`。
- **loading**：是。 **error**：是。 **可复用**：是。

### 补充通用组件

- **StalenessBanner**：展示「上游变更，下游可能过期」提示与重新生成入口。props：`{ message: string; actionLabel: string }`，事件 `onAction()`。
- **LanguageToggle**：中文/English/双语切换。props：`{ value; options }`，事件 `onChange`。
- **StageBadge / ServiceStatusBadge / StageStepper**：状态徽标与阶段导航，纯展示 + `onNavigate`。
- **ValidationIssueItem**：单条校验问题，props `{ issue: ValidationIssue }`，事件 `onSelect(issue)`。

---

## 六、数据模型设计（TypeScript interface）

> 以下 `interface` 仅为**数据结构契约**，供前端类型化对接，不是实现代码。所有 id 为字符串；时间为 ISO 8601 字符串。

```typescript
// ===== 通用 =====
type ID = string;
type ISODate = string;
type Lang = 'zh' | 'en' | 'both';

type AdaptationType = 'movie' | 'series' | 'short_drama' | 'stage';
type ProjectStage =
  | 'draft'              // 已创建，未输入
  | 'input_ready'        // 章节就绪(≥3)
  | 'analyzed'           // 分析完成
  | 'analysis_confirmed' // 分析已确认
  | 'script_ready'       // 剧本已生成
  | 'yaml_validated'     // YAML 通过校验
  | 'visual_bible_ready' // 视觉设定已生成
  | 'visual_prompts_ready' // Prompt 已生成
  | 'exported';

type TaskType =
  | 'analysis' | 'script_generate'
  | 'visual_bible_generate' | 'visual_prompts_generate'
  | 'yaml_repair';
type TaskStatus = 'pending' | 'running' | 'succeeded' | 'failed' | 'canceled';
type IssueSeverity = 'error' | 'warning' | 'info';

// ===== 1. Project =====
interface Project {
  id: ID;
  name: string;
  sourceTitle?: string;
  adaptationType: AdaptationType;
  targetEpisodes?: number;
  targetDurationMin?: number;
  tone?: string;
  note?: string;
  stage: ProjectStage;
  settings: ProjectSettings;
  chapterCount: number;
  isExample?: boolean;
  coverImage?: string;           // 示例项目封面图 URL（可选，普通项目无需）
  stageProgress?: number;        // 0~100，由 activeTasks[0].progress 推导，无任务时按 stage 映射
  flags?: ProjectFlags;          // 各阶段完成/过期标记
  activeTasks?: AiTask[];        // 用于恢复进行中的任务
  version?: number;              // 乐观锁
  createdAt: ISODate;
  updatedAt: ISODate;
}

interface ProjectFlags {
  analysisConfirmed: boolean;
  scriptGenerated: boolean;
  yamlValid: boolean;
  visualBibleGenerated: boolean;
  visualPromptsGenerated: boolean;
  visualPromptsStale: boolean;   // 视觉设定变更后置 true
  scriptStale?: boolean;         // 章节/分析变更后置 true
}

// ===== 2. ProjectSettings =====
interface ProjectSettings {
  defaultLanguage: Lang;
  promptBilingual: boolean;      // 是否同时生成中英 Prompt
  autoValidateYaml: boolean;     // 保存/编辑后自动校验
  pollingIntervalMs?: number;
}

// ===== 3. Chapter =====
interface Chapter {
  id: ID;
  projectId: ID;
  title: string;
  order: number;
  content: string;
  wordCount: number;
  createdAt: ISODate;
  updatedAt: ISODate;
}

interface ParsedChapter {     // 解析候选（未落库）
  tempId: string;
  title: string;
  order: number;
  wordCount: number;
  preview: string;
}

// ===== 4. NovelAnalysis =====
interface NovelAnalysis {
  id: ID;
  projectId: ID;
  status: 'not_started' | 'generating' | 'generated' | 'confirmed';
  summary: string;
  characters: Character[];
  relationships: CharacterRelationship[];
  keyEvents: KeyEvent[];
  sceneCandidates: SceneCandidate[];
  createdAt: ISODate;
  updatedAt: ISODate;
}

// ===== 5. Character =====
interface Character {
  id: ID;                       // char_{slug}
  name: string;
  aliases?: string[];
  role?: 'protagonist' | 'antagonist' | 'supporting' | 'minor';
  description?: string;
  firstAppearChapter?: number;
}

// ===== 6. CharacterRelationship =====
interface CharacterRelationship {
  id: ID;
  fromCharacterId: ID;
  toCharacterId: ID;
  type: string;                 // 盟友/敌对/亲属/师徒...
  description?: string;
  bidirectional?: boolean;
}

// ===== 7. KeyEvent =====
interface KeyEvent {
  id: ID;
  title: string;
  chapter: number;
  order: number;
  summary: string;
  involvedCharacterIds: ID[];
}

// ===== 8. SceneCandidate =====
interface SceneCandidate {
  id: ID;
  title: string;
  sourceChapter: number;
  summary: string;
  characterIds: ID[];
  score?: number;               // 改编价值评分 0~1
  included?: boolean;           // 用户是否纳入
}

// ===== 9. ScriptDocument =====
interface ScriptDocument {
  id: ID;
  projectId: ID;
  version: number;
  yaml: string;                 // YAML 文本
  document: {                   // 结构化镜像
    metadata: Metadata;
    source: SourceInfo;
    adaptation: AdaptationInfo;
    characters: Character[];
    relationships: CharacterRelationship[];
    acts: Act[];
  };
  qualityReport?: QualityReport;
  validation?: YamlValidationResult;
  yamlDirty: boolean;
  createdAt: ISODate;
  updatedAt: ISODate;
}

// ===== 10. Metadata =====
interface Metadata {
  title: string;
  subtitle?: string;
  language: Lang;
  genre?: string[];
  logline?: string;
  createdBy?: string;
  schemaVersion: string;        // 对应 Schema 版本
}

interface SourceInfo {
  title: string;
  author?: string;
  chapterCount: number;
  totalWordCount?: number;
}

// ===== 11. AdaptationInfo =====
interface AdaptationInfo {
  type: AdaptationType;
  targetEpisodes?: number;
  targetDurationMin?: number;
  tone?: string;
  structure?: 'three_act' | 'multi_episode' | 'custom';
  notes?: string;
}

// ===== 12. Act =====
interface Act {
  id: ID;                       // act_{n}
  index: number;
  title: string;
  summary?: string;
  scenes: Scene[];
}

// ===== 13. Scene =====
interface Scene {
  id: ID;                       // scn_{act}_{index}
  index: number;
  title: string;
  locationId?: ID;              // 引用 LocationDesign / 文本地点
  locationName?: string;
  timeOfDay?: string;           // 日/夜/黄昏...
  intExt?: 'INT' | 'EXT';
  presentCharacterIds: ID[];    // 出场角色（引用 characters）
  actionLines: ActionLine[];
  dialogues: Dialogue[];
  conflict?: string;            // 场景冲突摘要
  sourceChapter?: number;
  visualPromptRefs?: ID[];      // 关联的 VisualPrompt id
}

// ===== 14. Dialogue =====
interface Dialogue {
  id: ID;
  order: number;
  speakerId: ID;                // 必须存在于 characters[].id
  speakerName?: string;         // 冗余展示，需与 speakerId 一致
  text: string;
  subtext?: string;             // 潜台词
  emotion?: string;
  parenthetical?: string;       // 表演提示
}

// ===== 15. ActionLine =====
interface ActionLine {
  id: ID;
  order: number;
  text: string;
  involvedCharacterIds?: ID[];
}

// ===== 16. QualityReport =====
interface QualityReport {
  score: number;                // 0~100，整体评分
  issues: Array<{
    type: 'pacing' | 'consistency' | 'dialogue' | 'structure' | 'other';
    severity: IssueSeverity;
    message: string;
    location?: string;          // act/scene 引用
  }>;
  stats: { actCount: number; sceneCount: number; dialogueCount: number };
  // 场景级细粒度评分（对应 Insight Panel 的 Quality Report 维度）
  sceneReports?: Array<{
    sceneId: ID;
    metrics: Array<{
      key: 'pacing' | 'character_voice' | 'visual_potential' | string;
      label: string;            // 展示名称，如 "Pacing" / "Character Voice"
      score: number;            // 维度分
      max: number;              // 满分（默认 10）
      comment: string;          // 文字点评
    }>;
  }>;
}

// ===== 17. VisualBible =====
interface VisualBible {
  id: ID;
  projectId: ID;
  status: 'not_started' | 'generating' | 'generated';
  globalStyle: GlobalVisualStyle;
  characters: CharacterDesign[];
  locations: LocationDesign[];
  createdAt: ISODate;
  updatedAt: ISODate;
}

// ===== 18. GlobalVisualStyle =====
interface GlobalVisualStyle {
  artStyle?: string;            // 写实/动画/水墨...
  era?: string;                 // 时代/世界观
  palette?: string;             // 色彩倾向（文字描述，非具体色值）
  rendering?: string;           // 渲染/质感描述
  promptZh: string;
  promptEn: string;
  negativePrompt: string;
}

// ===== 19. CharacterDesign =====
interface CharacterDesign {
  id: ID;                       // cd_{slug}
  characterId: ID;              // 绑定 Character.id（角色 ID 绑定）
  name: string;
  locked: boolean;              // 锁定人物设定
  lockedFields?: string[];      // 被锁定的具体字段
  appearance: {
    age?: string;
    gender?: string;
    hair?: string;
    eyes?: string;
    build?: string;
    outfit?: string;
    distinctiveFeatures?: string[]; // 辨识特征
  };
  visualAnchor: string[];       // 视觉锚点：稳定特征短语集
  consistencyPrompt: string;    // 一致性 Prompt（可直接附加到场景前）
  negativePrompt: string;       // 角色级 Negative
  promptZh: string;
  promptEn: string;
  variants?: CharacterVariant[]; // 换装/受伤/年龄变化等
  version?: number;
  createdAt: ISODate;
  updatedAt: ISODate;
}

interface CharacterVariant {
  id: ID;
  label: string;                // 受伤/盛装/少年时期...
  overridePrompt: string;       // 覆盖/追加描述
  negativeOverride?: string;
  scope: 'scene' | 'act' | 'global';
}

// ===== 20. LocationDesign =====
interface LocationDesign {
  id: ID;                       // loc_{slug}
  name: string;
  description?: string;
  promptZh: string;
  promptEn: string;
  negativePrompt: string;
}

// ===== 21. VisualPrompt（按场景聚合）=====
interface VisualPrompt {
  sceneId: ID;
  sceneTitle: string;
  referencedCharacters: ID[];   // 引用角色（必须存在于 VisualBible/characters）
  referencedLocations: ID[];
  sceneCover: PromptUnit;       // scene_cover
  keyframes: KeyframePrompt[];
  stale: boolean;               // 上游设定变更后置 true
  generatedAt?: ISODate;
}

interface PromptUnit {
  id: ID;
  type: 'scene_cover' | 'keyframe' | 'character' | 'location';
  title?: string;
  promptZh: string;
  promptEn: string;
  negativePrompt: string;
  consistencyPromptRefs?: ID[]; // 引用了哪些角色一致性 Prompt
  referencedCharacters?: ID[];
  parameters?: Record<string, unknown>; // 通用扩展位（如 aspectRatio），不绑定具体工具
}

// ===== 22. KeyframePrompt =====
interface KeyframePrompt extends PromptUnit {
  type: 'keyframe';
  order: number;
  appliedVariants?: ID[];       // 应用的角色变体
}

// ===== 23. YamlValidationResult =====
interface YamlValidationResult {
  valid: boolean;
  issues: ValidationIssue[];
  summary?: { errorCount: number; warningCount: number };
  validatedAt?: ISODate;
}

// ===== 24. ValidationIssue =====
interface ValidationIssue {
  code: string;                 // YAML_SYNTAX / SCHEMA_REQUIRED_MISSING / REF_NOT_FOUND / SPEAKER_NOT_FOUND / CHARACTER_NAME_MISMATCH ...
  severity: IssueSeverity;
  path: string | null;          // JSON path 定位
  line?: number | null;
  column?: number | null;
  message: string;
  suggestion?: string;          // 修复建议
}

// ===== 25. AiTask =====
interface AiTask {
  id: ID;
  projectId: ID;
  type: TaskType;
  status: TaskStatus;
  progress: number;             // 0~100
  stage?: string;
  stageLabel?: string;
  cancelable?: boolean;
  result?: { resourceUrl?: string; summary?: string } | null;
  error?: ApiError | null;
  startedAt?: ISODate;
  createdAt: ISODate;
  updatedAt: ISODate;
}

// ===== 26. ApiResponse =====
interface ApiResponse<T> {
  success: boolean;
  data: T | null;
  error: ApiError | null;
  requestId?: string;
  timestamp?: ISODate;
}

interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  retryable?: boolean;
}

// ===== 27. ExportResult =====
interface ExportResult {
  type: 'yaml' | 'markdown' | 'prompts';
  fileName: string;
  mimeType: string;
  url?: string;                 // 下载地址（或 blob）
  size?: number;
  validatedBeforeExport: boolean;
}

// ===== 辅助：Schema 文档结构（SchemaDocViewer 用）=====
interface SchemaDoc {
  version: string;
  title: string;
  sections: SchemaSection[];
  idConventions: Record<string, string>;
  referenceRules: string[];
}
interface SchemaSection {
  key: string;
  title: string;
  rationale: string;
  fields: SchemaField[];
}
interface SchemaField {
  name: string;
  type: string;
  required: boolean;
  default: unknown;
  description: string;
  rules: string[];
  example: unknown;
}
```

---

## 七、状态管理设计

> 描述前端需维护的状态域、字段、流转、触发动作、UI 表现、失败恢复。状态容器选型（Redux/Zustand/Context 等）由实现决定，这里只约束**状态语义**。建议按「服务端数据缓存 + UI 本地状态」分层（服务端缓存可用查询库管理）。

### 7.1 当前项目状态（ProjectState）
- **字段**：`currentProjectId`、`project: Project`、`loading`、`error`、`flags`、`activeTasks`。
- **流转**：`idle → loading → loaded → (updating → loaded) | error`。
- **触发动作**：进入工作台加载详情、编辑保存、删除、阶段导航。
- **UI 表现**：ProjectHeader、StageStepper、过期徽标。
- **失败恢复**：加载失败 → ErrorMessage + 重试；保存冲突(409) → 提示刷新并重新拉取。

### 7.2 章节编辑状态（ChapterState）
- **字段**：`chapters: Chapter[]`、`activeChapterId`、`dirtyChapterIds: Set<id>`、`uploading`、`parseResult: ParsedChapter[]`、`saving`、`error`。
- **流转**：`empty → editing(dirty) → saving → saved`；上传 `idle → uploading → parsed → committed`。
- **触发动作**：新增/编辑/删除章节、上传、自动切分、确认切分。
- **UI 表现**：ChapterList、ChapterEditor、WordCountPanel、章节数 ≥3 校验提示、提交分析按钮可用性。
- **失败恢复**：保存失败保留本地编辑内容；上传失败保留文件名与已粘贴文本；切分失败保留原始文本。

### 7.3 AI 分析任务状态（AnalysisTaskState）
- **字段**：`analysis: NovelAnalysis | null`、`task: AiTask | null`、`polling: boolean`、`error`。
- **流转**：`not_started → submitting → polling(running) → succeeded(loaded) | failed`；`generated → confirmed`。
- **触发动作**：提交分析、轮询、确认、重新分析、取消。
- **UI 表现**：TaskProgressIndicator（stage/progress）、分析结果面板、确认按钮。
- **失败恢复**：failed → 重试（重发起接口）；轮询中断 → 退避重试；离开返回 → 由 `project.activeTasks` 恢复轮询。

### 7.4 剧本生成任务状态（ScriptTaskState）
- **字段**：`script: ScriptDocument | null`、`task: AiTask | null`、`polling`、`error`。
- **流转**：`not_started → submitting → polling → loaded | failed`；上游变更 → `stale`。
- **触发动作**：生成剧本（前置 analysisConfirmed）、轮询、重新生成。
- **UI 表现**：ScriptPreview、QualityReportPanel、进度。
- **失败恢复**：failed → 重试；前置未满足(409) → 引导先确认分析；stale → 非阻塞重生成入口。

### 7.5 YAML 编辑状态（YamlEditState）
- **字段**：`yaml: string`、`baselineYaml: string`、`dirty: boolean`、`version: number`、`saving`、`error`。
- **流转**：`clean → dirty(onChange) → saving → clean(saved)`。
- **触发动作**：编辑、保存、撤销、离开（dirty 时确认）。
- **UI 表现**：YamlEditor、EditorStatusBar（dirty/version）。
- **失败恢复**：保存冲突(409) → 提示刷新并 diff；保存失败保留本地文本；离开前 ConfirmDialog 防丢失。

### 7.6 YAML 校验状态（YamlValidationState）
- **字段**：`validation: YamlValidationResult | null`、`validating`、`autoValidate: boolean`、`activeIssueId`、`error`。
- **流转**：`unvalidated → validating → validated(valid|invalid)`。
- **触发动作**：手动校验、保存后自动校验（防抖）、点击 issue 定位、导出前强制校验。
- **UI 表现**：YamlValidationPanel、编辑器错误行高亮、导出按钮可用性。
- **失败恢复**：校验请求失败 → 重试；invalid → 列错误并支持一键修复。

### 7.7 人物视觉设定状态（VisualBibleState）
- **字段**：`visualBible: VisualBible | null`、`task`、`editingCharacterId`、`savingCharacterId`、`error`、`downstreamStale: boolean`。
- **流转**：`not_started → generating → generated`；角色卡 `view → editing → saving → view`；`unlocked ↔ locked`。
- **触发动作**：生成、编辑角色、保存、锁定/解锁、添加变体、复制。
- **UI 表现**：VisualBiblePanel、CharacterDesignCard、CharacterLockToggle、StalenessBanner。
- **失败恢复**：编辑锁定字段 → 阻止并提示解锁；保存冲突 → 刷新；生成失败 → 重试（preserveLocked 保留已锁定）。

### 7.8 Prompt 生成状态（VisualPromptState）
- **字段**：`prompts: VisualPrompt[]`、`task`、`language`、`regeneratingSceneId`、`regeneratingKeyframeId`、`stale`、`error`。
- **流转**：`not_started → generating → generated`；单场景/单镜头 `idle → regenerating → updated`。
- **触发动作**：生成、重生成（全部/场景/镜头）、语言切换、复制、导出。
- **UI 表现**：VisualPromptPanel、ScenePromptCard、KeyframePromptCard、stale 徽标。
- **失败恢复**：失败 → 局部重试；引用缺失 → 提示先补齐视觉设定；stale → 重生成入口。

### 7.9 导出状态（ExportState）
- **字段**：`exporting: { yaml?: bool; markdown?: bool; prompts?: bool }`、`lastResult: ExportResult | null`、`error`、`blockedIssues: ValidationIssue[]`。
- **流转**：`idle → validating(可选) → exporting → done | blocked | error`。
- **触发动作**：点击导出。
- **UI 表现**：ExportButton loading、成功 toast、blocked 跳校验面板。
- **失败恢复**：blocked → 聚焦首个 error；失败 → 重试。

### 7.10 服务/偏好配置状态（SettingsState）
- **字段**：`settings: { llm: { available; modelLabel }, preferences }`、`loading`、`saving`、`error`。
- **流转**：`loading → loaded → (saving → loaded)`。
- **触发动作**：进入设置页加载、保存偏好。
- **UI 表现**：ServiceStatusBadge、偏好开关。
- **失败恢复**：`llm.available=false` → 全局提示「AI 服务不可用」，相关发起按钮置不可用并附说明；不暴露 Key。

### 7.11 全局状态（GlobalState）
- **字段**：`toasts`、`globalError`、`confirmDialog`、`activePolls: Record<taskId, intervalRef>`。
- **职责**：集中管理任务轮询生命周期（避免重复轮询）、全局提示、全局确认弹窗。

---

## 十、YAML 编辑与校验交互

### 10.1 编辑器需具备的能力
- 显示行号、当前行高亮；支持大文本流畅滚动。
- 错误/警告行内标记（基于 `ValidationIssue.line`），点击校验面板项可滚动并高亮对应行。
- dirty 跟踪：内容与 `baselineYaml` 不一致即 dirty。
- 只读模式（示例/锁定查看复用）。
- 撤销修改（恢复到 `baselineYaml`，需确认）。
- 不限定主题/字体/配色，由设计 AI 决定；仅需支持错误标记可被视觉层样式化。

### 10.2 dirty 标记
- `onChange` 即与 baseline 比对，置 `dirty=true`，状态条显示「未保存」。
- 离开页面（路由切换/关闭）若 dirty，弹 ConfirmDialog。

### 10.3 保存时机
- 手动保存（`保存` 按钮）。
- 可选自动保存：编辑停止后防抖（如 1.5s）触发 `PUT .../script/yaml`，受 `settings.autoValidateYaml` 影响是否带 `validate=true`。
- 保存成功 → `dirty=false`、`version` 自增、更新 baseline。

### 10.4 自动校验 vs 手动校验
- **自动校验**：保存后或编辑防抖后自动调用 `validate`（取决于 `autoValidateYaml`），轻量、非阻塞，结果增量更新面板。
- **手动校验**：点击 `校验`，强制全量校验，适合导出前确认。
- 两者结果都写入 `YamlValidationState.validation`。

### 10.5 校验结果展示
- YamlValidationPanel 按 severity 分组（error 优先），每项显示：code、message、path、行号、suggestion。
- 顶部摘要：`errorCount / warningCount`。
- 点击项 → 编辑器定位高亮；支持「下一个错误」遍历。
- `valid=true` 时显示通过态，解锁导出。

### 10.6 错误类型与处理
| 错误类型 | code | 定位 | 处理建议 |
|---|---|---|---|
| YAML 语法错误 | `YAML_SYNTAX` | line/column | 一键修复优先尝试；否则手动 |
| Schema 字段缺失 | `SCHEMA_REQUIRED_MISSING` | path | 一键修复可填占位/默认值 |
| ID 引用错误 | `REF_NOT_FOUND` | path+line | 提示缺失 id，建议补齐或改引用 |
| 人物名称不一致 | `CHARACTER_NAME_MISMATCH` | path | 警告级，建议同步为 characters 登记名 |
| dialogue speaker 不存在 | `SPEAKER_NOT_FOUND` | path+line | 错误级，必须修正 speakerId |
| visual prompt 引用角色不存在 | `REF_NOT_FOUND`(visualPrompts) | path | 提示先在 VisualBible 添加角色 |

### 10.7 错误定位方式
- 优先用 `line/column` 直接定位编辑器；无行号时用 `path`（JSON path）解析并尝试映射到 YAML 行。
- 定位不可得时，至少高亮面板项并展示 path 供人工查找。

### 10.8 一键修复交互
- 点击 `一键修复` → 调 `repair-yaml`（同步返回修复文本，或异步返回 taskId 走轮询）。
- 成功：写回编辑器（置 dirty 直到保存或自动保存），提示「已修复 N 项，仍有 M 项需处理」，刷新校验面板。
- 修复仅处理可自动解决项（语法、缺省填充、明确引用），不臆造业务内容。

### 10.9 修复失败处理
- 保留原文（不覆盖），ErrorMessage 显示 `REPAIR_FAILED` 原因。
- 引导手动修复，并保留 `remainingIssues` 列表。

### 10.10 导出前是否强制校验
- **强制**：导出 YAML 默认 `validate=true`；`valid=false` 时后端返回 422 + issues，前端拦截、跳校验面板并聚焦首个 error，禁止下载。
- Markdown/Prompt 导出可不强制 YAML 校验，但若剧本结构缺失会提示。

---

## 十一、人物一致性与配图 Prompt 前端交互

> 这是扩展亮点，需重点实现。核心理念：VisualBible 是人物视觉的单一事实来源；场景 Prompt 通过 `referencedCharacters` + `consistencyPrompt` 复用角色设定，保证跨场景一致。

### 11.1 Visual Bible 在前端如何展示
- P8 分三区：全局风格（GlobalStylePanel）、角色设定卡列表（CharacterDesignCard）、地点设定（LocationDesignPanel）。
- 顶部展示生成状态与「下游 Prompt 过期」提示（若有）。

### 11.2 角色卡展示字段
- 头部：`name`、绑定的 `characterId`（角色 ID 绑定，可见且不可改）、`locked` 状态。
- 外貌：age/gender/hair/eyes/build/outfit/distinctiveFeatures。
- visualAnchor（短语集，强调展示，作为「不变特征」）。
- consistencyPrompt（可复制）、negativePrompt（可编辑可复制）。
- promptZh / promptEn（中英）。
- variants（换装/受伤/年龄变化列表）。

### 11.3 visualAnchor 展示与编辑
- 以「标签/短语集合」形式展示，每条可增删改（解锁状态下）。
- 强调其作用：visualAnchor 是跨场景复用的最稳定特征，修改会影响所有引用场景。
- 锁定后只读。

### 11.4 consistencyPrompt 展示与复制
- 显示完整一致性串（含 characterId 前缀 + 关键特征），提供 `复制一致性Prompt` 按钮。
- 说明该串可直接粘贴到任意生图工具，作为角色描述前缀。

### 11.5 negativePrompt 展示与编辑
- 可编辑（解锁时）、可复制。提供常见反向项建议（如 modern clothes、extra fingers），但不强制。

### 11.6 locked 锁定状态交互
- CharacterLockToggle 切换；锁定可指定字段范围（appearance/visualAnchor/consistencyPrompt/negativePrompt）。
- 锁定后卡片对应字段显示「锁」标识且只读。

### 11.7 锁定后哪些字段不可编辑
- 默认锁定全部关键视觉字段（appearance、visualAnchor、consistencyPrompt、negativePrompt）。
- 若指定 `lockedFields`，仅这些只读，其余仍可编辑。
- 重新生成 VisualBible 时 `preserveLocked=true` 不覆盖锁定字段。

### 11.8 解锁是否需确认
- 需要。点击解锁 → ConfirmDialog 提示「解锁可能导致后续生成漂移、影响人物一致性」，确认后调用 unlock 接口。

### 11.9 修改设定后是否提示重新生成场景 Prompt
- 是。任何角色视觉字段保存成功后，若该角色被场景 Prompt 引用，置 `downstreamStale=true`/`visualPromptsStale=true`，在 P8 与 P9 顶部显示 StalenessBanner，提供「重新生成受影响场景 Prompt」入口（可批量或逐场景）。

### 11.10 场景 Prompt 如何自动引用角色设定
- 生成场景/镜头 Prompt 时，后端依据 scene 的出场角色，将对应 `consistencyPrompt` 合并进 promptZh/promptEn，并在 `consistencyPromptRefs`/`referencedCharacters` 标注。
- 前端在 ScenePromptCard/KeyframePromptCard 上以徽标显示「引用了哪些角色」，点击可跳回对应角色卡。

### 11.11 Prompt 页如何展示 scene_cover
- 每个 ScenePromptCard 顶部展示 scene_cover（场景代表图 Prompt）：标题、中/英 prompt、negativePrompt、引用角色徽标、复制按钮、重生成按钮。

### 11.12 Prompt 页如何展示 keyframes
- scene_cover 下方列出 keyframes（按 order），每条 KeyframePromptCard 显示：title、中/英 prompt、negativePrompt、appliedVariants、复制、重生成。

### 11.13 中英 Prompt 切换
- LanguageToggle（中文/English/双语）：作用于整页或单卡。双语模式上下并列展示 promptZh 与 promptEn。
- 复制时按当前语言模式复制（双语模式提供分别复制或合并复制选项）。

### 11.14 Negative Prompt 复制
- 每条 Prompt 与每个角色卡均提供独立 `复制Negative` 按钮，复制 negativePrompt 文本。

### 11.15 人物一致性风险提示
- 触发条件：角色未锁定且被多场景引用、设定被修改后未重生成下游、解锁操作、应用了改变外貌的 variant。
- 表现：在角色卡/场景卡显示风险徽标 + 说明 + 建议操作（锁定 / 重新生成 / 检查 variant）。

### 11.16 同一场景多个角色的 Prompt
- scene_cover 与 keyframe 的 `referencedCharacters` 可含多个角色；Prompt 文本依次合并各角色 consistencyPrompt。
- 前端展示多个角色徽标；复制整场景时包含所有引用角色的一致性信息。

### 11.17 换装/受伤/年龄变化等特殊情况
- 通过 `CharacterVariant`（label/overridePrompt/negativeOverride/scope）表达。
- 在角色卡可添加/编辑变体；在 KeyframePromptCard 重生成时可选择应用某变体（`appliedVariants`）。
- 应用变体时：保留 visualAnchor 的不变部分（如脸型/发色），仅覆盖变化部分（如服装/伤痕/年龄），并在卡上标注「已应用变体：受伤」，同时给出一致性风险提示。

---

## 十二、导出与复制功能

### 12.1 导出 YAML
- **触发位置**：P5 工作台 / P6 编辑器 的 `导出 YAML`。
- **交互反馈**：按钮 loading → 下载文件 / 失败提示。
- **成功提示**：toast「已导出 {fileName}」。
- **失败提示**：422 → 「校验未通过，已跳转至校验面板」；500 → 「导出失败，请重试」。
- **文件命名**：`{slug(projectName)}-script.yaml`。
- **导出前校验**：强制（`validate=true`），不通过禁止下载。

### 12.2 导出 Markdown 剧本
- **触发位置**：P5。可选 `includePrompts`。
- **反馈/成功/失败**：同上；文件名 `{slug}-script.md`。
- **导出前校验**：非强制 YAML 校验；若结构缺失给出警告。

### 12.3 导出 Prompt 包
- **触发位置**：P9。可选 `format`(json/zip/markdown)、`language`。
- **文件名**：`{slug}-prompts.{ext}`。
- **导出前校验**：需 `visualPromptsGenerated=true`，否则提示先生成。

### 12.4 复制单条 Prompt
- **触发位置**：KeyframePromptCard / scene_cover 的 PromptCopyButton。
- **反馈**：复制成功瞬时反馈（toast/按钮态变化，具体由设计 AI 定）。失败降级展示可手动复制文本。

### 12.5 复制整个场景 Prompt
- **触发位置**：ScenePromptCard `复制整场景`。
- **内容**：scene_cover + 全部 keyframes + 引用角色一致性信息 + negative，按当前语言模式组织。

### 12.6 复制角色一致性 Prompt
- **触发位置**：CharacterDesignCard `复制一致性Prompt`。
- **内容**：consistencyPrompt（含 characterId 与稳定特征）。

### 12.7 复制 Negative Prompt
- **触发位置**：角色卡与各 Prompt 卡的 `复制Negative`。
- **内容**：对应 negativePrompt。

### 12.8 复制通用规则
- 统一走 `PromptCopyButton`，统一成功/失败反馈与降级（剪贴板不可用时展示文本供手动复制）。
- 复制为纯前端能力，不调用后端。

---

## 十三、错误处理规范

> 统一通过 `ErrorMessage` 组件呈现，读取 `ApiError.code/message/retryable`。文案为建议中文，可由设计 AI 微调，但语义不变。

| # | 错误场景 | 错误说明 | 用户提示文案 | 可执行操作 | 是否支持重试 | 是否保留用户输入 |
|---|---|---|---|---|---|---|
| 1 | API 请求失败 | 网络/5xx | 「请求失败，请检查网络后重试」 | 重试 / 返回 | 是 | 是 |
| 2 | AI 任务失败 | task=failed | 「AI 处理失败：{message}」 | 重试 / 修改输入后重试 / 取消 | 是 | 是 |
| 3 | 上传文件失败 | UPLOAD_FAILED/网络 | 「文件上传失败，请重试」 | 重试 / 重新选择文件 | 是 | 是（保留文件名/已粘贴文本） |
| 4 | 章节数量不足 | <3 章 | 「至少需要 3 章才能开始分析（当前 {n} 章）」 | 新增章节 / 上传 / 切分 | 否（需补足） | 是 |
| 5 | YAML 校验失败 | YAML_INVALID | 「YAML 校验未通过，发现 {errorCount} 个错误」 | 查看错误定位 / 一键修复 / 手动修改 | 是（修改后重校验） | 是 |
| 6 | Schema 文档加载失败 | SCHEMA_LOAD_FAILED | 「文档加载失败，请重试」 | 重试 | 是 | 不适用 |
| 7 | 导出失败 | EXPORT_FAILED/422 | 「导出失败：{原因}」/「需先通过校验」 | 重试 / 跳校验 | 是 | 是 |
| 8 | Prompt 复制失败 | 剪贴板权限 | 「复制失败，可手动选择文本复制」 | 展示可手动复制文本 | 是 | 是 |
| 9 | API Key 未配置 | LLM_SERVICE_UNAVAILABLE | 「AI 服务暂不可用（由服务端配置），请稍后重试或联系管理员」 | 重试 / 查看服务状态 | 是 | 是 |
| 10 | 模型返回无法解析 | MODEL_UNPARSEABLE | 「AI 返回结果异常，可重试生成」 | 重试 / 减少输入量后重试 | 是 | 是 |

补充规范：
- **错误不丢用户工作**：任何失败都不得清空用户已输入章节、已编辑 YAML、已修改的视觉设定。
- **错误码驱动 UI**：以 `error.code` 决定提示与操作，不仅依赖 HTTP 码。
- **不泄露密钥**：`LLM_SERVICE_UNAVAILABLE` 一律抽象为「服务不可用」，不展示任何网关地址或 Key。
- **重试节流**：自动轮询失败用指数退避；手动重试不节流但禁用重复点击。
- **乐观锁冲突(409)**：提示「内容已被更新」，提供刷新并合并/覆盖选择。

---

## 十四、空状态与占位状态

> 统一通过 `EmptyState` 组件呈现（title + description + 建议操作）。

| # | 空状态 | 出现场景 | 展示信息 | 建议操作按钮 |
|---|---|---|---|---|
| 1 | 没有项目 | P1 列表为空 | 「还没有项目，新建一个开始改编吧」 | `新建项目`、`查看示例` |
| 2 | 没有章节 | P3 章节为空 | 「尚未添加章节，请新增或上传小说（至少 3 章）」 | `新增章节`、`上传文件` |
| 3 | 尚未分析 | P4 未发起/无结果 | 「还没有分析结果，提交后 AI 将解析角色、关系、事件与场景」 | `开始分析` |
| 4 | 尚未生成剧本 | P5 无剧本 | 「确认分析结果后即可生成结构化剧本」 | `生成剧本`（前置满足时可用） |
| 5 | 尚未生成视觉设定 | P8 无 VisualBible | 「生成角色视觉设定，建立人物一致性基础」 | `生成视觉设定` |
| 6 | 尚未生成 Prompt | P9 无 Prompt | 「生成视觉设定后，可为场景与镜头生成配图 Prompt」 | `生成 Prompt`（前置满足时可用） |
| 7 | 没有校验错误 | P6 校验通过 | 「校验通过，未发现错误」 | `导出 YAML` |
| 8 | 没有示例项目 | P10 无示例 | 「暂无示例项目」 | `返回首页` |

补充：
- 空态与「前置未满足」区分：前置未满足时按钮置灰并附说明（如「请先确认分析结果」）。
- 加载中用骨架/占位，不要用空态误导用户以为无数据。

---

## 十五、前端验收标准（与 FRD 第六节一致，便于自查）

1. 页面 P1–P11 全部实现，每页具备初始/加载/成功/空/错误五态。
2. FRD 第四节五条流程（正常/返回修改/失败重试/loading/校验修复）在 UI 可走通。
3. 每个数据来源对应明确 API（见 `FRONTEND_API.md`），无凭空数据。
4. 表单校验完整：项目表单、章节 ≥3、视觉设定编辑、设置项均有可见反馈。
5. AI 任务全生命周期可视：发起/轮询/stage/progress/成功/失败/取消/恢复。
6. YAML 编辑（dirty）→ 保存 → 校验（自动/手动）→ 定位 → 一键修复 → 导出强制校验 闭环可用。
7. 人物视觉设定可展示、编辑、锁定/解锁，受锁字段只读，变更后给出下游过期提示。
8. Prompt：scene_cover 与 keyframes 可展示、中英切换、复制（单条/整场/一致性/Negative）、可重生成。
9. 错误类型与空状态全部实现，含文案、操作、是否重试、是否保留输入。
10. 不写死任何视觉风格（配色/字体/圆角/阴影/图标库/动效），样式层可替换。

---

## 十六、YAML Schema 完整字段级草案

> 本章是剧本 YAML 的字段级定义，作为三处统一依据：① SchemaDocViewer 展示内容来源 ② 后端/前端 YAML 校验依据 ③ 导出格式依据。`GET /api/schema/yaml` 应返回与本章一致的结构化数据。
> 表头含义：字段名 / 类型 / 必填 / 默认值 / 说明 / 校验规则 / 示例。每节附「设计原因」。

### Schema 顶层结构总览

```yaml
schema_version: "1.0.0"
metadata: { }
source: { }
adaptation: { }
characters: [ ]
relationships: [ ]
visual_bible: { }
acts: [ ]          # acts[] -> scenes[] -> action[]/dialogue[]/conflict + visual_prompts[]
quality_report: { }
validation: { }
```

顶层字段：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| schema_version | string | 是 | "1.0.0" | Schema 版本，用于兼容 | 语义化版本 | "1.0.0" |
| metadata | object | 是 | - | 元数据 | 见 metadata | - |
| source | object | 是 | - | 原作信息 | 见 source | - |
| adaptation | object | 是 | - | 改编设定 | 见 adaptation | - |
| characters | array | 是 | [] | 角色登记表（一致性根） | 至少 1 个；id 唯一 | - |
| relationships | array | 否 | [] | 人物关系 | from/to 必须存在 | - |
| visual_bible | object | 否 | - | 视觉设定（扩展） | 见 visual_bible | - |
| acts | array | 是 | [] | 幕 | 至少 1 幕 | - |
| quality_report | object | 否 | - | 质量报告 | 见 quality_report | - |
| validation | object | 否 | - | 校验快照 | 见 validation | - |

---

### 16.1 metadata（元数据）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| title | string | 是 | null | 剧本标题 | 非空，≤120 | "长安十二时辰（剧集版）" |
| subtitle | string | 否 | null | 副标题 | ≤120 | "靖安司风云" |
| language | enum | 是 | "zh" | 主语言 | zh/en/both | "zh" |
| genre | string[] | 否 | [] | 题材标签 | 每项 ≤20 | ["悬疑","历史"] |
| logline | string | 否 | null | 一句话故事 | ≤200 | "十二时辰内拯救长安" |
| created_by | string | 否 | null | 创建者 | - | "Novel2Script" |
| schema_version | string | 是 | "1.0.0" | 同顶层版本 | 与顶层一致 | "1.0.0" |

**设计原因**：metadata 承载剧本身份信息，用于检索、导出文件命名、版本兼容判断。`language` 决定 Prompt 与导出默认语言，独立于全局以支持多语项目。

---

### 16.2 source（原作信息）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| title | string | 是 | null | 原作名 | 非空 | "长安十二时辰" |
| author | string | 否 | null | 作者 | - | "[author]" |
| chapter_count | integer | 是 | 0 | 纳入章节数 | ≥3 | 8 |
| total_word_count | integer | 否 | null | 总字数 | ≥0 | 52000 |

**设计原因**：留存改编来源，满足「至少 3 章」的基础要求并可被校验（`chapter_count ≥ 3`）。便于追溯剧本与原文的对应关系。

---

### 16.3 adaptation（改编设定）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| type | enum | 是 | null | 改编目标 | movie/series/short_drama/stage | "series" |
| target_episodes | integer | 否 | null | 目标集数 | ≥1（series 建议填） | 12 |
| target_duration_min | integer | 否 | null | 时长(分) | ≥1 | 45 |
| tone | string | 否 | null | 语气风格 | ≤60 | "悬疑/历史" |
| structure | enum | 否 | "three_act" | 结构 | three_act/multi_episode/custom | "multi_episode" |
| notes | string | 否 | null | 备注 | ≤500 | "强节奏" |

**设计原因**：改编目标决定结构与篇幅，影响 acts/scenes 的组织方式与生成策略；分离 source 与 adaptation，使「原作事实」与「改编决策」清晰可辨。

---

### 16.4 characters（角色登记表，一致性根）

数组元素字段：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 角色唯一 ID | 符合 `char_{slug}`，全局唯一 | "char_lyq" |
| name | string | 是 | - | 角色名 | 非空 | "李必" |
| aliases | string[] | 否 | [] | 别名 | - | ["少卿"] |
| role | enum | 否 | "supporting" | 定位 | protagonist/antagonist/supporting/minor | "protagonist" |
| description | string | 否 | null | 角色简述 | ≤500 | "靖安司司丞" |
| first_appear_chapter | integer | 否 | null | 首次出场章 | ≥1 | 1 |

**设计原因**：characters 是「单一事实来源」，所有对白 speaker、场景出场、视觉设定、Prompt 引用都通过 `id` 指向这里，从根上保证人物一致性。`id` 与 `name` 分离，避免改名导致引用断裂。

---

### 16.5 relationships（人物关系）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 关系 ID | `rel_{n}` 唯一 | "rel_1" |
| from | string | 是 | - | 起点角色 id | 必须存在于 characters | "char_lyq" |
| to | string | 是 | - | 终点角色 id | 必须存在于 characters | "char_zx" |
| type | string | 是 | - | 关系类型 | 非空 | "盟友" |
| description | string | 否 | null | 关系描述 | ≤300 | "亦敌亦友" |
| bidirectional | boolean | 否 | true | 是否双向 | - | true |

**设计原因**：以 id 引用而非名字，保证关系图与角色表强一致；`bidirectional` 减少冗余条目。

---

### 16.6 visual_bible（视觉设定，扩展核心）

结构：`global_style{}`、`characters[]`、`locations[]`。

#### 16.6.1 visual_bible.global_style

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| art_style | string | 否 | null | 整体画风 | ≤60 | "写实" |
| era | string | 否 | null | 时代/世界观 | ≤60 | "唐代长安" |
| palette | string | 否 | null | 色彩倾向(文字) | ≤60 | "暖金与青灰" |
| rendering | string | 否 | null | 质感/光影 | ≤60 | "电影级光影" |
| prompt_zh | string | 是 | "" | 全局中文 Prompt | 非空 | "唐代写实风..." |
| prompt_en | string | 是 | "" | 全局英文 Prompt | 非空 | "Realistic Tang..." |
| negative_prompt | string | 是 | "" | 全局反向 Prompt | 非空 | "现代元素, 水印" |

#### 16.6.2 visual_bible.characters[]（CharacterDesign）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 设定 ID | `cd_{slug}` 唯一 | "cd_lyq" |
| character_id | string | 是 | - | 绑定角色 id | 必须存在于 characters | "char_lyq" |
| name | string | 是 | - | 角色名(冗余) | 与 characters 一致 | "李必" |
| locked | boolean | 是 | false | 是否锁定 | - | true |
| locked_fields | string[] | 否 | [] | 锁定字段范围 | 子集校验 | ["appearance"] |
| appearance | object | 是 | - | 外貌字段 | 见下 | - |
| appearance.age | string | 否 | null | 年龄 | - | "约25" |
| appearance.gender | string | 否 | null | 性别 | - | "男" |
| appearance.hair | string | 否 | null | 发型发色 | - | "玄色束冠" |
| appearance.eyes | string | 否 | null | 眼睛 | - | "深褐" |
| appearance.build | string | 否 | null | 体型 | - | "清瘦" |
| appearance.outfit | string | 否 | null | 服饰 | - | "道袍玄衣" |
| appearance.distinctive_features | string[] | 否 | [] | 辨识特征 | - | ["道家发冠","玉簪"] |
| visual_anchor | string[] | 是 | [] | 视觉锚点(稳定特征) | 至少 1 项 | ["black topknot","jade hairpin"] |
| consistency_prompt | string | 是 | "" | 一致性 Prompt | 非空，含 character_id | "char_lyq \| lean Taoist..." |
| negative_prompt | string | 是 | "" | 角色反向 Prompt | 非空 | "modern clothes" |
| prompt_zh | string | 是 | "" | 中文 Prompt | 非空 | "李必：约25岁..." |
| prompt_en | string | 是 | "" | 英文 Prompt | 非空 | "Li Bi: lean man..." |
| variants | array | 否 | [] | 变体(换装/受伤/年龄) | 见下 | - |
| variants[].id | string | 是 | - | 变体 ID | `var_{slug}` | "var_injured" |
| variants[].label | string | 是 | - | 变体名 | 非空 | "受伤" |
| variants[].override_prompt | string | 是 | - | 覆盖描述 | 非空 | "blood on robe" |
| variants[].negative_override | string | 否 | null | 反向覆盖 | - | "clean robe" |
| variants[].scope | enum | 是 | "scene" | 作用域 | scene/act/global | "scene" |

#### 16.6.3 visual_bible.locations[]（LocationDesign）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 地点 ID | `loc_{slug}` 唯一 | "loc_jingansi" |
| name | string | 是 | - | 地点名 | 非空 | "靖安司" |
| description | string | 否 | null | 描述 | ≤300 | "唐代官署" |
| prompt_zh | string | 是 | "" | 中文 Prompt | 非空 | "唐代官署木构..." |
| prompt_en | string | 是 | "" | 英文 Prompt | 非空 | "Tang office..." |
| negative_prompt | string | 是 | "" | 反向 Prompt | 非空 | "现代建筑" |

**设计原因（visual_bible）**：将「人物/地点/全局风格」的视觉描述从剧本正文中抽离，集中为视觉设定，是人物一致性的工程化核心。`visual_anchor`（稳定特征）+ `consistency_prompt`（可复用串）+ `locked`（防漂移）+ `negative_prompt`（排除偏差）+ `character_id` 绑定，共同保证同一角色跨场景外貌一致。`variants` 在不破坏锚点的前提下表达换装/受伤/年龄等合理变化。

---

### 16.7 acts（幕）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 幕 ID | `act_{n}` 唯一 | "act_1" |
| index | integer | 是 | - | 序号 | ≥1，连续 | 1 |
| title | string | 是 | - | 幕标题 | 非空 | "上元危机" |
| summary | string | 否 | null | 幕概要 | ≤300 | "..." |
| scenes | array | 是 | [] | 场景 | 至少 1 场 | - |

**设计原因**：acts 提供顶层叙事结构（与 adaptation.structure 对应），便于电影三幕或剧集分集组织。

---

### 16.8 scenes（场景）

scenes 为 acts[].scenes[] 的元素：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 场景 ID | `scn_{act}_{index}` 唯一 | "scn_1_1" |
| index | integer | 是 | - | 幕内序号 | ≥1 | 1 |
| title | string | 是 | - | 场景标题 | 非空 | "靖安司议事" |
| location_id | string | 否 | null | 地点引用 | 存在于 visual_bible.locations | "loc_jingansi" |
| location_name | string | 否 | null | 地点名(无设定时) | - | "靖安司" |
| int_ext | enum | 否 | null | 内/外景 | INT/EXT | "INT" |
| time_of_day | string | 否 | null | 时间 | - | "日" |
| present_characters | string[] | 是 | [] | 出场角色 id | 每项存在于 characters | ["char_lyq","char_zx"] |
| source_chapter | integer | 否 | null | 来源章 | ≥1 | 1 |
| action | array | 是 | [] | 动作行 | 见 16.9 | - |
| dialogue | array | 是 | [] | 对白 | 见 16.10 | - |
| conflict | string/object | 否 | null | 场景冲突 | 见 16.11 | - |
| visual_prompts | object | 否 | - | 场景配图 Prompt | 见 16.12 | - |

**设计原因**：scene 是改编的最小叙事单元，聚合地点、出场、动作、对白、冲突与配图 Prompt。`location_id` 与 `present_characters` 用 id 引用，确保与 visual_bible/characters 强一致，这也是 visual_prompts 自动注入一致性描述的基础。

---

### 16.9 action（动作行）

action 为 scenes[].action[] 元素：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 动作 ID | `act_line_{n}` 唯一(场景内) | "al_1" |
| order | integer | 是 | - | 顺序 | ≥1 | 1 |
| text | string | 是 | - | 动作描述 | 非空 | "李必步入大堂" |
| involved_characters | string[] | 否 | [] | 涉及角色 id | 存在于 characters | ["char_lyq"] |

**设计原因**：动作行与对白分离，符合剧本格式（动作=叙述，对白=台词），便于按序混合渲染与导出。

---

### 16.10 dialogue（对白）

dialogue 为 scenes[].dialogue[] 元素：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | 对白 ID | `dlg_{n}` 唯一(场景内) | "dlg_1" |
| order | integer | 是 | - | 顺序 | ≥1 | 1 |
| speaker_id | string | 是 | - | 说话人 id | **必须存在于 characters**（否则 SPEAKER_NOT_FOUND） | "char_lyq" |
| speaker_name | string | 否 | null | 说话人名(冗余) | 须与 speaker_id 对应名一致（否则 CHARACTER_NAME_MISMATCH 警告） | "李必" |
| text | string | 是 | - | 台词 | 非空 | "传我命令。" |
| subtext | string | 否 | null | 潜台词 | - | "试探" |
| emotion | string | 否 | null | 情绪 | - | "冷静" |
| parenthetical | string | 否 | null | 表演提示 | - | "(低声)" |

**设计原因**：`speaker_id` 强约束指向 characters，是对白与角色一致性的关键校验点；`speaker_name` 仅冗余展示，名称不一致降为警告以兼容人工编辑。

---

### 16.11 conflict（场景冲突）

可为字符串（简写）或对象（结构化）：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| summary | string | 是 | - | 冲突摘要 | 非空 | "时间紧迫下的信任危机" |
| type | enum | 否 | null | 冲突类型 | internal/interpersonal/external | "interpersonal" |
| stakes | string | 否 | null | 利害 | ≤200 | "长安存亡" |
| involved_characters | string[] | 否 | [] | 涉及角色 id | 存在于 characters | ["char_lyq","char_zx"] |

**设计原因**：冲突是场景的戏剧驱动力，结构化后可用于质量报告（节奏/张力）评估，同时允许字符串简写降低生成门槛。

---

### 16.12 visual_prompts（场景配图 Prompt，扩展核心）

scenes[].visual_prompts 结构：`scene_cover{}` + `keyframes[]` + 引用关系。

顶层：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| referenced_characters | string[] | 是 | [] | 引用角色 id | **每项存在于 visual_bible.characters[].character_id**（否则 REF_NOT_FOUND） | ["char_lyq"] |
| referenced_locations | string[] | 否 | [] | 引用地点 id | 存在于 visual_bible.locations | ["loc_jingansi"] |
| stale | boolean | 否 | false | 是否过期 | 上游变更置 true | false |
| generated_at | string | 否 | null | 生成时间 | ISO8601 | "2026-06-05T08:25:00Z" |
| scene_cover | object | 是 | - | 封面 Prompt 单元 | 见 PromptUnit | - |
| keyframes | array | 是 | [] | 关键镜头 | 见 PromptUnit + order | - |

PromptUnit（scene_cover 与 keyframes[] 共用，keyframes 额外含 order/applied_variants）：

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| id | string | 是 | - | Prompt ID | 唯一(`vp_cover_*`/`kf_*`) | "kf_scn_1_1_1" |
| type | enum | 是 | - | 类型 | scene_cover/keyframe | "keyframe" |
| order | integer | keyframe必填 | - | 镜头顺序 | ≥1 | 1 |
| title | string | 否 | null | 镜头标题 | ≤60 | "李必登场" |
| prompt_zh | string | 是 | "" | 中文 Prompt | 非空 | "李必步入大堂...（含一致性）" |
| prompt_en | string | 是 | "" | 英文 Prompt | 非空 | "Li Bi enters..." |
| negative_prompt | string | 是 | "" | 反向 Prompt | 非空 | "modern clothes, blur" |
| consistency_prompt_refs | string[] | 否 | [] | 引用的角色一致性 | 子集于 referenced_characters | ["char_lyq"] |
| referenced_characters | string[] | 否 | [] | 本单元引用角色 | 存在于 visual_bible | ["char_lyq"] |
| applied_variants | string[] | keyframe可选 | [] | 应用的变体 id | 存在于对应角色 variants | ["var_injured"] |
| parameters | object | 否 | {} | 通用扩展参数 | 自由(如 aspect_ratio)，不绑定具体工具 | {"aspect_ratio":"16:9"} |

**设计原因（visual_prompts）**：把配图 Prompt 内联在 scene 下，使「剧本结构」与「配图产物」一体化，便于按场景导出与维护。`referenced_characters` 强制指向 visual_bible，是人物一致性的引用校验点；生成时将对应 `consistency_prompt` 合并进 `prompt_zh/en`，并在 `consistency_prompt_refs` 记录来源，便于追溯与过期重生成。`parameters` 作为通用扩展位（如比例），保持工具中立，不写死 Midjourney/SD 语法。

---

### 16.13 quality_report（质量报告）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| score | integer | 否 | null | 综合评分 | 0~100 | 86 |
| issues | array | 否 | [] | 问题列表 | 见下 | - |
| issues[].type | enum | 是 | - | 类型 | pacing/consistency/dialogue/structure/other | "pacing" |
| issues[].severity | enum | 是 | - | 级别 | error/warning/info | "warning" |
| issues[].message | string | 是 | - | 描述 | 非空 | "第3幕节奏偏慢" |
| issues[].location | string | 否 | null | 定位 | act/scene 引用 | "act_3" |
| stats | object | 否 | - | 统计 | - | - |
| stats.act_count | integer | 否 | 0 | 幕数 | ≥0 | 3 |
| stats.scene_count | integer | 否 | 0 | 场数 | ≥0 | 24 |
| stats.dialogue_count | integer | 否 | 0 | 对白数 | ≥0 | 310 |

**设计原因**：为用户提供改编质量反馈与可定位的改进建议，支撑「确认/重新生成」决策；与前端 QualityReportPanel 直接对应。

---

### 16.14 validation（校验快照）

| 字段 | 类型 | 必填 | 默认 | 说明 | 校验规则 | 示例 |
|---|---|---|---|---|---|---|
| valid | boolean | 是 | false | 是否通过 | - | false |
| validated_at | string | 否 | null | 校验时间 | ISO8601 | "2026-06-05T08:30:00Z" |
| issues | array | 否 | [] | 问题列表 | 见下 | - |
| issues[].code | string | 是 | - | 错误码 | 见错误码表 | "SPEAKER_NOT_FOUND" |
| issues[].severity | enum | 是 | - | 级别 | error/warning/info | "error" |
| issues[].path | string | 否 | null | JSON path | - | "acts[0].scenes[0].dialogue[0].speaker_id" |
| issues[].line | integer | 否 | null | YAML 行 | ≥1 | 142 |
| issues[].column | integer | 否 | null | YAML 列 | ≥1 | 5 |
| issues[].message | string | 是 | - | 描述 | 非空 | "speaker char_x 不存在" |
| issues[].suggestion | string | 否 | null | 修复建议 | - | "改为已登记角色 id" |

**设计原因**：将校验结果作为可序列化快照随剧本保存，便于前端复现错误定位、导出前判断、以及一键修复前后对比。

---

### 16.15 ID 命名规范

| 实体 | 规则 | 示例 |
|---|---|---|
| 角色 | `char_{slug}` | char_lyq |
| 关系 | `rel_{n}` | rel_1 |
| 角色设定 | `cd_{slug}`（slug 同角色） | cd_lyq |
| 角色变体 | `var_{slug}` | var_injured |
| 地点 | `loc_{slug}` | loc_jingansi |
| 幕 | `act_{n}` | act_1 |
| 场景 | `scn_{actIndex}_{sceneIndex}` | scn_1_1 |
| 动作行 | `al_{n}`（场景内唯一） | al_1 |
| 对白 | `dlg_{n}`（场景内唯一） | dlg_1 |
| 场景封面 Prompt | `vp_cover_{sceneId}` | vp_cover_scn_1_1 |
| 关键镜头 Prompt | `kf_{sceneId}_{order}` | kf_scn_1_1_1 |

- slug 用小写字母/数字/下划线，源自角色名拼音或英文，保证可读且稳定。
- id 一经生成应稳定，改名只改 `name` 不改 `id`，防止引用断裂。

### 16.16 人物一致性规范（Schema 层约束）

1. 所有角色引用（dialogue.speaker_id、scene.present_characters、relationships.from/to、visual_prompts.referenced_characters、consistency_prompt_refs、action.involved_characters）必须指向存在的 `characters[].id`。
2. `visual_bible.characters[].character_id` 必须存在于 `characters[].id`（一对一绑定）。
3. `visual_bible.characters[].visual_anchor` 至少 1 项，作为跨场景不变特征。
4. 生成 `visual_prompts` 时，对每个 `referenced_characters`，须将其 `consistency_prompt` 注入 `prompt_zh/prompt_en`，并登记到 `consistency_prompt_refs`。
5. `locked=true` 的角色，其受锁字段在重新生成（`preserve_locked=true`）时不被覆盖。
6. 应用 `variants` 时不得移除 `visual_anchor` 中的不变特征，仅追加/覆盖变化部分；并在 keyframe 标注 `applied_variants`。
7. 角色设定变更后，引用其的场景 `visual_prompts.stale` 应置 true，提示重新生成。

### 16.17 visual_bible 与 scene.visual_prompts 的引用关系

```
characters[].id ────────────────┐ (角色事实源)
        ▲                        │
        │ character_id 绑定       │ referenced / speaker_id / present_characters
visual_bible.characters[]        │
  ├─ visual_anchor               ▼
  ├─ consistency_prompt ──注入──► scene.visual_prompts.scene_cover.prompt_zh/en
  ├─ negative_prompt   ──注入──► scene.visual_prompts.keyframes[].negative_prompt
  └─ variants ─────────应用────► keyframes[].applied_variants
visual_bible.locations[].id ──► scene.location_id / referenced_locations
```

- 引用方向单一：scene.visual_prompts 引用 visual_bible（不反向），visual_bible 引用 characters（不反向），形成清晰的「事实源 → 视觉设定 → 配图 Prompt」链路。
- 任一环节引用缺失即校验报错（REF_NOT_FOUND / SPEAKER_NOT_FOUND），保证人物一致性可被机器验证。

---

### 16.18 完整示例 YAML（节选，供 SchemaDocViewer 展示）

```yaml
schema_version: "1.0.0"
metadata:
  title: "长安十二时辰（剧集版）"
  language: "zh"
  genre: ["悬疑", "历史"]
  logline: "十二时辰内拯救长安"
  schema_version: "1.0.0"
source:
  title: "长安十二时辰"
  author: "[author]"
  chapter_count: 8
  total_word_count: 52000
adaptation:
  type: "series"
  target_episodes: 12
  target_duration_min: 45
  tone: "悬疑/历史"
  structure: "multi_episode"
characters:
  - id: "char_lyq"
    name: "李必"
    aliases: ["少卿"]
    role: "protagonist"
    first_appear_chapter: 1
  - id: "char_zx"
    name: "张小敬"
    role: "protagonist"
relationships:
  - id: "rel_1"
    from: "char_lyq"
    to: "char_zx"
    type: "盟友"
    bidirectional: true
visual_bible:
  global_style:
    art_style: "写实"
    era: "唐代长安"
    palette: "暖金与青灰"
    prompt_zh: "唐代写实风，电影级光影"
    prompt_en: "Realistic Tang dynasty, cinematic lighting"
    negative_prompt: "现代元素, 文字水印, 低分辨率"
  characters:
    - id: "cd_lyq"
      character_id: "char_lyq"
      name: "李必"
      locked: true
      locked_fields: ["appearance", "visual_anchor"]
      appearance:
        age: "约25"
        gender: "男"
        hair: "玄色长发束冠"
        eyes: "深褐"
        build: "清瘦"
        outfit: "道袍玄衣"
        distinctive_features: ["道家发冠", "玉质簪"]
      visual_anchor: ["young Taoist official", "black topknot with jade hairpin", "lean build", "dark robe"]
      consistency_prompt: "char_lyq | 25yo lean male Taoist official, black topknot, jade hairpin, dark robe, calm sharp eyes"
      negative_prompt: "modern clothes, beard, overweight, blonde hair"
      prompt_zh: "李必：约25岁清瘦男子，道家发冠，玄色道袍"
      prompt_en: "Li Bi: lean man around 25, Taoist hair crown, dark robe"
      variants:
        - id: "var_injured"
          label: "受伤"
          override_prompt: "blood stain on robe, bandage on left arm"
          scope: "scene"
  locations:
    - id: "loc_jingansi"
      name: "靖安司"
      description: "唐代情报机构官署"
      prompt_zh: "靖安司：唐代官署，木构建筑"
      prompt_en: "Jing'an Si: Tang government office, wooden architecture"
      negative_prompt: "现代建筑, 玻璃幕墙"
acts:
  - id: "act_1"
    index: 1
    title: "上元危机"
    scenes:
      - id: "scn_1_1"
        index: 1
        title: "靖安司议事"
        location_id: "loc_jingansi"
        int_ext: "INT"
        time_of_day: "日"
        present_characters: ["char_lyq", "char_zx"]
        source_chapter: 1
        action:
          - id: "al_1"
            order: 1
            text: "李必步入大堂，神色凝重"
            involved_characters: ["char_lyq"]
        dialogue:
          - id: "dlg_1"
            order: 1
            speaker_id: "char_lyq"
            speaker_name: "李必"
            text: "传我命令，全城戒严。"
            emotion: "冷静"
        conflict:
          summary: "时间紧迫下的信任危机"
          type: "interpersonal"
          stakes: "长安存亡"
          involved_characters: ["char_lyq", "char_zx"]
        visual_prompts:
          referenced_characters: ["char_lyq", "char_zx"]
          referenced_locations: ["loc_jingansi"]
          stale: false
          scene_cover:
            id: "vp_cover_scn_1_1"
            type: "scene_cover"
            prompt_zh: "靖安司大堂内，李必与张小敬对峙，char_lyq 一致性：玄色道袍束冠..."
            prompt_en: "Inside Jing'an Si hall, Li Bi confronts Zhang Xiaojing, char_lyq consistency: dark robe topknot..."
            negative_prompt: "modern items, text watermark"
            consistency_prompt_refs: ["char_lyq", "char_zx"]
            referenced_characters: ["char_lyq", "char_zx"]
            parameters:
              aspect_ratio: "16:9"
          keyframes:
            - id: "kf_scn_1_1_1"
              type: "keyframe"
              order: 1
              title: "李必登场"
              prompt_zh: "李必步入大堂，char_lyq 一致性：玄色束冠、玉簪、清瘦"
              prompt_en: "Li Bi enters the hall, char_lyq consistency: topknot, jade hairpin, lean"
              negative_prompt: "modern clothes, blur"
              referenced_characters: ["char_lyq"]
              applied_variants: []
              parameters:
                aspect_ratio: "16:9"
quality_report:
  score: 86
  issues:
    - type: "pacing"
      severity: "warning"
      message: "第3幕节奏偏慢"
      location: "act_3"
  stats:
    act_count: 3
    scene_count: 24
    dialogue_count: 310
validation:
  valid: true
  validated_at: "2026-06-05T08:30:00Z"
  issues: []
```

---

> 文档结束。三份文档（FRD / FRONTEND_API / FRONTEND_SPEC）共同构成完整交付物，供前端设计与实现 AI 直接据此推进，且不含任何视觉风格限定。
```

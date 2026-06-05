# Novel2Script AI 小说转剧本工具 — 前端 API 文档

> 文档编号：②/③
> 配套：`docs/FRD.md`（功能需求）、`docs/FRONTEND_SPEC.md`（页面/组件/数据模型/Schema）

---

## 0. 通用约定

### 0.1 基础信息

- **协议**：REST over HTTPS（开发期可 HTTP）。
- **Base 路径**：`/api`（前端通过环境变量配置网关地址，前端不持有任何 LLM API Key）。
- **请求/响应体**：`application/json`（导出类接口返回文件流，见对应小节）。
- **字符编码**：UTF-8。
- **时间格式**：ISO 8601 字符串（如 `2026-06-05T08:30:00Z`）。
- **ID 规范**：见 `FRONTEND_SPEC.md` Schema 章节「ID 命名规范」。

### 0.2 统一响应信封

所有 JSON 接口返回统一信封 `ApiResponse<T>`：

```json
{
  "success": true,
  "data": { },
  "error": null,
  "requestId": "req_01HẊ...",
  "timestamp": "2026-06-05T08:30:00Z"
}
```

失败时：

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "CHAPTER_COUNT_INSUFFICIENT",
    "message": "有效章节数不足 3 章",
    "details": { "current": 2, "required": 3 },
    "retryable": false
  },
  "requestId": "req_01HẊ...",
  "timestamp": "2026-06-05T08:30:00Z"
}
```

> 前端应始终读取 `success` 与 `error.code` 来驱动 UI，而非仅依赖 HTTP 状态码。

### 0.3 错误码（前端需识别）

| code | 含义 | retryable | 关联错误状态（FRONTEND_SPEC 第13章） |
|---|---|---|---|
| `VALIDATION_ERROR` | 请求参数校验失败 | false | 表单校验 |
| `PROJECT_NOT_FOUND` | 项目不存在 | false | API 失败 |
| `CHAPTER_COUNT_INSUFFICIENT` | 章节不足 3 | false | 章节数量不足 |
| `UPLOAD_FAILED` | 上传失败 | true | 上传文件失败 |
| `FILE_TOO_LARGE` | 文件过大 | false | 上传文件失败 |
| `UNSUPPORTED_ENCODING` | 编码不支持 | false | 上传文件失败 |
| `PARSE_FAILED` | 章节解析失败 | true | API 失败 |
| `TASK_FAILED` | AI 任务失败 | true | AI 任务失败 |
| `MODEL_UNPARSEABLE` | 模型返回无法解析 | true | 模型返回不可解析 |
| `YAML_INVALID` | YAML 校验未通过 | false | YAML 校验失败 |
| `REPAIR_FAILED` | 一键修复失败 | true | YAML 校验失败 |
| `SCHEMA_LOAD_FAILED` | Schema 加载失败 | true | Schema 文档加载失败 |
| `EXPORT_FAILED` | 导出失败 | true | 导出失败 |
| `PRECONDITION_FAILED` | 前置条件未满足（如分析未确认） | false | 流程阻断提示 |
| `CONFLICT` | 并发冲突（版本不一致） | false | API 失败 |
| `LLM_SERVICE_UNAVAILABLE` | 后端模型/网关不可用（含 Key 未配置） | true | API Key 未配置/服务不可用 |
| `RATE_LIMITED` | 触发限流 | true | API 失败 |
| `INTERNAL_ERROR` | 服务端内部错误 | true | API 失败 |

> 注：`LLM_SERVICE_UNAVAILABLE` 涵盖「后端 .env 未配置 Key / 网关 172.16.x 内网不可达 / 模型超时」等服务端问题。前端 **不** 提供填写 Key 的入口，仅提示并允许重试。

### 0.4 HTTP 状态码约定

| 状态码 | 场景 |
|---|---|
| 200 | 读取/更新成功 |
| 201 | 资源创建成功 |
| 202 | 异步任务已接受（返回 taskId） |
| 204 | 删除成功（无响应体） |
| 400 | 参数/校验错误 |
| 404 | 资源不存在 |
| 409 | 并发冲突 / 前置条件未满足 |
| 413 | 文件过大 |
| 422 | YAML/Schema 校验未通过 |
| 429 | 限流 |
| 500 | 内部错误 |
| 503 | 模型/网关不可用 |

### 0.5 分页与排序（列表接口）

Query 参数：`page`（默认 1）、`pageSize`（默认 20）、`sort`（如 `updatedAt:desc`）、`q`（搜索关键字）。
列表响应 `data` 形如：

```json
{ "items": [ ], "page": 1, "pageSize": 20, "total": 42 }
```

### 0.6 异步任务总览

可能异步的发起接口返回 `202 + { taskId, status:"pending" }`。前端轮询 `GET /api/tasks/{taskId}`，`succeeded` 后调用资源 GET 接口取结果。详见第九节。

---

## 1. 项目管理

### 1.1 POST /api/projects — 创建项目

- **用途**：新建改编项目。
- **方法/URL**：`POST /api/projects`
- **Path 参数**：无
- **Query 参数**：无
- **Request Body**：

```json
{
  "name": "示例：《长安十二时辰》改编",
  "sourceTitle": "长安十二时辰",
  "adaptationType": "series",
  "targetEpisodes": 12,
  "targetDurationMin": 45,
  "tone": "悬疑/历史",
  "note": "偏写实，强节奏",
  "settings": {
    "defaultLanguage": "zh",
    "promptBilingual": true,
    "autoValidateYaml": true
  }
}
```

- **Response Body（201）**：

```json
{
  "success": true,
  "data": {
    "id": "proj_01HX...",
    "name": "示例：《长安十二时辰》改编",
    "sourceTitle": "长安十二时辰",
    "adaptationType": "series",
    "targetEpisodes": 12,
    "targetDurationMin": 45,
    "tone": "悬疑/历史",
    "note": "偏写实，强节奏",
    "stage": "draft",
    "settings": { "defaultLanguage": "zh", "promptBilingual": true, "autoValidateYaml": true },
    "chapterCount": 0,
    "activeTasks": [],
    "createdAt": "2026-06-05T08:00:00Z",
    "updatedAt": "2026-06-05T08:00:00Z"
  }
}
```

- **成功码**：201 | **错误码**：400(`VALIDATION_ERROR`)
- **调用时机**：项目创建页提交。
- **loading**：提交按钮 loading + 禁用。
- **error**：表单内联错误（字段级）+ 顶部 ErrorMessage。

### 1.2 GET /api/projects — 项目列表

- **用途**：首页/项目页展示历史项目。
- **方法/URL**：`GET /api/projects`
- **Query 参数**：`page`、`pageSize`、`sort`、`q`、`includeExamples`(bool，是否包含示例项目)
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "proj_01HX...",
        "name": "示例：《长安十二时辰》改编",
        "adaptationType": "series",
        "stage": "script_ready",
        "stageProgress": 85,
        "chapterCount": 8,
        "isExample": false,
        "coverImage": null,
        "activeTaskStatus": null,
        "updatedAt": "2026-06-05T08:20:00Z"
      }
    ],
    "page": 1, "pageSize": 20, "total": 1
  }
}
```

- **成功码**：200 | **错误码**：500
- **调用时机**：进入首页/项目页、搜索、翻页。
- **loading**：列表骨架。 **error**：列表区 ErrorMessage + 重试。 **空**：EmptyState「没有项目」。

### 1.3 GET /api/projects/{projectId} — 项目详情

- **用途**：进入工作台时获取项目全量上下文与活动任务（用于恢复）。
- **Path**：`projectId`
- **Query**：`include`（逗号分隔，可选：`analysis,script,visualBible,visualPrompts`，控制是否内联返回大对象）
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "id": "proj_01HX...",
    "name": "示例：《长安十二时辰》改编",
    "stage": "visual_prompts_ready",
    "settings": { "defaultLanguage": "zh", "promptBilingual": true, "autoValidateYaml": true },
    "chapterCount": 8,
    "stageProgress": 42,
    "coverImage": null,
    "flags": {      "analysisConfirmed": true,
      "scriptGenerated": true,
      "yamlValid": true,
      "visualBibleGenerated": true,
      "visualPromptsStale": false
    },
    "activeTasks": [
      { "id": "task_01HY...", "type": "visual_prompts_generate", "status": "running", "progress": 42, "stage": "scene_cover" }
    ],
    "createdAt": "2026-06-05T08:00:00Z",
    "updatedAt": "2026-06-05T08:20:00Z"
  }
}
```

- **成功码**：200 | **错误码**：404(`PROJECT_NOT_FOUND`)
- **调用时机**：打开/刷新工作台。 **恢复逻辑**：若 `activeTasks` 非空，前端立即对每个 task 启动轮询。

### 1.4 PUT /api/projects/{projectId} — 更新项目

- **用途**：编辑项目基础信息/设置。
- **Request Body**：与创建 body 相同（部分字段，支持 `version` 乐观锁）。

```json
{ "name": "改名后的项目", "tone": "悬疑", "settings": { "autoValidateYaml": false }, "version": 3 }
```

- **Response（200）**：返回更新后的 `Project`。
- **成功码**：200 | **错误码**：400, 404, 409(`CONFLICT`)
- **调用时机**：ProjectHeader 编辑保存。 **error**：409 时提示「项目已被更新，请刷新」。

### 1.5 DELETE /api/projects/{projectId} — 删除项目

- **方法/URL**：`DELETE /api/projects/{projectId}`
- **Response**：204（无体）
- **成功码**：204 | **错误码**：404, 409
- **调用时机**：列表/详情删除（需 ConfirmDialog 二次确认）。
- **交互**：成功后从列表移除并 toast；失败保留并提示。

---

## 2. 章节与小说输入

### 2.1 POST /api/projects/{projectId}/chapters — 新增章节

- **Request Body**：

```json
{ "title": "第一章 长安日出", "content": "正文...", "order": 1 }
```

- **Response（201）**：

```json
{
  "success": true,
  "data": {
    "id": "ch_01HX...",
    "projectId": "proj_01HX...",
    "title": "第一章 长安日出",
    "order": 1,
    "wordCount": 3200,
    "content": "正文...",
    "createdAt": "2026-06-05T08:05:00Z",
    "updatedAt": "2026-06-05T08:05:00Z"
  }
}
```

- **成功码**：201 | **错误码**：400, 404
- **调用时机**：章节编辑器新增/保存。 **loading**：保存按钮。 **error**：内联。

### 2.2 PUT /api/projects/{projectId}/chapters/{chapterId} — 更新章节

- **Request Body**：`{ "title": "...", "content": "...", "order": 2 }`
- **Response（200）**：更新后的 `Chapter`（含重算 `wordCount`）。
- **成功码**：200 | **错误码**：400, 404
- **副作用提示**：若项目已有分析/剧本，响应可在 `data.downstreamStale=true` 提示下游过期（前端展示「需重新分析」徽标）。

### 2.3 DELETE /api/projects/{projectId}/chapters/{chapterId} — 删除章节

- **Response**：204
- **错误码**：404
- **交互**：删除后重排 order；若删除导致 `chapterCount < 3`，前端在提交分析处显示阻断提示。

### 2.4 POST /api/projects/{projectId}/chapters/parse — 章节解析（切分）

- **用途**：把一整段长文本切分为多个章节（不落库，返回候选）。
- **Request Body**：

```json
{
  "rawText": "整篇小说文本...",
  "strategy": "auto",
  "hints": { "headingPattern": "^第[0-9一二三四五六七八九十百]+[章回节]" }
}
```

- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "chapters": [
      { "tempId": "tmp_1", "title": "第一章 ...", "order": 1, "wordCount": 3200, "preview": "前 120 字..." },
      { "tempId": "tmp_2", "title": "第二章 ...", "order": 2, "wordCount": 2900, "preview": "..." },
      { "tempId": "tmp_3", "title": "第三章 ...", "order": 3, "wordCount": 3100, "preview": "..." }
    ],
    "detectedCount": 3
  }
}
```

- **成功码**：200 | **错误码**：400, `PARSE_FAILED`
- **调用时机**：上传后或粘贴长文后点击「自动切分」。 **后续**：用户确认后逐章调用 2.1 落库，或后端提供批量确认（见 2.5 `commit`）。
- **空/异常**：`detectedCount < 3` → 前端提示「未能切分出 3 章，请手动调整边界」。

### 2.5 POST /api/projects/{projectId}/upload-text — 上传文本文件

- **用途**：上传 .txt/.md，可选自动解析。
- **请求**：`multipart/form-data`，字段 `file`，可选 `autoParse=true`、`strategy`。
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "fileName": "novel.txt",
    "encoding": "UTF-8",
    "totalWordCount": 52000,
    "rawTextRef": "blob_01HX...",
    "parsed": {
      "chapters": [ { "tempId": "tmp_1", "title": "第一章", "order": 1, "wordCount": 3200, "preview": "..." } ],
      "detectedCount": 9
    }
  }
}
```

- **成功码**：200 | **错误码**：`UPLOAD_FAILED`(400/500), `FILE_TOO_LARGE`(413), `UNSUPPORTED_ENCODING`(400)
- **调用时机**：UploadTextFile 组件。 **loading**：上传进度。 **error**：上传区内联，保留已选文件名以便重试。

---

## 3. AI 小说分析

### 3.1 POST /api/projects/{projectId}/analysis — 发起分析（异步）

- **用途**：触发 AI 对全部章节做结构化分析。
- **Request Body**（可空或带选项）：

```json
{ "focus": ["characters", "relationships", "events", "scenes"], "language": "zh" }
```

- **前置校验**：有效章节数 ≥ 3，否则后端返回 `CHAPTER_COUNT_INSUFFICIENT`。
- **Response（202）**：

```json
{ "success": true, "data": { "taskId": "task_01HY...", "type": "analysis", "status": "pending" } }
```

- **成功码**：202 | **错误码**：409(`CHAPTER_COUNT_INSUFFICIENT`/`PRECONDITION_FAILED`), 503(`LLM_SERVICE_UNAVAILABLE`)
- **调用时机**：分析结果页「开始分析」/重试。 **loading**：进入任务轮询态，禁用重复提交。

### 3.2 GET /api/tasks/{taskId} — 任务状态轮询

见第九节（通用任务接口）。

### 3.3 GET /api/projects/{projectId}/analysis — 获取分析结果

- **用途**：任务成功后拉取分析产物。
- **Query**：`include`（可选）
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "id": "ana_01HX...",
    "projectId": "proj_01HX...",
    "status": "confirmed",
    "summary": "本作讲述...",
    "characters": [
      { "id": "char_lyq", "name": "李必", "aliases": ["少卿"], "role": "protagonist", "description": "...", "firstAppearChapter": 1 }
    ],
    "relationships": [
      { "id": "rel_1", "fromCharacterId": "char_lyq", "toCharacterId": "char_zx", "type": "盟友", "description": "..." }
    ],
    "keyEvents": [
      { "id": "evt_1", "title": "上元节危机", "chapter": 1, "order": 1, "summary": "...", "involvedCharacterIds": ["char_lyq"] }
    ],
    "sceneCandidates": [
      { "id": "scn_c1", "title": "靖安司议事", "sourceChapter": 1, "summary": "...", "characterIds": ["char_lyq"], "score": 0.92 }
    ],
    "createdAt": "2026-06-05T08:10:00Z",
    "updatedAt": "2026-06-05T08:12:00Z"
  }
}
```

- **成功码**：200 | **错误码**：404（未生成）
- **空状态**：未发起分析时返回 404 或 `status:"not_started"`，前端展示「尚未分析」空态。

### 3.4 POST /api/projects/{projectId}/analysis/confirm — 确认分析结果

- **用途**：用户确认分析结果，置 `analysis.status=confirmed`，解锁剧本生成。
- **Request Body**：`{ "edits": { "characters": [ ... ] } }`（可选：用户对分析结果的人工修订）
- **Response（200）**：返回更新后的 `NovelAnalysis`。
- **成功码**：200 | **错误码**：400, 404
- **调用时机**：分析结果页「确认并继续」。

---

## 4. AI 剧本生成

### 4.1 POST /api/projects/{projectId}/script/generate — 生成剧本（异步）

- **前置**：`analysis.status=confirmed`，否则 409(`PRECONDITION_FAILED`)。
- **Request Body**：

```json
{ "structure": "three_act", "episodeCount": 12, "language": "zh", "includeQualityReport": true }
```

- **Response（202）**：`{ "taskId": "task_01HZ...", "type": "script_generate", "status": "pending" }`
- **成功码**：202 | **错误码**：409, 503
- **调用时机**：剧本工作台「生成剧本」/重试。

### 4.2 GET /api/projects/{projectId}/script — 获取剧本

- **用途**：拉取剧本（结构化对象 + YAML 文本 + 质量报告）。
- **Query**：`format`（`object` | `yaml` | `both`，默认 `both`）
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "id": "script_01HX...",
    "projectId": "proj_01HX...",
    "version": 5,
    "yaml": "metadata:\n  title: ...\n",
    "document": { "metadata": { }, "acts": [ ] },
    "qualityReport": {
      "score": 86,
      "issues": [ { "type": "pacing", "severity": "warning", "message": "第3幕节奏偏慢" } ],
      "stats": { "actCount": 3, "sceneCount": 24, "dialogueCount": 310 },
      "sceneReports": [
        {
          "sceneId": "scn_1_2",
          "metrics": [
            { "key": "pacing", "label": "Pacing", "score": 8.5, "max": 10, "comment": "Excellent tension building." },
            { "key": "character_voice", "label": "Character Voice", "score": 7.0, "max": 10, "comment": "Zhang Xiaojing's response is a bit generic." },
            { "key": "visual_potential", "label": "Visual Potential", "score": 9.0, "max": 10, "comment": "Strong contrast between light and dark." }
          ]
        }
      ]
    },
    "validation": { "valid": true, "issues": [] },
    "yamlDirty": false,
    "createdAt": "2026-06-05T08:15:00Z",
    "updatedAt": "2026-06-05T08:16:00Z"
  }
}
```

- **成功码**：200 | **错误码**：404
- **空状态**：未生成 → 404/`not_started`，展示「尚未生成剧本」。

---

## 5. YAML 编辑与校验

### 5.1 PUT /api/projects/{projectId}/script/yaml — 保存 YAML

- **用途**：保存用户编辑后的 YAML 文本。
- **Request Body**：

```json
{ "yaml": "metadata:\n  title: ...\n", "version": 5, "validate": true }
```

- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "version": 6,
    "yamlDirty": false,
    "validation": { "valid": false, "issues": [ { "code": "SPEAKER_NOT_FOUND", "severity": "error", "path": "acts[1].scenes[2].dialogue[0].speakerId", "line": 142, "message": "speaker char_unknown 不存在于 characters" } ] }
  }
}
```

- **成功码**：200 | **错误码**：400, 404, 409(`CONFLICT` 版本不一致), 422(`YAML_INVALID`，当 `validate=true` 且语法错误时可同时返回 issues)
- **调用时机**：编辑器手动保存 / 自动保存（防抖）。 **dirty**：保存成功置 `yamlDirty=false`。

### 5.2 POST /api/projects/{projectId}/script/validate — 校验 YAML

- **用途**：按 Schema 校验当前（或传入）YAML。
- **Request Body**（二选一）：

```json
{ "useStored": true }
```
或
```json
{ "yaml": "metadata:\n  title: ...\n" }
```

- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "valid": false,
    "issues": [
      { "code": "YAML_SYNTAX", "severity": "error", "path": null, "line": 12, "column": 5, "message": "映射缩进错误" },
      { "code": "SCHEMA_REQUIRED_MISSING", "severity": "error", "path": "metadata.title", "line": null, "message": "缺少必填字段 title" },
      { "code": "REF_NOT_FOUND", "severity": "error", "path": "acts[0].scenes[0].visualPrompts[0].referencedCharacters[0]", "line": 88, "message": "引用角色 char_x 不存在" },
      { "code": "CHARACTER_NAME_MISMATCH", "severity": "warning", "path": "acts[0].scenes[1].dialogue[2].speaker", "line": 96, "message": "speaker 名称与 characters 中登记不一致" }
    ],
    "summary": { "errorCount": 3, "warningCount": 1 }
  }
}
```

- **成功码**：200（校验本身成功，结果在 `valid` 中）| **错误码**：400, 404, 503
- **调用时机**：手动「校验」按钮、自动校验（保存后/防抖）、导出前强制校验。

### 5.3 POST /api/projects/{projectId}/script/repair-yaml — 一键修复

- **用途**：尝试自动修复 YAML 语法/Schema/引用问题。可能异步（大文档）。
- **Request Body**：`{ "useStored": true, "scope": ["syntax", "schema", "refs"] }`
- **Response（同步 200）**：

```json
{
  "success": true,
  "data": {
    "repairedYaml": "metadata:\n  title: ...\n",
    "applied": [ { "code": "SCHEMA_REQUIRED_MISSING", "path": "metadata.title", "action": "填充占位值 '未命名'" } ],
    "remainingIssues": [ { "code": "REF_NOT_FOUND", "severity": "error", "path": "...", "message": "无法自动解析的角色引用" } ],
    "fullyResolved": false
  }
}
```

- **Response（异步 202）**：`{ "taskId": "task_01HR...", "type": "yaml_repair", "status": "pending" }`
- **成功码**：200/202 | **错误码**：`REPAIR_FAILED`(422/500)
- **调用时机**：校验面板「一键修复」。 **失败**：保留原文，提示原因，引导手动修复。

---

## 6. 人物视觉设定（Visual Bible）

### 6.1 POST /api/projects/{projectId}/visual-bible/generate — 生成视觉设定（异步）

- **前置**：剧本已生成（或分析已确认，取决于后端策略）。
- **Request Body**：`{ "language": "zh", "regenerate": false, "preserveLocked": true }`
- **Response（202）**：`{ "taskId": "task_01HS...", "type": "visual_bible_generate", "status": "pending" }`
- **成功码**：202 | **错误码**：409(`PRECONDITION_FAILED`), 503
- **注意**：`preserveLocked=true` 时，已 `locked` 的角色字段不被覆盖。

### 6.2 GET /api/projects/{projectId}/visual-bible — 获取视觉设定

- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "id": "vb_01HX...",
    "projectId": "proj_01HX...",
    "globalStyle": {
      "artStyle": "写实",
      "era": "唐代长安",
      "palette": "暖金与青灰",
      "rendering": "电影级光影",
      "promptZh": "全局风格：唐代写实...",
      "promptEn": "Global style: realistic Tang dynasty...",
      "negativePrompt": "现代元素, 文字水印, 低分辨率"
    },
    "characters": [
      {
        "id": "cd_lyq",
        "characterId": "char_lyq",
        "name": "李必",
        "locked": true,
        "appearance": { "age": "约25", "gender": "男", "hair": "玄色长发束冠", "eyes": "深褐", "build": "清瘦", "outfit": "道袍玄衣", "distinctiveFeatures": ["道家发冠", "玉质簪"] },
        "visualAnchor": ["young Taoist official", "black hair in topknot with jade hairpin", "lean build", "dark robe"],
        "consistencyPrompt": "char_lyq | 25yo lean male Taoist official, black topknot hair, jade hairpin, dark robe, calm sharp eyes",
        "negativePrompt": "modern clothes, beard, overweight, blonde hair",
        "promptZh": "李必：约25岁清瘦男子，道家发冠...",
        "promptEn": "Li Bi: lean man around 25, Taoist hair crown...",
        "variants": [
          { "id": "var_injured", "label": "受伤", "overridePrompt": "blood stain on robe, bandage on left arm", "scope": "scene" }
        ],
        "createdAt": "2026-06-05T08:18:00Z",
        "updatedAt": "2026-06-05T08:19:00Z"
      }
    ],
    "locations": [
      {
        "id": "loc_jingansi",
        "name": "靖安司",
        "description": "唐代情报机构官署",
        "promptZh": "靖安司：唐代官署，木构...",
        "promptEn": "Jing'an Si: Tang government office, wooden structure...",
        "negativePrompt": "现代建筑, 玻璃幕墙"
      }
    ],
    "createdAt": "2026-06-05T08:18:00Z",
    "updatedAt": "2026-06-05T08:19:00Z"
  }
}
```

- **成功码**：200 | **错误码**：404 / `not_started`（空态「尚未生成视觉设定」）

### 6.3 PUT /api/projects/{projectId}/visual-bible/characters/{characterId} — 更新角色设定

- **用途**：编辑角色外貌、visualAnchor、consistencyPrompt、negativePrompt、variants。
- **前置**：若该角色 `locked=true`，受锁字段不可改（后端返回 409 `CONFLICT`，前端应先要求解锁）。
- **Request Body**：

```json
{
  "appearance": { "hair": "玄色长发束冠（改）" },
  "visualAnchor": ["young Taoist official", "jade hairpin"],
  "consistencyPrompt": "char_lyq | ...",
  "negativePrompt": "modern clothes",
  "version": 2
}
```

- **Response（200）**：返回更新后的 `CharacterDesign`，并带 `data.downstreamPromptsStale=true`（提示引用该角色的场景 Prompt 过期）。
- **成功码**：200 | **错误码**：400, 404, 409（锁定或版本冲突）

### 6.4 POST /api/projects/{projectId}/visual-bible/characters/{characterId}/lock — 锁定

- **Request Body**：`{ "fields": ["appearance", "visualAnchor", "consistencyPrompt", "negativePrompt"] }`（可指定锁定范围，缺省锁全部关键字段）
- **Response（200）**：`{ "locked": true, "lockedFields": [ ... ] }`
- **成功码**：200 | **错误码**：404

### 6.5 POST /api/projects/{projectId}/visual-bible/characters/{characterId}/unlock — 解锁

- **Request Body**：`{ "confirm": true }`
- **Response（200）**：`{ "locked": false }`
- **成功码**：200 | **错误码**：404, 400（未确认）
- **交互**：前端需 ConfirmDialog 二次确认（解锁可能影响一致性）。

---

## 7. 配图 Prompt

### 7.1 POST /api/projects/{projectId}/visual-prompts/generate — 生成配图 Prompt（异步）

- **前置**：Visual Bible 已生成。
- **Request Body**：

```json
{ "language": "both", "scope": "all", "sceneIds": null, "keyframesPerScene": 3, "useLockedConsistency": true }
```

- **Response（202）**：`{ "taskId": "task_01HT...", "type": "visual_prompts_generate", "status": "pending" }`
- **成功码**：202 | **错误码**：409(`PRECONDITION_FAILED`), 503

### 7.2 GET /api/projects/{projectId}/visual-prompts — 获取 Prompt 列表

- **Query**：`sceneId`（可选过滤）、`language`（`zh`/`en`/`both`）
- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "generatedAt": "2026-06-05T08:25:00Z",
    "stale": false,
    "scenes": [
      {
        "sceneId": "scn_1_1",
        "sceneTitle": "靖安司议事",
        "referencedCharacters": ["char_lyq", "char_zx"],
        "referencedLocations": ["loc_jingansi"],
        "sceneCover": {
          "id": "vp_cover_scn_1_1",
          "type": "scene_cover",
          "promptZh": "靖安司内...李必与张小敬对峙...",
          "promptEn": "Inside Jing'an Si... Li Bi confronts Zhang Xiaojing...",
          "negativePrompt": "modern items, text watermark",
          "consistencyPromptRefs": ["char_lyq", "char_zx"],
          "parameters": { "aspectRatio": "16:9" }
        },
        "keyframes": [
          {
            "id": "kf_scn_1_1_1",
            "type": "keyframe",
            "order": 1,
            "title": "李必登场",
            "promptZh": "李必步入大堂...（含 char_lyq 一致性描述）",
            "promptEn": "Li Bi enters the hall... (with char_lyq consistency)",
            "negativePrompt": "modern clothes, blur",
            "referencedCharacters": ["char_lyq"],
            "appliedVariants": [],
            "parameters": { "aspectRatio": "16:9" }
          }
        ],
        "stale": false
      }
    ]
  }
}
```

- **成功码**：200 | **错误码**：404 / `not_started`（空态「尚未生成 Prompt」）

### 7.3 POST /api/projects/{projectId}/scenes/{sceneId}/visual-prompts/regenerate — 重生成单场景

- **Request Body**：`{ "regenerateCover": true, "regenerateKeyframes": true, "language": "both" }`
- **Response**：同步 200 返回新的场景 Prompt 对象，或 202 返回 taskId（大场景）。
- **成功码**：200/202 | **错误码**：404, 409, 503
- **调用时机**：ScenePromptCard 的 RegenerateButton；角色设定变更后批量/单场景刷新。

### 7.4 POST /api/projects/{projectId}/scenes/{sceneId}/keyframes/{keyframeId}/regenerate — 重生成单镜头

- **Request Body**：`{ "language": "both", "variantIds": ["var_injured"] }`
- **Response**：200 返回新的 `KeyframePrompt`。
- **成功码**：200/202 | **错误码**：404, 409, 503
- **调用时机**：KeyframePromptCard 的 RegenerateButton（含换装/受伤等 variant 应用）。

---

## 8. 导出与 Schema 文档

### 8.1 GET /api/projects/{projectId}/export/yaml — 导出 YAML

- **用途**：下载剧本 YAML 文件。
- **Query**：`validate`（默认 true，导出前强制校验；校验失败返回 422 + issues 而非文件）
- **Response（200）**：`text/yaml`，`Content-Disposition: attachment; filename="{slug}-script.yaml"`
- **错误**：422(`YAML_INVALID` + issues)，前端拦截并跳回校验面板。

### 8.2 GET /api/projects/{projectId}/export/markdown — 导出 Markdown 剧本

- **Query**：`includePrompts`（bool，是否附 Prompt 附录）
- **Response（200）**：`text/markdown`，文件名 `{slug}-script.md`
- **错误**：404, `EXPORT_FAILED`(500)

### 8.3 GET /api/projects/{projectId}/export/prompts — 导出 Prompt 包

- **Query**：`format`（`json` | `zip` | `markdown`）、`language`（`zh`/`en`/`both`）
- **Response（200）**：按 format 返回（`zip` 为 `application/zip`，文件名 `{slug}-prompts.{ext}`）
- **错误**：404, `EXPORT_FAILED`

### 8.4 GET /api/schema/yaml — 获取 YAML Schema 文档

- **用途**：SchemaDocViewer 数据来源（结构化字段定义 + 设计原因）。
- **Query**：`format`（`json` | `markdown`，默认 `json`）
- **Response（200，json）**：

```json
{
  "success": true,
  "data": {
    "version": "1.0.0",
    "title": "Novel2Script 剧本 YAML Schema",
    "sections": [
      {
        "key": "metadata",
        "title": "metadata 元数据",
        "rationale": "记录剧本身份信息，便于检索与导出命名",
        "fields": [
          { "name": "title", "type": "string", "required": true, "default": null, "description": "剧本标题", "rules": ["非空", "≤120字"], "example": "长安十二时辰（剧集版）" }
        ]
      }
    ],
    "idConventions": { "character": "char_{slug}", "scene": "scn_{act}_{index}" },
    "referenceRules": [ "scene.visualPrompts[].referencedCharacters[] 必须存在于 characters[].id" ]
  }
}
```

> Schema 完整字段级草案见 `FRONTEND_SPEC.md` 第十六章；本接口返回与之一致的结构化数据。

- **成功码**：200 | **错误码**：`SCHEMA_LOAD_FAILED`(500)

### 8.5 GET /api/schema/example — 获取示例 YAML / 示例项目

- **Query**：`type`（`yaml` | `project`，默认 `yaml`）
- **Response（200）**：示例 YAML 文本或示例项目对象（用于示例项目模块只读展示）。
- **错误**：404（无示例）

---

## 9. AI 任务机制（异步协议）

### 9.1 为什么需要任务机制

AI 分析、剧本生成、视觉设定生成、Prompt 生成由后端通过 LangChain `ChatOpenAI` 流式调用，单次可达数十秒至 600s。同步请求易超时、阻塞 UI。故采用「发起返回 `taskId` → 轮询」的异步模型。

### 9.2 taskId 使用方式

1. 发起接口（analysis/script.generate/visual-bible.generate/visual-prompts.generate，必要时 repair-yaml）返回 `202 + { taskId }`。
2. 前端轮询 `GET /api/tasks/{taskId}`。
3. `succeeded` 后调用对应资源 GET 接口取结果。
4. `taskId` 同时出现在 `GET /api/projects/{projectId}.activeTasks`，用于跨页/重进恢复。

### 9.3 GET /api/tasks/{taskId} — 任务状态

- **Path**：`taskId`
- **Response（200）**：见 9.7 示例。
- **错误码**：404（任务过期/不存在）

### 9.4 任务状态枚举

`pending` → `running` → (`succeeded` | `failed` | `canceled`)

- `pending`：已入队未开始。
- `running`：执行中，更新 `stage` 与 `progress(0~100)`。
- `succeeded`：完成，`result.resourceUrl` 指向结果接口。
- `failed`：失败，`error` 含 code/message/retryable。
- `canceled`：被用户取消（需 `cancelable=true`）。

### 9.5 stage（阶段，按任务类型）

| 任务类型 | stage 序列（示例） |
|---|---|
| analysis | reading_chapters → extracting_characters → building_relationships → detecting_events → selecting_scenes → summarizing |
| script_generate | planning_structure → drafting_acts → drafting_scenes → writing_dialogue → quality_check → serializing_yaml |
| visual_bible_generate | global_style → character_designs → location_designs → consistency_prompts |
| visual_prompts_generate | scene_cover → keyframes → consistency_merge |
| yaml_repair | parsing → fixing_syntax → fixing_schema → fixing_refs |

### 9.6 轮询 / 重试 / 恢复 / 取消

- **轮询**：建议初始 1.5s，指数退避至上限 5s；`running` 期间持续；`succeeded/failed/canceled` 停止。
- **失败重试**：调用原发起接口重新创建任务（生成新 taskId）；保留用户输入。
- **离开恢复**：重进项目时读取 `activeTasks` 恢复轮询；不依赖前端内存/本地存储。
- **取消**：`cancelable=true` 时，调用 `POST /api/tasks/{taskId}/cancel`（返回 200，task 转 `canceled`）。
- **完成拉取**：`succeeded` 后按任务类型拉取对应资源 GET。

### 9.7 AiTask 示例 JSON

```json
{
  "success": true,
  "data": {
    "id": "task_01HY...",
    "projectId": "proj_01HX...",
    "type": "analysis",
    "status": "running",
    "progress": 62,
    "stage": "building_relationships",
    "stageLabel": "正在构建人物关系",
    "cancelable": true,
    "result": null,
    "error": null,
    "startedAt": "2026-06-05T08:10:00Z",
    "updatedAt": "2026-06-05T08:10:30Z",
    "createdAt": "2026-06-05T08:10:00Z"
  }
}
```

成功态：

```json
{
  "id": "task_01HY...",
  "type": "analysis",
  "status": "succeeded",
  "progress": 100,
  "stage": "summarizing",
  "result": { "resourceUrl": "/api/projects/proj_01HX.../analysis", "summary": "已识别12个角色/24个候选场景" },
  "error": null
}
```

失败态：

```json
{
  "id": "task_01HY...",
  "type": "script_generate",
  "status": "failed",
  "progress": 40,
  "stage": "drafting_scenes",
  "error": { "code": "MODEL_UNPARSEABLE", "message": "模型输出不符合预期结构", "retryable": true }
}
```

### 9.8 POST /api/tasks/{taskId}/cancel — 取消任务（条件可用）

- **Response（200）**：`{ "id": "task_...", "status": "canceled" }`
- **错误码**：404, 409（已结束不可取消）

---

## 10. 设置（可选，降级为只读偏好）

> 因 LLM 由后端托管、API Key 在后端 `.env`，前端不配置 Key。以下接口仅暴露非敏感偏好与服务可用性状态。

### 10.1 GET /api/settings — 获取设置

- **Response（200）**：

```json
{
  "success": true,
  "data": {
    "llm": { "available": true, "modelLabel": "已托管模型", "note": "由服务端统一配置，前端不可修改密钥" },
    "preferences": { "defaultLanguage": "zh", "promptBilingual": true, "autoValidateYaml": true, "pollingIntervalMs": 2000 }
  }
}
```

- **说明**：`llm.available=false` 时映射前端「服务不可用（API Key 未配置/网关不可达）」提示；不显示密钥。

### 10.2 PUT /api/settings — 更新偏好（仅非敏感项）

- **Request Body**：`{ "preferences": { "defaultLanguage": "en", "promptBilingual": true, "autoValidateYaml": false } }`
- **Response（200）**：更新后的 settings。
- **错误码**：400。 **注意**：不接受任何密钥/网关字段；若后端关闭该能力，可返回 403/只读。

---

## 11. 调用时机 / loading / error 速查表

| 接口组 | 调用时机 | loading 表现 | error 表现 |
|---|---|---|---|
| projects (list/detail) | 进入首页/工作台 | 列表/详情骨架 | 区块级 ErrorMessage + 重试 |
| projects (create/update/delete) | 表单提交/头部编辑/删除确认 | 按钮 loading + 禁用 | 字段内联 + 顶部提示；409 提示刷新 |
| chapters (CRUD/parse/upload) | 输入页操作 | 行内/上传进度 | 上传区内联，保留已选文件 |
| analysis/script/visual-bible/visual-prompts generate | 各模块发起按钮 | TaskProgressIndicator（stage/progress） | 任务 failed → ErrorMessage + 重试，保留输入 |
| tasks/{id} | 轮询 | 进度更新（非阻塞） | 轮询失败退避重试，多次失败提示 |
| script/yaml, validate, repair | 编辑器保存/校验/修复 | 编辑器局部 loading | 校验面板列错误；修复失败保留原文 |
| visual-bible PUT/lock/unlock | 角色卡编辑/锁定 | 卡片局部 loading | 锁定字段编辑 → 先要求解锁；409 提示 |
| export/* | 导出按钮 | 按钮 loading | 422 跳校验；500 toast 失败 + 重试 |
| schema/* | Schema 页/示例页 | 页面骨架 | 加载失败 + 重试 |
| settings | 设置页 | 页面骨架 | available=false 提示服务不可用 |
```

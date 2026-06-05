# Novel2Script AI — 设计系统与页面参考（DESIGN_REFERENCE）

> 用途：固化**已交付的前端视觉与设计系统**，作为前端实现的视觉真理来源。
> 来源：已交付的两套高保真原型（首页 Home、剧本工作台 Script Workspace）+ 两张参考截图。
> 关系：本文与 `FRONTEND_SPEC.md` 互补——SPEC 管「结构/交互/数据/状态」（刻意不含视觉），本文管「设计令牌/布局骨架/组件外观映射」。当两者冲突时，**结构与命名以 SPEC 为准，视觉以本文为准**，并见文末「§5 差异与对齐」。
> 注意：原型用 Tailwind CDN + 行内类实现，仅作视觉参考。实现时应将设计令牌沉淀为主题变量，不要散落魔法值。

---

## 1. 设计令牌（Design Tokens）

提取自原型 `tailwind.config`。建议落为主题层（CSS variables / Tailwind theme），light 为默认，预留 dark（原型已声明 `darkMode: "class"`）。

### 1.1 色板（语义色，Material 风格命名）

| Token | 值 | 用途 |
|---|---|---|
| primary | `#7e5700` | 主色（品牌、主按钮、激活态） |
| on-primary | `#ffffff` | 主色上的文字 |
| primary-container | `#d9a036` | 主色容器（次级强调、状态徽标） |
| on-primary-container | `#553900` | 主色容器上的文字 |
| primary-fixed / -dim | `#ffdeac` / `#f9bc50` | 固定主色变体 |
| secondary | `#5e5e5b` | 次要文字/图标 |
| on-secondary-container | `#63635f` | — |
| secondary-container | `#e1dfdb` | 次要徽标（如 "Series" 标签） |
| tertiary | `#3f6833` | 第三色（质量分、正向指标、AI 建议） |
| tertiary-container | `#89b678` | — |
| tertiary-fixed / -dim | `#c0f0ad` / `#a4d393` | AI 建议背景/边框、正向 chip |
| on-tertiary-fixed-variant | `#28501e` | — |
| error | `#ba1a1a` | 错误 |
| on-error | `#ffffff` | — |
| error-container | `#ffdad6` | 错误背景（如 Suspense chip、风险提示） |
| on-error-container | `#93000a` | — |
| background | `#fcf9f8` | 页面背景（暖象牙白） |
| on-background | `#1c1b1b` | 正文 |
| surface | `#fcf9f8` | 卡片/导航面 |
| surface-container-lowest → highest | `#ffffff` / `#f6f3f2` / `#f0eded` / `#eae7e7` / `#e5e2e1` | 容器分层（越高越深，用于层级/hover） |
| surface-variant | `#e5e2e1` | 次级表面（进度条底、chip 底） |
| on-surface / on-surface-variant | `#1c1b1b` / `#504536` | 表面文字 / 次级表面文字 |
| outline / outline-variant | `#827564` / `#d4c4b0` | 边框 / 细分隔线 |
| inverse-surface / inverse-on-surface | `#313030` / `#f3f0ef` | 反色（toast/tooltip 等） |
| surface-tint | `#7e5700` | 主色 hover 叠加 |

> 整体基调：暖象牙白底 + 焦糖棕主色 + 橄榄绿点缀，偏「文学/纸张」气质。

### 1.2 字体

| 角色 | 字族 | 场景 |
|---|---|---|
| display-lg / headline-lg / headline-md | `Literata`（衬线） | 页面大标题、项目名、卡片标题（文学感） |
| body-md / body-lg / label-md | `Hanken Grotesk`（无衬线） | 正文、标签、导航文字、按钮 |
| script-mono | `Courier Prime`（等宽） | **剧本正文 / YAML 编辑器**（打字机质感） |

字号/行高/字重（来自 tokens）：

| Token | size / lineHeight / weight | 备注 |
|---|---|---|
| display-lg | 48 / 56 / 700，letterSpacing -0.02em | 首页 "My Projects" |
| headline-lg | 32 / 40 / 600 | 区块标题 |
| headline-lg-mobile | 28 / 36 / 600 | 移动端标题 |
| headline-md | 24 / 32 / 500 | 卡片/品牌名 |
| body-lg | 18 / 30 / 400 | 引导文案 |
| body-md | 16 / 26 / 400 | 正文 |
| label-md | 14 / 20 / 600，letterSpacing 0.05em | 标签/按钮/导航（常配 uppercase tracking） |
| script-mono | 16 / 24 / 400 | 剧本/YAML |

### 1.3 间距 / 圆角 / 阴影

- **间距**：`unit=8px`、`gutter=24px`、`margin-desktop=64px`、`margin-mobile=20px`、`section-gap=80px`、`container-max-width=1280px`。
- **圆角**：`DEFAULT=4px`、`lg=8px`、`xl=12px`、`full=9999px`（按钮/徽标常用 full pill）。
- **阴影**：轻量为主，卡片 `0 4px 20px rgba(0,0,0,0.04)`；主按钮可带主色投影 `0 4px 12px rgba(126,87,0,0.2)`。
- **glass-card**：`bg surface/80 + backdrop-blur-sm + border outline-variant + shadow + rounded-xl`（项目卡通用样式）。
- **图标**：Material Symbols Outlined，激活态用 `FILL 1`。

---

## 2. 全局布局与导航信息架构

原型确立的外壳（Shell），所有页面复用：

```
桌面 (≥md):
┌────────────┬──────────────────────────────────────────┐
│ SideNavBar │ TopAppBar (sticky)                         │
│ (固定 264) │──────────────────────────────────────────│
│  品牌+用户  │ [可选] Project Context Header (工作台才有)  │
│  New Project│──────────────────────────────────────────│
│  导航 Tabs  │ Canvas (max-w 1280, 居中)                  │
│  Footer Tabs│                                            │
└────────────┴──────────────────────────────────────────┘

移动 (<md): 顶部 Mobile TopAppBar + 底部 Mobile BottomNav（4 项）
```

### 2.1 侧边导航主项（SideNavBar）与本项目页面映射

原型导航命名与 `FRONTEND_SPEC.md` 页面（P1–P11）的对应关系（实现按右列路由）：

| 原型导航项 | 图标 | 对应 SPEC 页面 |
|---|---|---|
| New Project（CTA） | add | P2 项目创建页 |
| Projects | folder_copy | P1 首页（项目列表） |
| AI Analysis | psychology | P4 AI 分析结果页 |
| Script Lab | movie_edit | P5 剧本工作台页（+ P6 YAML 编辑器为其子动作） |
| Visuals | palette | P8 人物视觉设定页 + P9 配图 Prompt 页 |
| Config | settings | P11 设置页 |
| Docs（footer） | menu_book | P7 YAML Schema 文档页 |
| Support（footer） | help | （帮助，SPEC 未定义，可选） |

> TopAppBar 顶部还有一组水平导航（Dashboard / Analysis / Script Editor / Visualizer），与侧栏语义重叠，作为桌面快捷切换；实现时二者指向同一路由集合，激活态保持同步。

### 2.2 TopAppBar 元素
- 左：水平导航（桌面）。
- 右：搜索（"Search projects..."）、通知 notifications、历史 history、云同步状态 cloud_done、用户头像。
- 工作台态额外右置：`Run AI Check`（=触发校验/质量检查）、`Export Script`（=导出）。

### 2.3 移动端
- 底部 BottomNav 4 项：Projects / Analysis / Lab / Config。
- 顶部 Mobile TopAppBar：品牌名 + 头像。

---

## 3. 已实现页面拆解

### 3.1 首页 Home（对应 P1）

布局：`My Projects` 区 + `Explore Exemplars` 区。

- **欢迎头部**：display-lg 标题 "My Projects" + body-lg 副标题 + 右侧 "Sort by Recent"（排序，pill 描边按钮）。
- **项目网格**（响应式 1/2/3 列，`glass-card`）。每张项目卡（→ SPEC `ProjectListItem`）含：
  - 题材徽标（pill，按题材用 tertiary-container / primary-container 着色）
  - more_vert 操作菜单（hover 显现 → SPEC：编辑/删除）
  - 项目标题（Literata，line-clamp-1）
  - 简介（body-md，line-clamp-2）
  - 底部状态区：`Status: {stage}` 文案 + 百分比 + 进度条（bg-primary） + "Updated X ago"
  - hover 上浮动效（`-translate-y-1`）
- **新建卡（空态风格）**：虚线描边卡，add_circle 图标 + "Start a New Tale"（→ P2）。
- **示例区 Explore Exemplars**（→ SPEC P10 示例项目）：3 张大图卡（封面图 + 暗渐变遮罩 + "SHOWCASE" 标签 + 标题 + 题材），hover 图片放大。

映射要点：
- 项目卡 `Status` 文案直接对应 `Project.stage`；百分比/进度条建议由 `stage` 或 `activeTask.progress` 推导（见 §5 差异 1）。
- 示例卡用大封面图，但 SPEC 的示例数据无封面字段（见 §5 差异 2）。

### 3.2 剧本工作台 Script Workspace（对应 P5，融合 P3/P6 元素）

三栏布局 + 项目上下文头：

- **Project Context Header**（sub-header）：
  - 类型徽标（"Series" → `adaptationType`）+ 项目名（《长安十二时辰》）
  - 元信息行：题材/语气（target 图标 → `tone`）、集数信息（movie 图标 → `adaptation.target_episodes`，原型写 "第一季 第一集 Pilot"）
  - 右侧操作：`编辑 YAML`（→ P6）、`视觉设定`（→ P8）、`生成剧本`（主按钮，auto_awesome）
- **左栏 Outline**（280px）：大纲树 = 幕 → 场景（INT/EXT/时间）。
  - 幕项（bookmark 图标，激活态 play_arrow + 主色容器底）
  - 场景子项（小圆点 + "1. 靖安司大堂 - 内景 - 日"），激活态实心点
  - → SPEC：`Act` / `Scene`，对应 `ScriptPreview` 的导航；激活场景驱动中栏定位。
- **中栏 Script Canvas**（打字机纸张视图，max-w 850）：
  - 纸张容器（surface-container-lowest + 轻阴影），右上页码
  - `script-mono` 字体渲染标准剧本格式：
    - Scene Heading（"2. 内景. 靖安司死牢 - 日"，加粗大写，hover 显编辑按钮）
    - Action（两端对齐叙述）
    - Character（居中大写）
    - Parenthetical（居中斜体，on-surface-variant）
    - Dialogue（居中约 60% 宽）
    - Transition（右对齐 "切至:"）
  - **AI Suggestion 内联块**（tertiary 边框/底）：建议文案 + `Accept & Generate` / `Dismiss`。
  - → SPEC 映射：`ActCard`/`SceneCard`/`DialogueBlock`/`ActionLine`。注意原型把它做成**所见即所得的剧本排版预览**，且带行内编辑入口与 AI 内联建议（见 §5 差异 3）。
- **右栏 Insight Panel**（320px）：
  - **Current Task**：任务名 + Running 状态 + 描述 + 进度条（animate-pulse）+ "65% Complete / ~2 mins left" → SPEC `TaskProgressIndicator`（`AiTask.progress/stage`）。
  - **Quality Report (Scene N)**：多指标（Pacing / Character Voice / Visual Potential），每项分数 X/10 + 进度条 + 点评 → SPEC `QualityReport`（注意原型按「场景级 + 10 分制 + 命名指标」，见 §5 差异 4）。
  - **Scene Elements**：chips（角色 张小敬 用 tertiary、地点用 surface-variant、Suspense 用 error-container）→ SPEC：`scene.present_characters` + 冲突类型/标签。

---

## 4. 组件外观映射（原型 → SPEC 组件）

| 原型 UI 块 | SPEC 组件（FRONTEND_SPEC §5） | 视觉要点 |
|---|---|---|
| 项目卡 | ProjectListItem / ProjectHeader | glass-card、题材 pill、进度条、hover 上浮 |
| 新建卡 / 示例空位 | EmptyState | 虚线描边、add_circle |
| 大纲树 | ScriptPreview 导航（ActCard/SceneCard 索引） | 幕=bookmark、场景=圆点、激活=主色 |
| 纸张剧本视图 | ScriptPreview + ActCard/SceneCard/DialogueBlock/ActionLine | script-mono、标准剧本排版、行内 edit |
| AI Suggestion 块 | （SPEC 未列，新增）`AiSuggestionBlock` | tertiary 边框、Accept/Dismiss |
| Current Task 卡 | TaskProgressIndicator | 进度条 + pulse + 剩余时间 |
| Quality Report | QualityReportPanel | 指标条 + 分数 + 点评 |
| Scene Elements chips | （Scene 渲染的一部分） | 角色/地点/情绪 chip 着色规则见 §1.1 |
| 顶部 Run AI Check | 触发 `POST /script/validate` 或质量检查 | 描边按钮 |
| 顶部 Export Script | ExportButton | primary-container 按钮 |
| 状态徽标（Series 等） | StageBadge / 类型徽标 | secondary-container pill |

按钮风格基线：
- 主操作 = `bg-primary text-on-primary rounded-full`（pill），可带主色投影。
- 次操作 = `border-outline text-on-surface rounded`（描边）。
- 强调次级 = `bg-primary-container text-on-primary-container`。

---

## 5. 与 FRONTEND_SPEC 的差异与对齐建议

原型先于 SPEC 锁定了部分形态，以下差异需要在实现时对齐。**建议：数据结构与接口以 SPEC/API 为准，必要时按下表扩展字段；视觉表现以本文为准。**

1. **项目卡进度百分比**：原型显示具体 `85% / 40%`，但 SPEC `Project` 只有离散 `stage`。
   - 对齐：百分比应来自 `activeTask.progress`（任务进行中时）；无任务时按 `stage` 映射到阶段性百分比（前端维护 `stage→%` 映射表）。不要让后端额外造字段，除非确有需要。

2. **示例项目封面图**：原型示例卡用大封面图，SPEC/Schema 的示例数据无 `coverImage`。
   - 对齐：在示例项目数据（`GET /api/schema/example?type=project`）中增加可选 `coverImage?: string`；普通项目卡可不带封面（用题材色块/留白替代）。

3. **中栏「所见即所得剧本排版 + 行内编辑 + AI 内联建议」**：SPEC 的 `ScriptPreview` 定义为只读预览，YAML 编辑在独立的 P6。原型把「剧本排版预览」与「行内编辑/AI 建议」融合在工作台中栏。
   - 对齐：保留两种编辑入口——① 工作台的「结构化排版视图」（轻量行内编辑/接受 AI 建议）；② P6 的「YAML 源码编辑」。两者编辑同一 `ScriptDocument`，需共享 dirty/version 与校验状态（见 SPEC §7.5/§10）。
   - 新增组件：`AiSuggestionBlock`（props：建议文本、目标场景/位置、onAccept、onDismiss）；其「Accept & Generate」应触发一次局部生成（可走 `script/generate` 的局部变体或新增局部接口，需后端确认）。

4. **质量报告形态**：原型是「场景级、10 分制、命名指标（Pacing/Character Voice/Visual Potential）+ 点评」；SPEC `QualityReport` 是「整体 score(0~100) + issues[] + stats」。
   - 对齐：扩展 `QualityReport` 支持**场景级维度评分**。建议结构补充：
     - `sceneReports?: Array<{ sceneId; metrics: Array<{ key: 'pacing'|'character_voice'|'visual_potential'|string; score: number; max: number; comment: string }> }>`
   - 顶层 `score`/`issues`/`stats` 保留用于全局视图。前端按当前选中场景展示对应 `sceneReports`。

5. **导航命名**：原型用英文导航（Projects/AI Analysis/Script Lab/Visuals/Config/Docs），SPEC 用中文页面名。
   - 对齐：导航文案可中英按 `settings.defaultLanguage` 切换；路由与页面职责以 §2.1 映射表为准。"Visuals" 同时承载 P8（视觉设定）与 P9（配图 Prompt），实现时在该区内分二级标签。

6. **"Run AI Check" 语义**：原型按钮未明确。
   - 对齐：映射为「校验 + 质量检查」组合动作——触发 `POST /script/validate`（YAML/引用校验）并刷新 Insight Panel 的质量报告。

7. **暗色模式**：原型声明 `darkMode: "class"` 但只交付了 light。
   - 对齐：实现时令牌化色板，dark 作为后续扩展，不阻塞当前交付。

---

## 6. 给前端实现 AI 的视觉落地清单

- 将 §1 设计令牌沉淀为主题变量（不要散落行内魔法值）；CDN Tailwind 仅原型用，工程化时改本地配置。
- 全局 Shell（SideNavBar + TopAppBar + 可选 Project Context Header + Canvas + 移动端双栏）按 §2 实现，所有页面复用。
- 剧本正文与 YAML 编辑统一用 `script-mono`（Courier Prime），保持打字机质感。
- 标题用 Literata、UI 文字用 Hanken Grotesk，遵循 §1.2 字号表。
- 状态/题材/情绪等 chip 着色遵循 §1.1 语义色（正向→tertiary、风险→error-container、中性→surface-variant、品牌→primary/secondary-container）。
- 进度、空态、错误等状态组件复用 SPEC §5 的 `TaskProgressIndicator`/`EmptyState`/`ErrorMessage`，外观取本文令牌。
- 按 §5 差异表对齐数据契约（必要的字段扩展需同步回 `FRONTEND_API.md` 与 `FRONTEND_SPEC.md`，保持三处一致）。
```

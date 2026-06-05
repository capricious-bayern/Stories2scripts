# Novel2Script AI — 小说转剧本工具

> 题目三：AI 小说转剧本工具  
> 将小说文本自动改编为结构化剧本，降低创作门槛，提升改编效率。

---

## 项目简介

Novel2Script AI 是一款 AI 辅助剧本创作工具。作者只需输入三章以上的小说文本，系统便能自动完成**角色分析 → 剧本生成 → 视觉设定 → 配图 Prompt** 的完整改编链路，最终输出结构化的 YAML 剧本与可用于 AI 生图的角色/场景描述。

整个过程无需专业剧本知识，生成的剧本初稿可直接在线编辑、校验、导出。

---

## 核心功能

### 1. 小说输入

- **粘贴文本**：将小说正文粘贴到文本框，系统自动识别章节分隔（支持「第一章」「Chapter 1」「序章」等常见格式）
- **上传文件**：支持上传 `.txt` / `.md` 文件，自动解析章节结构
- **最低要求**：至少 3 章有效内容才能触发 AI 分析
- **章节预览**：识别完成后展示章节列表，支持查看章节字数和内容

### 2. AI 小说分析

点击「生成剧本」后，系统自动进行以下分析（全程异步，实时显示进度）：

- **角色识别**：提取小说中的所有人物，识别主角/配角/反派等定位，归并别名
- **人物关系**：建立角色关系网络（盟友/对立/亲属/师徒等）
- **关键事件**：提取推动情节发展的核心事件，按章节排序
- **候选场景**：根据改编价值评分，推荐最适合改编的场景

分析结果自动确认并进入剧本生成阶段，无需手动干预。

### 3. 剧本自动生成

AI 根据分析结果生成符合标准剧本格式的内容：

- **叙事结构**：按三幕或多集结构组织（支持电影/剧集/短剧/舞台剧）
- **场景标头**：自动生成内/外景、地点、日夜等标准场景信息
- **动作描写**：具体的环境描述与人物行为，带有镜头感
- **对白台词**：基于原著角色性格生成个性化台词，含情绪与表演提示
- **冲突设计**：为每个场景设计戏剧冲突，推动叙事张力

生成的剧本直接在页面以标准剧本排版展示（Courier Prime 等宽字体）。

### 4. YAML 结构化输出

剧本以 **YAML 格式**输出，结构完整、格式稳定，是本项目的核心产物：

```yaml
schema_version: "1.0.0"
metadata:
  title: "聊斋志异·画皮（电影版）"
  language: zh
  genre: [悬疑, 古典, 奇幻]
  logline: "书生迷恋画皮鬼，道士出手揭真相"
characters:
  - id: char_wangsheng
    name: 王生
    role: protagonist
acts:
  - id: act_1
    title: 邂逅
    scenes:
      - id: scn_1_1
        title: 晨路遇素心
        int_ext: EXT
        time_of_day: 日出前
        present_characters: [char_wangsheng, char_suxin]
        dialogue:
          - speaker_id: char_wangsheng
            text: 姑娘，何故此时独行？
            emotion: 好奇
```

YAML Schema 定义了完整的剧本结构，说明了每个字段的含义与设计原因，详见 [`docs/YAML_SCHEMA.md`](docs/YAML_SCHEMA.md)。

### 5. YAML 在线编辑与校验

- **内置编辑器**：可直接在浏览器中编辑 YAML 全文，支持语法高亮
- **自动校验**：保存时自动检测语法错误、缺失字段、引用断裂等问题
- **手动校验**：随时点击「校验」按钮获取完整诊断报告
- **错误定位**：校验结果精确到行号与字段路径，点击问题直接定位
- **一键修复**：对可自动修复的问题（缺省字段、语法问题）提供一键修复
- **版本管理**：每次保存自增版本号，避免并发覆盖

### 6. 角色视觉设定（扩展亮点）

生成剧本后，系统自动为每个角色建立完整的视觉设定档案（Visual Bible）：

| 字段 | 说明 |
|---|---|
| 外貌描述 | 年龄、性别、发型、眼睛、体型、服饰、辨识特征 |
| 视觉锚点（visual_anchor） | 该角色最稳定、跨场景不变的核心特征短语集合 |
| 一致性 Prompt（consistency_prompt） | 可直接附加到任意生图 Prompt 前的角色描述串 |
| Negative Prompt | 排除与角色不符的外貌特征，降低生图偏差 |
| 锁定机制 | 确认设定后可锁定，防止重新生成时覆盖 |
| 变体支持 | 支持换装、受伤、年龄变化等特殊情况的变体设定 |

### 7. AI 生图 Prompt 生成（扩展亮点）

为剧本中的每个场景生成可直接用于 AI 生图工具的配图 Prompt：

- **场景封面 Prompt**：每个场景一张代表性主图的 Prompt
- **关键镜头 Prompt**：场景内多个关键画面的 Prompt（默认每场 3 个）
- **人物一致性保证**：生成时自动将角色的 `consistency_prompt` 注入每个 Prompt，保证同一角色在不同场景中的外貌一致
- **中英双语**：每条 Prompt 同时提供中文与英文版本
- **Negative Prompt**：全局 + 角色级 + 场景级三层反向提示
- **工具中立**：Prompt 格式通用，适用于 Midjourney、Stable Diffusion 等主流生图工具

### 8. 导出功能

支持三种导出格式：

| 格式 | 文件 | 说明 |
|---|---|---|
| YAML 剧本 | `{项目名}-script.yaml` | 完整结构化剧本，含视觉设定和 Prompt |
| Markdown 剧本 | `{项目名}-script.md` | 可读性强的纯文本版本，适合分享和审阅 |
| 配图 Prompt 包 | `{项目名}-prompts.json` | 所有场景和镜头的 Prompt，可批量提交给生图工具 |

### 9. 多项目管理

- 支持创建多个改编项目并持久化保存
- 首页展示项目列表，显示改编状态和进度
- 支持随时继续未完成的项目，任务中断后可恢复
- 进行中的 AI 任务（分析/生成/视觉）状态持久化，重启服务后自动恢复

---

## 工作流程

```
输入小说（粘贴/上传）
    ↓
AI 分析（角色·关系·事件·候选场景）
    ↓  自动确认
AI 生成剧本（幕·场景·对白·动作·冲突）
    ↓  序列化
YAML 输出（可在线编辑·校验·修复）
    ↓  自动触发
AI 生成视觉设定（全局风格·角色外貌·地点）
    ↓  自动触发
AI 生成配图 Prompt（场景封面·关键镜头·中英双语）
    ↓
导出（YAML / Markdown / Prompt 包）
```

全流程**一键触发**：点击「生成剧本」后，分析 → 剧本 → 视觉设定 → 配图 Prompt 依次自动执行，右侧 Insight Panel 实时展示每个阶段的进度。

---

## 快速启动

### 环境要求

- Windows（支持 uv 包管理器）
- Python 3.11（通过 uv 自动管理）
- 可访问的 LLM 服务（OpenAI 兼容接口，默认使用内网网关）

### 一键启动

1. 确保 `.env` 文件中配置了正确的 `LLM_API_BASE` 和 API Key（参考 `.env.example`）
2. 双击 `start.bat`

脚本会自动：
- 创建 Python 3.11 虚拟环境（首次运行需几分钟）
- 安装所有依赖
- 启动服务并打开浏览器

服务地址：`http://localhost:8010`

### 手动启动

```bash
uv venv .venv311 --python 3.11
uv pip install -r requirements.txt --python .venv311/Scripts/python.exe
.venv311/Scripts/python -m uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload
```

---

## 演示项目

首次启动后，系统会自动创建「**聊斋志异·画皮**」演示项目，包含三章完整小说内容：

- 第一章：邂逅书生（王生清晨遇见白衣女子，将其藏入书斋）
- 第二章：道士警告（道士察觉邪气，告知王生危险）
- 第三章：画皮揭秘（道士揭开画皮鬼真相，斩除恶鬼）

直接点击该项目，然后点「**生成剧本**」，即可体验完整的 AI 改编流程。

---

## YAML 模板

不确定 YAML 长什么样？点击侧边栏的「**YAML 模板**」查看完整示例，了解剧本 YAML 的结构和字段含义。示例文件包含完整的 metadata、角色表、关系网、视觉设定、幕/场景/对白/配图 Prompt、质量报告等所有节点。

---

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | FastAPI + Uvicorn（Python 3.11） |
| AI 编排 | LangChain ChatOpenAI + 流式输出（`.astream()`） |
| 数据库 | SQLAlchemy 2.x + SQLite（开发）/ PostgreSQL（生产） |
| YAML 处理 | ruamel.yaml（保序、带行号，用于校验定位） |
| 前端 | 纯 HTML + Tailwind CSS（CDN）+ 原生 JS，无构建工具 |
| 配置 | pydantic-settings + `.env` |

LLM 调用使用 OpenAI 兼容接口，模型为 **DeepSeek-V4-Pro**，通过 `LLM_API_BASE` 环境变量配置网关地址，API Key 仅保存在后端 `.env`，前端不持有任何密钥。

---

## 项目讲解视频

[▶ 观看 Bilibili 项目讲解视频](https://www.bilibili.com/video/BV1wu7161Ez9/?spm_id_from=333.1387.homepage.video_card.click&vd_source=0aebe91be24dbb1ad1e14b82e0312011)

---

## 项目文档

| 文档 | 说明 |
|---|---|
| [`docs/YAML_SCHEMA.md`](docs/YAML_SCHEMA.md) | 剧本 YAML Schema 定义与设计原因（评审重点） |
| [`docs/FRD.md`](docs/FRD.md) | 功能需求文档 |
| [`docs/DESIGN.md`](docs/DESIGN.md) | 系统/后端架构设计 |
| [`docs/FRONTEND_SPEC.md`](docs/FRONTEND_SPEC.md) | 前端页面/组件/数据模型规格 |
| [`docs/FRONTEND_API.md`](docs/FRONTEND_API.md) | 前端 API 接口文档（34 个接口） |

---

## 目录结构

```
.
├── app/                    # 后端应用
│   ├── main.py             # FastAPI 入口
│   ├── api/                # REST 接口路由
│   ├── ai/                 # AI 编排（流水线 + Prompt 模板 + LLM 客户端）
│   ├── db/                 # 数据库模型与数据访问层
│   ├── schemas/            # Pydantic 数据模型
│   ├── services/           # 业务逻辑（导出、章节解析等）
│   ├── tasks/              # 异步任务管理器
│   ├── yaml_schema/        # YAML 序列化、校验、修复
│   ├── seed_data/          # 演示项目数据（聊斋志异·画皮）
│   └── seed.py             # 演示项目初始化脚本
├── frontend/               # 前端静态文件
│   ├── index.html          # 首页（项目列表）
│   ├── workspace.html      # 剧本工作台
│   └── schema.html         # YAML 模板查看页
├── docs/                   # 项目文档
│   ├── YAML_SCHEMA.md      # ★ YAML Schema 定义与设计原因
│   ├── FRD.md              # 功能需求文档
│   ├── DESIGN.md           # 系统架构设计
│   └── ...
├── .env.example            # 环境变量示例
├── requirements.txt        # Python 依赖
└── start.bat               # 一键启动脚本（Windows）
```

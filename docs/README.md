# Novel2Script AI 小说转剧本工具 — 文档总入口

本目录是 Novel2Script 的完整开发文档集。按读者与用途分工如下，**配套阅读**。

## 文档清单与阅读顺序

| 顺序 | 文档 | 读者 | 用途 |
|---|---|---|---|
| 1 | `FRD.md` | 全员 | 功能需求：背景、模块清单、用户流程、AI 任务机制概念、验收标准。先读它建立全局认知。 |
| 2 | `FRONTEND_SPEC.md` | 前端设计/实现 AI | **前端主文档**：页面信息架构、组件规格、数据模型、状态管理、YAML 编辑校验交互、人物一致性与配图 Prompt 交互、错误/空状态、完整字段级 YAML Schema 草案。 |
| 3 | `FRONTEND_API.md` | 前端 + 后端 | 前后端接口契约：34 个 REST 接口、统一响应信封、错误码、异步任务轮询协议、`AiTask` 示例。 |
| 4 | `DESIGN_REFERENCE.md` | 前端实现 AI | **已交付的视觉/设计系统参考**：设计令牌（色板/字体/间距/圆角）、导航信息架构、已实现的两个页面（首页、剧本工作台）拆解，以及与 SPEC 的差异/补充点。 |
| 5 | `DESIGN.md` | 后端/系统实现（我自己） | 系统与后端开发设计：架构、LLM 接入、AI 流水线、异步任务系统、持久化、校验/修复、部署、里程碑。前端 AI 可不读。 |

## 给前端设计与实现 AI 的一句话指令

> 以 `FRONTEND_SPEC.md` 为实现依据、`FRONTEND_API.md` 为接口对接依据、`FRD.md` 为背景与验收标准；**视觉与设计系统以 `DESIGN_REFERENCE.md` 为准**（该参考来自已交付的首页与剧本工作台原型）。SPEC 文档本身刻意不含视觉风格，视觉决策一律采用 DESIGN_REFERENCE。

## 范围边界

- 面向前端：`FRD` / `FRONTEND_SPEC` / `FRONTEND_API` / `DESIGN_REFERENCE`。
- 面向后端：`DESIGN`（系统/后端实现）。
- 两端共享接口契约：`FRONTEND_API`。

## 关键既定约束（贯穿全集）

- 多项目持久化，支持历史项目、继续未完成项目、恢复进行中的 AI 任务。
- LLM 由后端统一托管（LangChain `ChatOpenAI` + 流式），密钥仅在后端 `.env`，前端不配置 Key。
- 配图 Prompt 采用通用结构化（中英双语 + Negative Prompt），不绑定特定生图工具。
- 剧本结构以 `FRONTEND_SPEC.md` 第十六章「YAML Schema 字段级草案」为单一事实来源（展示/校验/导出同源）。
- 人物一致性通过 id 绑定、visualAnchor、consistencyPrompt、locked、negativePrompt 等机制工程化保证。

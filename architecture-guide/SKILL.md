---
name: architecture-guide
description: 全量 IT 项目架构指导与规范 — 设计/重构/评审三场景判据与流程：依赖规则与边界、分层/六边形/模块化单体/微服务、领域与用例(DDD)、代码组织、集成契约、数据持久化、Web 与框架、测试架构、质量属性、可观测性、演进治理、文档与审查清单；内置默认模板＋项目声明覆盖（.architecture-guide.toml）。用户说新项目架构/搭架子/分层/模块边界、重构/抽接口/拆模块、架构评审/依赖方向检查时使用。
user-invocable: true
---

# architecture-guide — 全量 IT 项目架构指导/规范

> **一句话原则**：**判据来自本 skill，取值来自项目声明**。按任务分级（Tier）裁剪强度，按流程路线**按需加载**知识块——不要全量读 blocks。

## 定位与边界

- **管**：软件架构判据（依赖规则、边界、分层、模块化、领域/用例、代码组织、集成、数据、测试边界、质量属性、可观测性、演进、文档）＋ 三条流程（设计 / 重构 / 评审）＋ 项目架构声明。
- **不管**：任务编排与流水线；知识库体系与文档站；代码风格 lint（交给语言工具）；纯实现细节与琐碎改动（Tier 0，见 §2）。
- **自包含**：不依赖、不提及任何第三方 skill；判据全部在本目录内可溯。
- **来源**：每块带「来源」节 — 权威一手源（著作/标准/官方文档）与《架构整洁之道》**同级**（更有力源可部分覆盖书）；本机实践观察单列、不冒充权威。
- **稳定 ID**：每条判据有 `AG-<块号2位>-<条号2位>`（如 `AG-02-03`），跨块引用与评审报告均用 ID；ID 一旦发布不复用。

## §1 加载路线（必做）

1. 读本文件 → 2. **先判 Tier**（§2）→ 3. 选一条 `flows/` 流程 → 4. **只读**该流程指向的 blocks（按流程步骤的"按需加载"列）。
   - `flows/design.md` — 设计（新项目 / 新模块 / 结构性新功能）
   - `flows/refactor.md` — 重构（结构变更 / 抽接口 / 拆模块 / 迁移遗留）
   - `flows/review.md` — 评审（架构评审 / code review / 质量轮）
   - `references/sources.md` — 权威源索引 · `references/glossary.md` — 术语表 · `TEMPLATE.md` — 项目声明模板
   - `references/architecture-guide.schema.json` — `.architecture-guide.toml` 声明 schema · `references/review-report.template.md` — 评审报告模板 · `references/adr.template.md` — ADR 模板 · `scripts/arch_check.py` — 可选检测器

## §2 任务分级（先做，防过度工程）

| Tier | 例子 | 套用强度 |
|---|---|---|
| **0 琐碎** | typo、日志文案、常量、单行修复 | 直接改；不套层/流程 |
| **1 小改** | 既有 DTO 加字段、复用既有用例的端点、单层内 bug | 尊重既有边界；不加层、不立流程 |
| **2 新功能/模块** | 新 CRUD 功能、新集成、新工作流 | 完整分层＋对应 flow；按需读块 |
| **3 新系统/重大决策** | 新服务、重大架构决策、跨域改造 | 全量判据＋验证＋ADR |

- 不确定时**默认低一档**；用户显式要求可上调。
- **不适用**（明说"不值得付架构税"，别静默过度设计）：一次性脚本、原型、单人维护且无增长计划的工具。

## §3 触发条件

**自动触发**（description 命中）：
- **设计**：新项目/新模块/新服务、搭架子、分层、模块边界、目录结构、"这块该放哪层"、架构风格选型、框架/基础设施采纳的架构影响
- **重构**：结构变更、抽接口/依赖反转、拆模块/拆服务、解循环依赖、遗留改造、引入边界
- **评审**：架构评审、code review 中的分层/依赖问题、质量轮、架构体检、依赖方向/跨层检查

**不触发**：单行 bug 修复、格式/lint 清理、纯实现细节、安全深度审计/压测专项（可提示但不主场）、裸的"帮我写个函数"。

## §4 blocks 索引（16 块，按需读）

| # | 块 | 何时读 |
|---|---|---|
| 01 | `blocks/01-foundations.md` | 需要讲清架构目标/价值/策略与细节/层次/独立性 |
| 02 | `blocks/02-dependency-rule.md` | 定依赖规则/分层边界/跨边界数据/Main/边界成本 |
| 03 | `blocks/03-design-principles.md` | SOLID 架构口径、组件聚合/耦合、I/A/D 度量 |
| 04 | `blocks/04-architecture-styles.md` | 选架构风格（分层/六边形/模块化单体/微服务/事件驱动…） |
| 05 | `blocks/05-domain-and-usecases.md` | 用例分析、尖叫架构、DDD 战略/战术、限界上下文 |
| 06 | `blocks/06-code-organization.md` | 目录与包结构、封装与可见性、模块边界 |
| 07 | `blocks/07-integration-and-contracts.md` | 跨边界数据、API/事件契约、ACL、幂等与 outbox |
| 08 | `blocks/08-data-and-persistence.md` | 数据库是细节、仓储/网关、事务与一致性、ORM |
| 09 | `blocks/09-web-frameworks.md` | Web/框架是细节、DI 与 Main、Humble Object/展示器 |
| 10 | `blocks/10-testing-architecture.md` | 测试边界、测试专用 API、测试金字塔、可测试性 |
| 11 | `blocks/11-quality-attributes.md` | 质量属性（ISO 25010/ATAM 场景）、性能/安全/权衡 |
| 12 | `blocks/12-observability-and-operations.md` | 12-factor、可观测性三信号、SLI/SLO、健康检查 |
| 13 | `blocks/13-evolution-and-governance.md` | 组件抖动、适应度函数、ADR、技术债、遗留演进 |
| 14 | `blocks/14-documentation-and-communication.md` | C4、arc42、ADR 格式、术语表、文档分层 |
| 15 | `blocks/15-scenarios-and-stacks.md` | 场景/技术栈适配（Web/CLI/移动/嵌入式/数据·AI/dbt/K8s Controller/SwiftUI/Rust 工作区/C 跨平台库） |
| 16 | `blocks/16-review-and-enforcement.md` | 评审清单、自动检测工具、度量、评审报告格式 |

> 每块结构：必需节 `判据（AG-ID）` + `来源`；可选节 `现实取舍/例外`、`反面模式`、`实践观察`（无本机证据时省略）。条目以块内为准；本表只做索引。

## §5 项目声明（取值来自这里）

- **项目侧声明**（模板见 `TEMPLATE.md`）：
  - `AGENTS.md` 的 `## 架构` 段 — 人类可读，每轮注入的指针（风格/层/依赖规则/禁止依赖/配置指针）
  - 根目录 `.architecture-guide.toml` — 机器可读：`[project]`（name/style）/ `[layers]` / `[dependencies]` / `[forbidden]` / `[modules]` / `[checks]` / `[adr]`
- **无声明时**：走内置默认模板（Clean Architecture 四层 / 六边形端口适配器 / 分层 / 模块化单体），在输出里标注「未声明（使用默认模板）」并建议补声明。
- 判据与流程读声明；**声明覆盖默认模板**。

## §6 输出与引用约定

- 引用判据写 `AG-<块>-<条>`；评审 finding 四要素：**级别（阻断/建议/提示）＋ 判据 ID ＋ 位置证据（file:line/模块）＋ 建议修法**；不确定项单列，不硬判。
- 权威源冲突：取更权威/更新源并在「来源」节并列溯源；原则与工程实践冲突：写**决策条件**，不写教条。
- 「实践观察」必须标明，不与权威源混写。
- 评审报告模板见 `references/review-report.template.md`；ADR 模板见 `references/adr.template.md`。
- **AG-ID 纪律**：已发布 ID **不复用**；修改判据措辞可保留原 ID；废弃判据**不删除**（在块内标注 `（已废弃→…）` 保留 ID 供溯源）；新增判据**追加**到块末新号。

## §7 边界声明

- 本 skill 只管架构判据/流程/声明；任务编排/流水线、知识库与文档站不在其范围。
- 不依赖、不提及任何外部/第三方 skill；其思想可借鉴但本目录自包含。
- 检测脚本（**可选、非强制**）：`scripts/arch_check.py`（Python stdlib，读 `.architecture-guide.toml`；只做 `layer_violations` / `framework_leaks` / `cycles` 三类高确定性项；按 `[checks]` 开关，error→退出码 1）。非 Python 栈用生态工具（ArchUnit / import-linter / dependency-cruiser / Packwerk / NetArchTest，见 `blocks/16-review-and-enforcement.md`）。

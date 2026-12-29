# ADR-0008：architecture-guide —— 全量 IT 项目架构指导/规范 skill

- 状态：已接受（grilling 16 轮收束，2026-12-29）
- 日期：2026-12-29
- 前序：ADR-0004（agent-pipeline）、ADR-0005（llm-wiki）

## 背景

用户希望把《架构整洁之道》（Clean Architecture）中英双语翻译（GitHub 仓库 zip，43 个 md、约 52.3 万字符、6 部分 34 章＋后记，逐段中英对照）＋ 以往 vibe-coding 项目经验 ＋ 业界惯用经验，融合成一个 IT 项目架构指导/规范 skill。经 grilling 对齐，明确这不是"书的搬运/导读"，而是**面向 agent-llm 的全量架构知识** skill——书只是引子与同级权威源。

## 决策

1. **定位**：设计＋评审双面判据的「判据型」skill；**自包含**，不依赖、不提及第三方 skill（`codebase-design`、`domain-modeling`、`improve-codebase-architecture` 等 magpie 库 skill 不引用，可借鉴思想但发布包独立可用）。触发面：**设计阶段 / 重构阶段 / 评审阶段**自动触发；不做编码全程强制；被动按需查阅随时可用。
2. **名称与结构**：`architecture-guide`（kebab-case，发布 tag `architecture-guide-v0.1.0`）。**三层**：`SKILL.md` 极简路由（触发＋索引）→ `flows/`（设计 / 重构 / 评审 三场景流程）→ `blocks/`（12–17 个功能域知识块，可被多流程复用），按需加载。
3. **取值模型**：内置默认模板（Clean Architecture 四层：Entities / Use Cases / Interface Adapters / Frameworks；六边形、分层、模块化单体等变体）＋ **项目声明覆盖**——判据来自 skill，取值来自项目声明（分层/边界/依赖规则）。
4. **素材与权威性**：
   - **书**：与其它权威源**同级**的引子，可被更好权威源部分覆盖；**蒸馏**为纯技术判据，**按功能域分类、不按章节**；不搬运原文、zip 不入仓（`.tmp/` 已 gitignore；翻译仓 MIT，原书版权另计）。
   - **业界经验**：**全量**（含书未覆盖领域：DDD、模块化单体、可观测性、测试、ADR、C4、12-factor 等），**逐块锚定权威一手源**（著作/官方文档/标准），每块落盘带「来源」节；不做无边界全网扫荡。
   - **本机 vibe-coding 经验**：**文档优先**扫各仓 `AGENTS.md` / `CLAUDE.md` / `docs/adr/` / `docs/` / `.agents/plans`·`reviews` 与 `brain/docs/projects/*.md`，先出素材摘录再蒸馏；**单列为「实践观察」**，不与权威源混写。
   - **补充调研**：阶段①做 GitHub 上成熟架构 skill 调研（`gh`），借鉴结构/设计思路。
5. **内容分级与检测**：判据分「可机械检测族」（依赖方向、框架隔离、循环依赖等结构级低假阳性项）与「启发式/不可测族」（SRP/OCP/LSP/ISP 权衡、边界划分合理性等）；检测小工具**待设计定稿后再评估**（原则：窄、高确定性、按项目声明启用、不强迫全语言），不预设进主流程硬判据。
6. **实施**：**阶段化推进＋双试点验证**——① 素材采集 → ② 设计稿（blocks 清单/索引/流程/声明 schema，交用户审）→ ③ 骨架 → ④ 逐块填充 → ⑤ 试点：`brain`（Python CLI+文档，验设计流程）＋ `tenant`（Java/Vue/Python，验评审/重构与项目声明机制）。计划落 `.agents/plans/self/13-architecture-guide.md`（`.agents/` 不入仓）。

## 影响

- 新增 skill `architecture-guide`（目录首次发布前手动创建 `VERSION` = `0.1.0`；`skills.json` 由 `scripts/gen_skills_json.py` 派生，不手改）。
- 需同步：`AGENTS.md` 清单、`README.md` 索引、`CONTEXT.md` 术语表、`tests/` 回归网（若含 CLI）。
- **弱化书地位**：任何块若无更好来源，才以书为主；凡有更权威/更新的一手源，允许其覆盖本书论述，并在「来源」节并存溯源。
- 不修改、不依赖任何外部/第三方 skill；不新增 MCP；不搬运原书内容入仓。
- 红线沿用仓库约定：不手改 `<name>/VERSION`（首次创建除外）、不 push / 不打 tag / 不 `workflow_dispatch` 发布。

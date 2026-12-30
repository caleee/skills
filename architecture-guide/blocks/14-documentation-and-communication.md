# 14 · 架构文档与沟通

> 何时读：写架构文档/架构图/术语表、设计文档落点时。
> 判据前缀：`AG-14-`

## 判据

- **AG-14-01** **C4 模型**画架构图：Context（系统上下文）→ Container（容器）→ Component（组件）→ Code（代码，按需）；抽象：Person / Software System / Container / Component / Code（嵌套：people → software systems → containers → components → code）；补充图：system landscape、dynamic、deployment；notation/tooling 无关。
- **AG-14-02** **arc42** 作为架构文档模板（12 节：Introduction & Goals、Constraints、Context & Scope、Solution Strategy、Building Block View、Runtime View、Deployment View、Crosscutting Concepts、Architectural Decisions、Quality Requirements、Risks & Technical Debt、Glossary）；按项目裁剪。
- **AG-14-03** **ADR 记录决策**（机制归 `13`，格式模板见本节）：Title/Status/Context/Decision/Consequences。
- **AG-14-04** **术语表 / 通用语言**：领域术语集中一处；与代码/文档用词一致（ubiquitous language）。
- **AG-14-05** **文档分层与按需加载**：根文档只留底线与索引/路由，细节下沉到域/子文档（本机"分级规范索引"模式）；结构即导航。
- **AG-14-06** **派生内容禁手改**：索引/清单/生成的图由工具生成，改真源再重生成（本机：`skills.json`、索引、`stack/*.md`）。
- **AG-14-07** **代码/仓库即文档**：README / AGENTS.md 作为入口；代码里的命名与结构应为自解释。
- **AG-14-08** **对外出口层脱敏**：交付给外部/客户的产物不得带内部编号、决策链接、AI 字样、站外链接；出口层有清洗规则。
- **AG-14-09** 文档随变更更新：改变架构的 PR 要同步更新架构声明/ADR/文档（评审检查项见 `16`）。
- **AG-14-10** **C4 与 arc42 可组合**（C4 FAQ）：Context & Scope → System Context 图；Building Block View L1 → Container 图；L2 → Component 图；L3 → Code 图；C4 只描述静态结构（流程/状态机/领域/数据模型另配 UML/BPMN/ER）；大系统拆成多张同层同故事的简单图。
- **AG-14-11** **arc42 文档要点**：§4 Solution Strategy（核心决策/技术选择/顶层分解/满足质量目标的方法，简短、指向其他节）；§8 Crosscutting Concepts（跨 building block 的共同实践/模式，集中一处支撑概念一致性，按需选主题，**不要覆盖全部**）；§10 Quality Requirements（质量树 + **质量场景**：使用场景 vs 变更场景；短格式 context/source-stimulus/metric；长格式 SEI 八项）；§11 Risks & Technical Debt（按优先级清单＋缓解措施建议）。
- **AG-14-12** **文档质量是交付能力**（DORA *Documentation quality* 核心能力；*Software Engineering at Google* Ch10 Documentation）：文档质量与组织绩效/交付表现相关——文档应可发现、可维护、随代码更新；把文档当工程资产（评审/所有权/模板化），不是事后附件。

## 现实取舍与常见例外

- 小项目不必写 arc42 全文：README（C4 Context+Container 两张图）＋几条 ADR 已够。
- 文档源层（raw 素材）不可变、编译层为结论、出口层为成品（本机三层知识模型）；不要跨层直连。
- 图解与代码的同步难以持续：只保留少量关键图，其余靠结构即导航自动生成。

## 反面模式

- 文档与代码严重漂移（无更新机制）。
- 用手画/贴图代替可版本化的 Markdown/图源代码。
- 只写"是什么"不写"为什么"（缺 Context/Consequences）。
- 对外产物带大量内部决策编号。

## 实践观察（本机，单列）

- 三层知识模型：源层 `docs/raw/` → 编译层 `docs/` → 出口层 `docs/dist/`；目录预算 24；结构即导航（`tz docs nav build` 自动生成侧栏）。
- 根 `AGENTS.md` 只留底线与路由表，子域 `AGENTS.md` 为下一级；文档校验门禁 `tz docs --strict build`（死链即失败）。

## 来源

- 权威源：Simon Brown, *C4 model* — https://c4model.com/
- 权威源：arc42 — https://arc42.org/overview
- 权威源：Martin Fowler bliki, *Architecture Decision Record* — https://martinfowler.com/bliki/ArchitectureDecisionRecord.html
- 书：CH21（架构主题）、CH33（组件架构示例）
- 权威源：C4 FAQ（C4+arc42 组合映射）— https://c4model.com/faq ；arc42 §5 Building Block View — https://docs.arc42.org/section-5/
- 待补：文档即代码工具链
- 权威源：DORA, *Documentation quality* — https://dora.dev/capabilities/documentation-quality/
- 权威源：Google, *Software Engineering at Google* Ch10（Documentation）— https://abseil.io/resources/swe-book/html/ch10.html

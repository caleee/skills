# 13 · 演进与治理（适应度函数 · ADR · 遗留）

> 何时读：讨论架构演进、技术债、ADR 决策记录、遗留系统改造、规则自动化时。
> 判据前缀：`AG-13-`

## 判据

- **AG-13-01** **组件结构无法自上而下设计**：它会随需求变化而"抖动"扩张；要**持续监控循环依赖**并在出现时消除（可能新建组件）。
- **AG-13-02** **适应度函数（fitness function）**：把架构规则变成自动化评估（测试/脚本/静态检查）；演化式架构按增量演进、以适应度函数守底线。**定义**（Richards & Ford, Fundamentals Ch6，引 *Building Evolutionary Architectures*）："Any mechanism that provides an objective integrity assessment of some architecture characteristic or combination of architecture characteristics"；不是新框架，而是现有工具（metrics/monitors/单测库/混沌工程）的新视角；示例＝守护循环依赖的 CycleTest。
- **AG-13-03** **ADR（架构决策记录）**：每份记录一个决策，结构＝Title（单调编号）＋ Status（proposed/accepted/superseded；可加 **RFC** 状态+截止日期）＋ Context（问题与权衡、重要备选）＋ Decision ＋ Consequences（可扩展 Compliance / Notes / Alternatives）；**接受后不编辑**，变更则新 ADR 取代并**双向链接**；Decision 用肯定语气（"we will use …"）；放代码仓（如 `docs/adr/`），Markdown/AsciiDoc，倒金字塔写法。
- **AG-13-04** **何时写 ADR**：粘性/架构级/有备选权衡/影响多人多模块的决策；可逆小决策不写。**architecturally significant**（Nygard）：影响结构、非功能特性、依赖、接口或构建技术的决策。
- **AG-13-05** **变更治理**：决策台账/ADR append-only（修订写"修订 D-xxx"，不改旧条）；共享文档修改前 diff 确认无他人改动。
- **AG-13-06** **技术债显式登记**：写明位置、影响、偿还时机；不要"心照不宣"的临时妥协。
- **AG-13-07** **遗留演进用渐进模式**：Strangler Fig（facade 路由旧新→逐步迁移→下线旧→移除 facade）＋ ACL 保护新模型；不为迁移做"大爆炸重写"。
- **AG-13-08** **迁移需要可拦截/可改旧系统**的支点；不满足时先建支点（数据 CDC/ETL、库级 strangler）或用替代方案。
- **AG-13-09** **版本与发布纪律**：同问题域改动合并版本；未验收不 bump；过程包沿用版本号（实践，见 `12`）。
- **AG-13-10** **治理要低摩擦**：规则用工具自动守（见 `16`），不要靠人工流程仪式；过度流程本身是负担（Shopify 的经验：硬接口规则会增加摩擦与更差设计）。
- **AG-13-11** **演进的工程前提**（Fowler）：快速资源供给、基础监控、快速部署、DevOps 文化；先跑少量服务/小步改动再扩张；别在大规模分布式上第一次试水。
- **AG-13-12** **单体→微服务迁移模式**（Newman）：Strangler Fig（核心）/ UI Composition / Branch by Abstraction / Parallel Run / Decorating Collaborator / Change Data Capture；数据库拆分：过渡（Shared DB→Database View→Database Wrapping Service→DB-as-a-Service Interface）、所有权迁移（Synchronize Data In Application / Tracer Write）、切 schema（Split Table / 外键关系移入代码）、跨库事务→Saga；**增量而非大爆炸**，接受参照/事务完整性破坏与新故障模式。
- **AG-13-13** **遗留代码改造先建安全网**（Feathers）：靠 **Seam Model**（seam＝不改调用点即可改变行为的位置；preprocessing / link / object seam + enabling point）与 **Dependency Breaking Techniques** 让代码可进入测试；区分 **Sensing（感知）** 与 **Separation（分离）**；常用手法 **Sprout Method / Sprout Class / Wrap Method / Programming by Difference**、先写 **characterization test** 钉住现状行为；目标是成本有效处理而非重写。
- **AG-13-14** **架构决策三反模式**（Richards & Ford, Fundamentals Ch19）：**Covering Your Assets**（怕错拖延 → **last responsible moment** + 持续与开发团队协作）；**Groundhog Day**（不给完整理由导致反复重开 → 同时给技术理由与业务理由：成本/上市时间/满意度/战略定位）；**Email-Driven Architecture**（决策只躺在邮件里 → 决策放单一记录处，邮件只通知关心的人并链到该处）。
- **AG-13-15** **弃用/下线（Deprecation）**（Google *Software Engineering at Google* Ch15）：代码是负债；弃用分 advisory（警告无截止）→ compulsory（有截止+执行）；**Warn**（可操作、相关；防 alert fatigue；只防新用法）→ **Migrate**（专职迁移团队 + LSC 批量改 + 渐进 in-place；靠静态分析/运行时日志/演练发现依赖）→ **Remove**（公开打破违规者；**反向防回流**：评审静态分析 + build visibility 白名单）；必须有明确 **process owner** 与专职团队；**design for deprecation from the start**；度量并记录生态成本。

## 现实取舍与常见例外

- ADR 粒度：一决策一文件，宁可短；小决策合并进"常规决定"也可以。
- "适应度函数"不一定自动化：人工清单/评审 checklist 也算低配版；有工具则优先工具。
- Strangler 的 facade 是临时架构：迁移完应移除（或保留为 legacy 适配器并评估成本）。

## 反面模式

- 决策只留在聊天/私有记忆里（信息差＝协作事故）。
- 旧 ADR 直接改内容（stack 历史被抹掉，失去决策溯源）。
- 临时妥协不登记，三个月后没人知道为什么这样写。
- 大重写项目拖一年然后失败。

## 实践观察（本机，单列）

- 决策台账 append-only `D-NNN`，修订用新条目引用旧号；开工前读台账与计划索引；跨 agent "信息差＝事故"。
- 规则工具化：ArchUnit 守卫跨域边界；派生清单禁手改（`skills.json` / 索引由脚本生成）。
- 工具缺口补进既有 CLI（如 `tz`），不新增一次性脚本。

## 来源

- 书：CH14（组件抖动/循环依赖持续监控）、CH16（解耦模式可随演进变化）
- 权威源：Michael Nygard, *Documenting Architecture Decisions* (2011) 经 Fowler bliki 核验 — https://martinfowler.com/bliki/ArchitectureDecisionRecord.html
- 权威源：Neal Ford, Rebecca Parsons, Patrick Kua, *Building Evolutionary Architectures* / fitness functions — https://evolutionaryarchitecture.com/
- 权威源：Microsoft Azure Architecture Center, *Strangler Fig* — https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig
- 权威源：Microsoft Azure Architecture Center, *Anti-Corruption Layer* — https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer
- 权威源：Martin Fowler, *MicroservicePrerequisites* — https://martinfowler.com/bliki/MicroservicePrerequisites.html
- 权威源：Sam Newman, *Monolith to Microservices*（书页/目录）— https://samnewman.io/books/monolith-to-microservices/
- 权威源：Michael Feathers, *Working Effectively with Legacy Code* (2004)（出版社 TOC + GitHub 笔记 Arkham/WEWLC）— https://www.informit.com/store/working-effectively-with-legacy-code-9780131177055 （characterization test 名称见二手书摘，原书页未直接见字）
- 权威源：Mark Richards & Neal Ford, *Fundamentals of Software Architecture* Ch6 治理与适应度函数、Ch19 架构决策/ADR/反模式 — https://github.com/agung-ap/csi-book
- 权威源：Ford/Richards/Sadalage/Dehghani, *Software Architecture: The Hard Parts* (2021)（目录：耦合/模块化/分解/数据所有权/Saga/合约/权衡分析）— https://github.com/nimil/SoftwareArchitecture-TheHardParts
- 权威源：Evans《DDD Reference》Context Mapping/Core Domain — 见 `05` 来源
- 权威源：Google, *Software Engineering at Google* Ch15（Deprecation）— https://abseil.io/resources/swe-book/html/ch15.html

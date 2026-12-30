# 04 · 架构风格与选型

> 何时读：选架构风格（分层 / 六边形 / 模块化单体 / 微服务 / 事件驱动…）或做技术选型时。
> 判据前缀：`AG-04-`

## 判据

- **AG-04-01** 先选**最简单、能支撑当前与可预见演进**的风格；不要因为流行或别人用就上复杂风格。
- **AG-04-02** **MonolithFirst**：新项目先做（模块化）单体，边界稳定后再拆服务；例外＝团队已有成熟微服务经验、或替换式改造边界已明确。
- **AG-04-03** **MicroservicePremium**：微服务自带部署/监控/容错/最终一致性/分布式数据复杂度——除非系统复杂到单体难以管理，否则不付这个溢价。
- **AG-04-04** **六边形 / 端口与适配器**：分清 inside（应用）与 outside（外部世界）；port＝与外部对话的协议 API，由内层定义；adapter＝把 port 翻译成具体技术（一个 port 可多个 adapter：GUI/CLI/测试夹具/HTTP/SQL/mock）；区分 driving（primary）与 driven（secondary）适配器。
- **AG-04-05** **模块化单体**：按业务域分模块（feature-first），模块只经公开接口/DTO 依赖；用静态检查守边界（如 Packwerk 一类）；以 **change locality**（一起改的代码放一起）为代理指标；组件化后仍可把某几个模块抽成独立服务。
- **AG-04-06** **服务 ≠ 架构**：拆服务不等于解耦——「解耦谬论」与「独立开发/部署谬论」：共享数据/行为即耦合，独立部署 ≠ 独立演进；服务内部同样要按依赖规则组件化；架构边界穿透服务，落在服务内部组件上；**进程级**：服务/本地进程可视作组件，高层服务不得包含低层服务的物理信息（URI/端口/协议），服务边界两侧仍守依赖规则；**微服务设计原则**（Fowler）：**smart endpoints & dumb pipes**（逻辑在端点，通信走简单 REST/轻量消息，不用 ESB/编排器）、**design for failure**（预期故障：超时/重试/熔断/隔离）、**products not projects**（团队对服务全生命周期负责）、去中心化治理与数据管理。
- **AG-04-07** **事件驱动 / 事件溯源**：状态变更以事件表达，可只追加（append-only）；把可变性隔离到边界；适合审计/回放/解耦，但要处理一致性与幂等（见 `07`）。
- **AG-04-08** **插件式 / 微内核**：核心业务逻辑独立，外部组件（UI/DB/集成）是插件，可插拔/可替换。
- **AG-04-09** 选型的粘性决策要**写 ADR**（背景、备选、取舍、后果）；可逆的小决策别写。
- **AG-04-10** 风格要**匹配团队规模与组织**：小团队共写单体；多团队并行才需要清晰模块/服务边界（康威定律，见 `01`）。
- **AG-04-11** **上微服务前先具备前提**：快速资源供给（小时级）、基础监控（技术+业务指标/可回滚）、快速应用部署（流水线小时级）、DevOps 文化；建议先跑少量服务在生产学习、再扩张（Fowler, MicroservicePrerequisites）。
- **AG-04-12** **CQRS / 事件溯源只在有具体收益时用**（审计/时间点查询/重放/读写负载不均/单个 Bounded Context）；多数 CRUD 域保持单模型——Fowler：多数 CQRS 应用结果不佳，「很难用好」；Event Sourcing 需接受接口别扭、重放慢、外部系统交互复杂、读端最终一致。
- **AG-04-13** 六边形落地（Garrido de Paz / Cockburn 书 2024）：port 按用途分组、用 **-ing 动词**命名（driver ports＝用例边界/应用 API；driven ports＝SPI）；**每个 port 至少两个 adapter（真实 + mock/测试）**，启动时装配选择；依赖流向 **actor → adapter → port → hexagon**；adapter 全部依赖 hexagon（对称），应用不知道哪个 driver 在驱动它（不对称）；**不是三层架构**（domain/ports/adapters 是误解）；六边形边数无意义；小项目可能「药比病重」，中大型长生命周期受益；实施顺序：mock adapter 先完成 hexagon → 真 driver+mock driven → 真 driven → 全真 e2e。
- **AG-04-14** **事件驱动两种拓扑**（Fundamentals Ch14）：**broker topology**（无中央编排、事件链式触发，高响应/动态控制）vs **mediator topology**（中央编排器控制工作流）；需要控制流程选 mediator，需要高响应与动态处理选 broker。
- **AG-04-15** **风格谱系补充**（Fundamentals Ch9–16/18）：**Pipeline（pipes & filters）**（管道+过滤器，Unix/MapReduce 同源）· **Microkernel（plug-in）**（core system 最小功能 + plugins + registry〔名/数据契约/协议〕）· **Service-Based**（粗粒度 domain services 4–12 个 + 中心共享 DB + 可选 API facade）· **Space-Based**（tuple space + 复制内存数据网格，移除中心 DB 同步瓶颈，高伸缩/弹性）· **Orchestration-Driven SOA**（2000s 企业 SOA/ESB/集中编排，历史风格）；**风格选择高度取决于上下文，无普遍最佳，风格偏好随时间变化**。

## 风格速查

| 风格 | 一句话 | 最小适用 |
|---|---|---|
| 分层（layered） | controller → service → repository 单向依赖 | 普通业务应用，低门槛默认 |
| 六边形（hexagonal） | 内外分离；端口由内定义、适配器在外 | 外部依赖多/想可测试可替换 |
| Clean Architecture（四层同心圆） | Entities → Use Cases → Adapters → Frameworks | 业务规则复杂、要把框架推到最外圈 |
| 模块化单体 | 单部署单元 + 强模块边界 | 中大型单体，预期将来可能拆服务 |
| 微服务 | 独立部署的服务集合 | 已具备分布式工程能力，边界已知 |
| 事件驱动 / 事件溯源 | 事件流驱动状态 | 审计、集成、回放需求 |
| 插件式 / 微内核 | 核心 + 插件 | 多形态客户端/可扩展平台 |




## 现实取舍与常见例外

- 微服务的「独立部署」不等于可独立演进：共享数据/接口契约/运维编排仍是耦合（`microservices.io`、Fowler）。
- 「复用的单元＝发布的单元」：若模块无法独立测试/发布，组件边界就是名义上的。
- 书 CH27：服务内部无组件设计时，同一个横跨型变更要改 N 个服务（Kitty 问题）。

## 反面模式

- 新项目直接按微服务切，边界猜错后拆不动（分布式单体/分布式泥球）。
- 用微服务逃避模块化：单体内先做不好的边界，拆成服务一样烂。
- 只在图上有端口、代码里仍直连具体实现（假六边形）。

## 来源

- 书：CH22（整洁架构：六边形/DCI/BCE）、CH27（服务：宏观与微观）、CH34（四种打包/端口适配器）
- 权威源：Alistair Cockburn, *Hexagonal Architecture* — https://alistair.cockburn.us/hexagonal-architecture/
- 权威源：Martin Fowler, *MonolithFirst* — https://martinfowler.com/bliki/MonolithFirst.html
- 权威源：Martin Fowler, *MicroservicePremium* — https://martinfowler.com/bliki/MicroservicePremium.html
- 权威源：Shopify Engineering, *Deconstructing the Monolith* — https://shopify.engineering/shopify-monolith
- 权威源：microservices.io 模式索引 — https://microservices.io/patterns/index.html
- 权威源：Martin Fowler & James Lewis, *Microservices* (2014) — https://martinfowler.com/articles/microservices.html （定义/特征/缺点/先单体）
- 权威源：Martin Fowler, *MicroservicePrerequisites* (2014) — https://martinfowler.com/bliki/MicroservicePrerequisites.html
- 权威源：Martin Fowler bliki *CQRS* — https://martinfowler.com/bliki/CQRS.html ；*Event Sourcing* — https://martinfowler.com/eaaDev/EventSourcing.html
- 权威源：Juan Manuel Garrido de Paz, *Ports and Adapters Pattern* (2018) — https://jmgarridopaz.github.io/content/hexagonalarchitecture.html
- 权威源：Alistair Cockburn & Juan Manuel Garrido de Paz, *Hexagonal Architecture Explained* (2024)（OpenLibrary 记录；GitHub 示例仓引用）
- 权威源：Mark Richards & Neal Ford, *Fundamentals of Software Architecture*（Ch6 Fitness Functions、Ch19 Architecture Decisions 已核）· *Software Architecture: The Hard Parts* (2021)（目录已核，Ford/Richards/Sadalage/Dehghani）

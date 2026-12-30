# 05 · 领域与用例（Entities · Use Cases · DDD）

> 何时读：做用例分析、划分核心业务逻辑、定限界上下文与领域模型时。
> 判据前缀：`AG-05-`

## 判据

### 业务逻辑的两层
- **AG-05-01** **Entities（业务实体）**：封装**关键业务逻辑**与关键业务数据；不依赖 UI/数据库/框架；可跨应用复用；应是最不常变的部分。
- **AG-05-02** **Use Cases（用例）**：应用相关的业务逻辑；编排实体完成一个应用目标；不得混入 HTML/SQL/框架对象。
- **AG-05-03** **请求/响应模型**是独立、简单、Web 无关的数据结构；**不得引用实体对象**；不得派生框架类型（如 HttpRequest）。
- **AG-05-04** 顶层结构应**尖叫出业务**（Screaming Architecture）：目录/包名反映用例/领域（订单、库存…），而非框架名（spring、controllers、views）。

### 用例分析 → 组件
- **AG-05-05** 先识别**角色**（按 SRP，角色＝变更驱动者）与**用例**；再按角色＋用例把系统分成组件（视图/展示器/交互器/控制器），依赖指向内层策略。
- **AG-05-06** 抽象用例/公共用例（如"查看目录"被两类角色继承）可作为共享组件，但不要为抽象而抽象。

### DDD（战略与战术，架构口径）
- **AG-05-07** **按业务能力/子域**切边界，不按技术横向层（data access、messaging）切；识别 core / supporting / generic 子域并按价值分配建模力度。
- **AG-05-08** **限界上下文（bounded context）**是模型适用的边界：同一个实体（如"无人机/客户"）在不同上下文可有不同模型；同一术语在不同上下文含义可不同。
- **AG-05-09** **通用语言（ubiquitous language）**每个限界上下文一份，代码/文档/对话一致；术语冲突时先统一语言再改模型。
- **AG-05-10** **上下文映射（context map）**要显式：Partnership、Shared Kernel、Customer-Supplier、Conformist、**Anti-Corruption Layer (ACL)**、Open Host Service (OHS)、Published Language (PL)、Separate Ways。
- **AG-05-11** 限界上下文是服务/模块边界的**首选候选**，但不是强制 1:1；边界可随演进重新评估与拆分。
- **AG-05-12** 战术 DDD 作架构约束：Entity、Value Object、**Aggregate（一致性/事务边界）**、Domain Event、Repository（按聚合）、Domain Service；聚合边界通常就是一次事务的边界。
- **AG-05-13** 主动用领域分析定边界、再把**团队所有权对齐到边界**（别让组织图/技术选型被动塑造架构）；一个团队管多个无关上下文、或一个上下文跨多团队 → 重审边界或团队结构（Conway）。
- **AG-05-14** 战术 DDD 的职责边界（Evans）：**Aggregate**＝一致性边界，唯一入口是聚合根；**Repository**＝以通用语言表达的聚合查询接口（隐藏 DB 技术）；**Factory**＝封装复杂聚合/值对象创建；**Domain Event**＝领域专家关心的已发生事实（过去式）。
- **AG-05-15** **Modules 是模型的一部分**：按领域概念命名（用通用语言），高内聚低耦合；不按技术层/团队分工随意切。
- **AG-05-16** **战术 DDD 细则**（MS Learn）：Entity 有身份、按身份判同、**封装行为**（业务规则/状态迁移在实体内，避免贫血领域模型）；**Value Object 默认优先**（无身份、不可变、无副作用方法）；**Aggregate 小而内聚、跨聚合只按 ID 引用、跨聚合用最终一致+领域事件**（不跨聚合一个大事务）；**Domain Service** 跨多个聚合的无状态规则，**Application Service** 编排用例/管事务但不含业务逻辑；跨微服务的 **integration events** 在起源事务提交后异步发布。**原则：微服务不小于一个 aggregate、不大于一个 bounded context。**
- **AG-05-17** **从领域模型推导微服务边界**（MS Learn）：从 bounded context 开始 → 看 aggregates（常是好候选）→ domain services（如协调工作流）→ 非功能需求（团队/数据/技术/扩缩/可用/安全）可拆或合；**验证标准**：单一职责、无 chatty calls、小团队可独立构建、无「必须一起部署」依赖、松耦合、避免数据一致性问题；存疑时**先从更粗粒度开始**（拆小比跨服务重构易）。

## 现实取舍与常见例外

- 团队不懂 DDD 时不必强行全套结构：先用「用例 + 实体 + 上下文映射」的最小集，战术模式按需引入。
- 大而全的领域模型不可取（微软：单个模型服务所有子系统会引入不必要复杂度）。
- 外部系统/遗留语义与领域不同：用 ACL 翻译隔离；语义差异不大时不要塞业务编排进 ACL。

## 反面模式

- 把 JPA Entity 直接当领域实体用（持久化模型与领域模型混同）。
- 用例直接返回 ORM 实体、直接写 SQL。
- 同一个"Customer"模型被三个上下文共用，改一处牵动三家。
- 按技术层建目录（controllers/services/repositories）而说不清业务是什么。

## 实践观察（本机，单列）

- 业务域按 feature-first 分包（`auth`/`tenant`/`org`/`member`/`rule`/`audit`，域内再分层）；跨域只经 `*Query`/`*Service`/DTO，出口返 DTO 不返 entity。
- 垂直切片、一次一功能、"库表先行"。领域/业务术语下沉到设计稿与 `docs/reference/glossary.md`。

## 来源

- 书：CH20（业务逻辑：Entities/Use Cases/请求响应模型）、CH21（尖叫的架构）、CH33（案例分析）
- 权威源：Eric Evans, *Domain-Driven Design* (2003) / DDD Reference PDF（已抽文：bounded context/ubiquitous language/layered architecture/Entities/Value Objects/Domain Events/Services/Modules/Aggregates/Repositories/Factories + Context Map 模式 + Core Domain/Generic Subdomains）— https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf
- 权威源：Microsoft Azure Architecture Center, *Use Domain Analysis to Model Microservices* — https://learn.microsoft.com/en-us/azure/architecture/microservices/model/domain-analysis
- 权威源：Microsoft Azure Architecture Center, *Anti-Corruption Layer* — https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer
- 权威源：Microsoft Azure Architecture Center, *Strangler Fig* — https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig
- 权威源：Vaughn Vernon, *Implementing Domain-Driven Design* (2013, Addison-Wesley)（目录 14 章 + App.A：Domains/Subdomains/BC、Context Maps、Architecture（Hexagonal/SOA/REST/CQRS/ED/Fabric）、Entities/Value Objects/Services/Domain Events/Modules/Aggregates/Factories/Repositories、Integrating BCs、Application）— https://www.informit.com/store/implementing-domain-driven-design-9780321834577
- 权威源：Microsoft Learn, *Tactical DDD* — https://learn.microsoft.com/en-us/azure/architecture/microservices/model/tactical-domain-driven-design
- 权威源：Microsoft Learn, *Microservice Boundaries* — https://learn.microsoft.com/en-us/azure/architecture/microservices/model/microservice-boundaries

# 08 · 数据与持久化

> 何时读：设计/评审数据访问层、仓储/网关、事务边界、ORM 与存储选型时。
> 判据前缀：`AG-08-`

## 判据

- **AG-08-01** **数据库是实现细节**：数据模型很重要，但数据库只是存取工具；表结构/行结构不得向内层渗透。
- **AG-08-02** **领域模型 ≠ 数据库模式**：领域对象不依赖表结构；必要时用映射/转换（数据映射器）。
- **AG-08-03** 用**数据库网关 / 仓储（Repository）**隔离持久化：接口按用例/领域语义命名（如 `getLastNamesOfUsersWhoLoggedInAfter`），实现在适配器/外圈；SQL 限制在外层。
- **AG-08-04** **ORM 是数据映射器**，属最外层谦卑对象；不要让 ORM 基类/注解/Session 进入核心层。
- **AG-08-05** **事务边界**在用例/应用服务层划定（Unit of Work / 事务包装），不散落各层；聚合边界≈事务边界（见 `05` AG-05-12）。
- **AG-08-06** 服务间数据所有权清晰：**Database per Service**（每服务私有持久化，只经自身 API 暴露；用 per-service DB user/授权作技术屏障防绕过）；变体：private-tables-per-service / schema-per-service / database-server-per-service；共享 DB 是强耦合反模式；跨库只读需有理由与边界（本机曾以「服务只写、backend 只读」为过渡）。代价：跨服务事务难（用 Saga）、跨库 join 难（API Composition/CQRS）、多 DB 运维复杂。
- **AG-08-07** 跨服务一致性用 Saga / Outbox / 最终一致（见 `07`），不使用跨库分布式事务。
- **AG-08-08** **性能问题在数据访问层内解决**（索引、查询、缓存、批处理），不让性能担忧反向决定领域结构；若确需突破，记录权衡。
- **AG-08-09** 数据库迁移（版本化 SQL）纳入版本控制，单一迁移源；迁移独立账号/最小权限（本机实践：运行账号仅 DML，DDL 走独立账号）。
- **AG-08-10** 不要在用例层写原始 SQL，也不要在仓储接口里泄漏查询对象/行对象给内层。

- **AG-08-11** **跨服务查询**：**API Composition**（API Composer 调各数据所属服务后内存 join；常由 API gateway 承担；大数据集内存 join 低效）或 **CQRS 物化视图**；**不要跨库 join**。

## 现实取舍与常见例外

- 小项目可让步：直接在服务里用 ORM 而不过度封装（避免为 CRUD 造五层）——但**领域规则复杂**时必须分离。
- ORM 查询对象（如 Criteria/QueryBuilder）可出现在适配器层，不要穿到用例层。
- 数据一致性要求高的场景（金融/库存）Saga 未必够，需业务层面的补偿/对账设计（记录权衡）。

## 反面模式

- Controller/Service 里直接拼 SQL 或直接返回 Mapper/Entity。
- 持久化框架的注解/实体类当领域模型（`@Entity` 满天飞进核心）。
- 迁移脚本手工改库但不入版本控制。
- 用"数据库是细节"为借口忽略数据模型设计本身（书强调：数据模型重要）。

## 实践观察（本机，单列）

- tenant：库表先行（业务表预留 `tenant_id`）；Flyway 迁移源 `db/migration/`，`init/seed/migration` 分层；运行账号仅 DML、迁移账号独立；Boot 4 缺 `spring-boot-flyway` 会静默不迁移（踩坑）。
- 单写者：org 服务只写 org 库，backend 只读（阶段二独立库）。

## 来源

- 书：CH23（数据库网关/数据映射器）、CH30（数据库只是实现细节）、CH17（数据库隐藏于接口后）
- 权威源：microservices.io — Database per Service / Saga / CQRS / Event Sourcing — https://microservices.io/patterns/index.html
- 权威源：Microsoft Azure Architecture Center, *Use Domain Analysis to Model Microservices*（外部系统数据隔离）
- 权威源：Vaughn Vernon《Implementing Domain-Driven Design》（目录 14 章 + App.A）— 见 `05` 来源

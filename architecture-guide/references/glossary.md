# references/glossary.md — 术语表

> 中英对照与一句话定义。按主题分组；拿不准术语时查这里。权威定义以各块「来源」为准。

## 依赖与边界（`02` / `03`）

| 术语 | 中文 | 一句话 |
|---|---|---|
| Dependency Rule | 依赖规则 | 源码依赖只能向内指向更高层策略 |
| Entities / Use Cases / Interface Adapters / Frameworks & Drivers | 业务实体 / 用例 / 接口适配器 / 框架与驱动程序 | Clean Architecture 的典型四层 |
| Port / Adapter | 端口 / 适配器 | 端口是与外部对话的协议 API（内层定义）；适配器把端口翻译成具体技术 |
| Driving (Primary) / Driven (Secondary) Adapter | 主动/被动适配器 | 驱动应用的（UI、测试、CLI）vs 被应用驱动的（DB、外部服务） |
| Partial Boundary | 不完全边界 | 只做部分隔离（省掉独立部署/单向接口/Facade）以控制成本 |
| Main Component | Main 组件（组合根） | 最细节、依赖最多；创建与装配其他组件、移交控制权 |
| Humble Object | 谦卑对象 | 把难测试行为剥离成极简组，其余行为可测 |
| Presenter / View | 展示器 / 视图 | 展示器格式化数据、视图只填充 |
| Database Gateway | 数据库网关 | 用例与数据库间的多态接口（按用例/领域命名） |
| Data Mapper | 数据映射器 | 在对象与数据库记录间搬运数据（ORM 实为此类） |
| Service Listener | 服务监听器 | 把外部服务报文转成内部格式的外圈组件 |
| SOLID | SRP/OCP/LSP/ISP/DIP | 五种设计原则（架构口径见 `03`） |
| REP / CCP / CRP | 复用发布等同 / 共同闭包 / 共同复用 | 组件聚合三原则（张力图） |
| ADP / SDP / SAP | 无依赖环 / 稳定依赖 / 稳定抽象 | 组件耦合三原则 |
| I / A / D | 不稳定性 / 抽象度 / 距主序列距离 | `I=fan-out/(fan-in+fan-out)`，`A=Na/Nc`，`D=|A+I−1|` |
| Deep Module | 深模块 | 小接口、大实现（Ousterhout） |

## 架构风格与选型（`04`）

| 术语 | 中文 | 一句话 |
|---|---|---|
| Clean Architecture | 整洁架构 | 同心圆四层 + 依赖规则 |
| Hexagonal Architecture (Ports & Adapters) | 六边形/端口适配器 | inside/outside 分离，端口内定、适配器外接 |
| Modular Monolith | 模块化单体 | 单体部署 + 强模块边界（可后续抽服务） |
| Microservice Premium | 微服务溢价 | 微服务自带分布式复杂度/成本 |
| MonolithFirst | 单体先行 | 先做（模块化）单体、边界明确后再拆服务 |
| Screaming Architecture | 尖叫的架构 | 顶层结构喊出业务用例而非框架名 |
| Event Sourcing / CQRS | 事件溯源 / 命令查询职责分离 | 状态由事件推导 / 读写模型分离 |

## 领域与 DDD（`05`）

| 术语 | 中文 | 一句话 |
|---|---|---|
| Subdomain (core / supporting / generic) | 子域 | 战略 DDD 的三个子域类别 |
| Bounded Context | 限界上下文 | 一个领域模型适用的边界 |
| Ubiquitous Language | 通用语言 | 每个上下文一份、团队共用的术语 |
| Context Map | 上下文映射 | 上下文之间的关系图 |
| ACL (Anti-Corruption Layer) | 防腐层 | 翻译层隔离外部/遗留语义 |
| OHS / PL | 开放主机服务 / 发布语言 | 上游暴露稳定 API + 共享格式 |
| Aggregate | 聚合 | 一致性/事务边界（战术 DDD） |
| Entity / Value Object / Domain Event / Repository / Domain Service | 实体/值对象/领域事件/仓储/领域服务 | 战术 DDD 构件 |
| Strangler Fig | 绞杀榕模式 | 渐进替换遗留系统 |

## 集成、数据与运行（`07` / `08` / `12`）

| 术语 | 中文 | 一句话 |
|---|---|---|
| DTO | 数据传输对象 | 跨边界传输的简单数据结构 |
| Transactional Outbox | 事务性发件箱 | 事务内写 outbox，异步投递事件 |
| Idempotent Consumer | 幂等消费者 | 至少一次投递下的重复安全 |
| Saga |  saga | 跨服务本地事务序列 + 补偿 |
| Database per Service | 每服务独库 | 各服务独占数据所有权 |
| 12-Factor App | 十二因子 | 配置外部化/无状态/构建运行分离等 |
| Observability | 可观测性 | 从外部理解系统（traces/metrics/logs 三信号） |
| SLI / SLO | 服务级别指标/目标 | 用户视角度量与可靠性目标 |
| Health Check API | 健康检查 | 编排器探活接口 |

## 质量、演进与文档（`11` / `13` / `14` / `16`）

| 术语 | 中文 | 一句话 |
|---|---|---|
| Quality Attribute (ility) | 质量属性 | 非功能需求（性能/可用/可维护…） |
| Quality Attribute Scenario | 质量属性场景 | 来源→刺激→制品→响应→度量 |
| Utility Tree | 效用树 | ATAM 的优先级场景树 |
| ATAM | 架构权衡分析方法 | 评估架构对照质量目标的权衡与风险 |
| ISO/IEC 25010 | 产品质量模型 | 质量特性框架 |
| Fitness Function | 适应度函数 | 自动化评估架构特性/规则 |
| ADR | 架构决策记录 | 短文档：Title/Status/Context/Decision/Consequences |
| C4 model | C4 模型 | Context / Container / Component / Code |
| arc42 | — | 12 节架构文档模板 |
| Tier 0–3 | 任务分级 | 本 skill 防过度工程的强度分级（见 SKILL §2） |

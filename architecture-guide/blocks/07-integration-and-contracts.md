# 07 · 集成与契约（API · 事件 · 集成边界）

> 何时读：设计/评审跨模块、跨服务、外部系统的接口与数据交换时。
> 判据前缀：`AG-07-`

## 判据

- **AG-07-01** 跨边界数据必须是**简单、独立的数据结构**（DTO / 参数 / 值对象）；不得传 Entity / 数据库行结构；不携带违反依赖规则的依赖。
- **AG-07-02** 契约要**显式可查**（OpenAPI / IDL / schema / 文档）；接口描述与实现分离，语言无关。
- **AG-07-03** **版本化 + 向后兼容**：破坏性变更走新版本并按弃用流程；弃用要公告与迁移期。
- **AG-07-04** 外部/遗留系统用 **ACL（防腐层）** 翻译隔离：ACL 只做翻译/校验，不放业务规则或编排；外部模型不渗入领域。
- **AG-07-05** 上下文间集成选关系模式：Open Host Service + Published Language（上游暴露稳定 API/格式）、Customer-Supplier、Shared Kernel、Conformist、Separate Ways（Evans / context map）。
- **AG-07-06** 同步 vs 异步按**耦合与失败模式**选：同步简单但拉长故障链；异步解耦但引入最终一致性与重试/幂等。
- **AG-07-07** 消息/事件消费者必须**幂等**（至少一次投递是常态）；用业务键/去重表/版本号防重。
- **AG-07-08** 写本地数据并要发事件时用 **Transactional Outbox**（事务内写 outbox，投递器异步发）；避免"写了库但事件丢了"。
- **AG-07-09** 跨服务数据一致性用 **Saga / 本地事务序列**，不用分布式事务硬锁；明确补偿动作。
- **AG-07-10** 契约测试（consumer-driven）：消费方发布期望，提供方持续验证，变更早期暴露破坏。
- **AG-07-11** API 设计遵循项目/组织既有规范（Google AIP、Microsoft REST Guidelines、Zalando 等）；统一错误格式与分页约定。
- **AG-07-12** **写操作按幂等设计**（所有 HTTP 方法幂等；POST 用幂等键/Repeatability 头；DELETE 缺失也成功）；长耗时操作（p99 > 1s）走 LRO：`202 + operation-location` + 状态轮询（MS Guidelines）。
- **AG-07-13** **API First**：先写 OpenAPI 描述再实现；契约开放可扩展（客户端必须容忍扩展）；分页**主动提供**（后加是破坏性），列表响应包对象含数组，不返回全量 count；错误用 problem+json/结构化错误体，不暴露栈；**API as a Product**（Zalando）：把 API 当产品经营（消费者视角、文档、变更沟通、产品负责人）。
- **AG-07-14** **版本化**（Zalando / MS / AIP-185）：避免破坏性变更；**三派选一派并保持一致**——**路径/包主版本**（AIP-185：URI 路径首段或 protobuf package 末尾，`v1`、不暴露 minor/patch）· **查询参数 `api-version`**（MS REST：`YYYY-MM-DD`，preview 加 `-preview`、版本不放路径、preview 一年内转 GA）· **媒体类型**（Zalando：禁 URL 版本）；不混用；新旧版本须共存一个过渡窗口；弃用需公告（`Deprecation`/`Sunset` 头〔Zalando〕或 `azure-deprecating` 头〔MS〕，beta 180 天过渡）；预览/通道：`v1beta`/`v1alpha` 通道，或 `X-Goog-Api-Version`。
- **AG-07-15** **分页与错误模型**（Google AIP-158/193）：集合接口**从一开始就支持分页**——`page_size`/`page_token`/`next_page_token`，空 token 是唯一结束信号，token 不透明且不用于鉴权（每次仍鉴权）；错误返回机器可读 code + 人读 message + details（如 `ErrorInfo` 的 reason/domain/metadata），**权限检查先于存在性检查**（无权限 403，有权限才 404）；资源名/集合名遵循资源导向设计（API 不镜像数据库 schema）。
- **AG-07-16** **Saga**（补偿式跨服务事务）：跨服务业务事务建模为**可靠协调的本地事务序列**（异步消息）；实现选 **choreography**（事件链式触发下一步）或 **orchestration**（中心编排器下发命令）；失败用手工设计的**补偿事务**撤销已完成步骤；意识到**失去隔离性**的数据异常（需要 countermeasures）；同步调用方：等响应 / 立即返回 ID 轮询 / 推事件。
- **AG-07-17** **Transactional Outbox 细节**：在同一事务写业务表＋outbox（表或字段）；独立 **message relay** 投递（**transaction log tailing** 或 **polling publisher**）；好处：无 2PC、随提交发布、保序；坑：开发者忘写 outbox、relay 会重复投递 → 消费端必须幂等。
- **AG-07-18** **幂等消费者落地**：专用 `PROCESSED_MESSAGES` 表（主键 `subscriberId + messageID`，事务内先插入，重复插入失败即回滚跳过）或把已处理消息 ID 记在业务实体；幂等含义＝重复处理同一消息结果与一次相同。
- **AG-07-19** **AIP 标准/自定义方法**：Get 响应直接是资源本身（无包装）、路径变量仅 `name`、错误按 `PERMISSION_DENIED` vs `NOT_FOUND`；Update 用 PATCH + **`update_mask`（FieldMask 必填名）**，PUT 全量替换不推荐，`etag` 不匹配 → ABORTED，`allow_missing` 可创建；自定义方法名＝动+名、不含介词、不用标准动词、不含 `Async`，URI 以 `:customVerb` 结尾，GET 读取 / POST 变更。
- **AG-07-20** **AIP 标准方法/兼容性细则**：List（`parent` 必填；`page_size`/`page_token` 必带；`filter`/`order_by` 可选且慎加；`next_page_token` 必填，末页省略；`show_deleted` 显式包含软删）· Create（POST 集合；`{resource}_id` 在请求上；重名 ALREADY_EXISTS；返回资源本身）· Delete（DELETE；无子资源→Empty；有子资源 FAILED_PRECONDITION 除非 `force`；etag ABORTED；不存在 NOT_FOUND）；**AIP-180 兼容性**：允许新增 optional 字段/枚举值；**禁止删改字段/类型、跨文件移动、加入出 oneof、改资源名、改可见语义、改格式/静态默认值/默认值序列化**；string 上限收紧或放宽视为不兼容。
- **AG-07-21** **事件契约**（Zalando §19–21）：事件是接口的正式部分（同 API 治理）——须注册事件类型、声明 owner、schema 用 OpenAPI/proto、语义化版本（semver）；**不在事件中放敏感数据**；消费者须**幂等并容忍重复/乱序**；已发布事件保持向后兼容；区分 **general events**（业务流程步骤，建议显式顺序）与 **data change events**（数据变更，**强制显式顺序** + 默认 hash 分区）。
- **AG-07-22** **BFF / API Gateway**（microservices.io）：外部客户端经 API Gateway（或按客户端类型各一个 **BFF**）访问服务，做路由/聚合/认证/限流/协议翻译；网关与 BFF 是**入口适配器**，不承载业务规则、不成为共享逻辑的耦合点（业务逻辑仍在端点——smart endpoints & dumb pipes，见 `04` AG-04-06）。

## 现实取舍与常见例外

- 内部模块间"直接调用 DTO/接口"即可，不必每个调用都搞 API 网关/事件。
- REST 版本号 vs 仅兼容演进：小范围内可用"只增不删"保持兼容，避免了版本爆炸。
- 事件总线不是默认：跨模块同步调用加 ACL 往往更简单。

## 反面模式

- API 直接暴露 ORM Entity/数据库表结构（行结构越界）。
- 把外部字段名/语义直接写入领域模型（不做 ACL）。
- 发事件与写库不在同一事务/无 outbox（一致性黑洞）。
- 消费者不幂等：重试导致重复扣款/重复通知。
- 无契约文档，靠读代码猜。

## 实践观察（本机，单列）

- 统一响应契约 `{code,message,data}`、分页 `{total,records}`、`X-Trace-Id`；下游接口分 base/view 两层；事件 outbox + 拉取兜底。
- ESB/外部报文入口用机器通道（`X-Api-Key`），原始报文存证 + 幂等前置查（dedup）+ 可重放。

## 来源

- 书：CH18（边界剖析）、CH22（跨边界数据）
- 权威源：Microsoft Azure Architecture Center, *Anti-Corruption Layer* — https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer
- 权威源：Microsoft Azure Architecture Center, *Use Domain Analysis to Model Microservices*（OHS/PL/context map）
- 权威源：microservices.io 模式索引 — https://microservices.io/patterns/index.html （Saga/Outbox/Idempotent Consumer/CQRS/事件溯源/契约测试）
- 权威源：Google API Improvement Proposals — https://google.aip.dev/
- 权威源：Microsoft Azure REST API Guidelines — https://raw.githubusercontent.com/microsoft/api-guidelines/vNext/azure/Guidelines.md
- 权威源：Zalando RESTful API Guidelines — https://opensource.zalando.com/restful-api-guidelines/
- 权威源：OpenAPI Specification v3.2.1 — https://spec.openapis.org/oas/latest.html
- 权威源：Google AIP 1/121/122/158/193 — https://google.aip.dev/1 · https://google.aip.dev/121 · https://google.aip.dev/122 · https://google.aip.dev/158 · https://google.aip.dev/193

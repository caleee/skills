# 12 · 可观测性与运行

> 何时读：设计/评审配置、日志、监控追踪、部署与运行契约（12-factor）时。
> 判据前缀：`AG-12-`

## 判据

- **AG-12-01** **配置外部化**：配置放环境变量/配置中心，不硬编码进代码；配置项集中声明；缺失的必需配置要**启动期失败**（不要静默默认值）。
- **AG-12-02** **无状态进程**：应用进程不依赖本地内存/磁盘做持久状态；状态放后端服务。
- **AG-12-03** **Build / Release / Run 严格分离**：构建产物不可变，发布与环境配置分离；配置变更不改代码。
- **AG-12-04** **Dev/Prod 平价**：环境尽量一致（同样的发布方式、同样的中间件类型），避免"只在生产出问题"。
- **AG-12-05** **日志是事件流**：结构化、单行、带关联 ID（traceId）；应用不管理日志文件轮转（交给运行环境）。
- **AG-12-06** **可观测性三信号**：Traces（分布式追踪，span 树）、Metrics（时间窗口聚合）、Logs（时间戳消息）；日志应挂到 span 或与 trace 关联才有上下文。
- **AG-12-07** 为关键路径定义 **SLI / SLO**（用户视角的度量）；可观测性用于回答"为什么发生"（含未知未知问题），不只是监控告警。
- **AG-12-08** **健康检查 API**（health endpoint）暴露给编排器；**优雅关闭**（disposability）：快速启动、收到信号完成在途请求再退。
- **AG-12-09** **部署可一键化**（deployability）：构建完成即可部署；部署相关细节（Dockerfile/编排/环境变量）版本化入库。
- **AG-12-10** **横切关注点清单化**：时区、traceId 透传（MDC+响应头）、日志格式、健康检查、优雅停机、镜像基座钉版本、Dockerfile HEALTHCHECK。
- **AG-12-11** **错误预算（Error Budget）**（Google SRE）：由 SLO 推导**季度错误预算**（例：99.999% SLO → 允许 0.001% 失败；一次故障失败 0.0002% 查询＝耗 20% 预算）；预算未耗尽正常发布，耗尽 → **冻结发布**/转向稳定性工作（bang/bang control，需 SRE 有叫停权）；用**请求成功率**而非 uptime 度量；不追求 100%；SLI 例：延迟、错误率、吞吐、可用性、正确性、持久性、产出率。
- **AG-12-12** **交付效能度量化**（DORA）：变更前置时间、部署频率、失败部署恢复时间、变更失败率（另加部署返工率）；前三测吞吐、后两测不稳定——用于复盘改进，不作个人卡点。
- **AG-12-13** **监控四黄金信号**（Google SRE）：**Latency**（成功/失败分开统计；慢错误更糟）· **Traffic**（需求：QPS/并发/事务）· **Errors**（显式/隐式/按策略错误率）· **Saturation**（最受限资源饱和度；常在 100% 前退化；尾延迟上升是早期信号）；**症状（哪里坏）优先于病因**；黑盒（用户视角，症状导向）＋白盒（内部指标/日志，预见与调试）；保持监控**简单**（剪掉无用的采集/告警/信号）。
- **AG-12-14** **12-Factor 余项**（1/2/4/7/8/12）：**Codebase**——单一代码库、多份部署（一仓多环境/多实例）；**Dependencies**——依赖显式声明并锁定版本，不依赖系统隐式存在；**Backing services**——数据库/队列/缓存等后端服务按**附加资源**处理（配置注入 URL，可替换）；**Port binding**——应用自包含，端口由环境绑定，不依赖外部服务器容器；**Concurrency**——以**进程模型**横向扩展（无状态进程可复制）；**Admin processes**——一次性管理任务（迁移/修复脚本）与主应用同代码库、同环境运行。

## 现实取舍与常见例外

- 小工具/CLI 不必强上 SLI/SLO 与分布式追踪；按项目体量裁剪。
- 无状态进程的例外（本地缓存、会话粘性）要显式记录代价与恢复方案。
- 健康检查不要泄露敏感信息；探针路径不应触发重依赖。

## 反面模式

- 密钥/环境配置写进代码或 `VITE_*` 打包产物。
- 日志无 traceId，跨服务排查靠猜。
- 启动时缺配置默默用默认值（如缺 Flyway 模块导致"启动不迁移"）。
- 应用自己滚动日志文件、依赖本地磁盘状态。

## 实践观察（本机，单列）

- 本机后端横切清单：JSON 单行日志（MDC traceId）、`X-Trace-Id` 透传与响应头回显、时区 Asia/Shanghai、Actuator health+info、优雅停机、Dockerfile 多阶段 + 基座钉版本 + HEALTHCHECK。
- 版本纪律：未验收不 bump；过程包沿用同一版本号。

## 来源

- 权威源：*The Twelve-Factor App* (Adam Wiggins) — https://12factor.net/
- 权威源：OpenTelemetry, *Observability Primer* — https://opentelemetry.io/docs/concepts/observability-primer/
- 书：CH15（部署/运行目标）、CH16（部署独立性与可一键部署）
- 权威源：Google SRE Book, *Service Level Objectives* — https://sre.google/sre-book/service-level-objectives/ （SLI/SLO/SLA/Error budget）
- 权威源：DORA metrics — https://dora.dev/guides/dora-metrics-four-keys/
- 权威源：Google SRE Book, *Monitoring Distributed Systems* — https://sre.google/sre-book/monitoring-distributed-systems/
- 权威源：Google SRE Book, *Embracing Risk* — https://sre.google/sre-book/embracing-risk/

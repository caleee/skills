# 10 · 测试架构

> 何时读：设计测试策略/测试边界、评审可测试性与测试结构时。
> 判据前缀：`AG-10-`

## 判据

- **AG-10-01** **测试是系统组件**：测试代码属最外圈，始终向内依赖，无组件依赖它；测试要按架构组成来设计，不是附属品。
- **AG-10-02** **测试专用 API**：给测试提供超集接口（可绕过安全/昂贵资源/直接设状态），把测试代码与产品代码解耦。
- **AG-10-03** 防**结构性耦合**：测试不要逐类/逐函数镜像产品结构；按行为/稳定接口测；产品与测试可各自演进。
- **AG-10-04** 测试专用 API 若需高权限，应放在**独立可部署的组件**里，不能混进生产包。
- **AG-10-05** **可测试性设计**：写测试困难通常是架构问题（耦合/缺端口）；改架构而不是给测试开洞。
- **AG-10-06** **测试金字塔**：大量单测（快、测公开行为）→ 适量集成/服务测试 → 少量 E2E（关键旅程）；反模式是 ice-cream cone（大量 E2E/少量单测）。
- **AG-10-07** 高层测试发现的 bug 要补一个低层测试；测试尽量向低层压；删除被低层覆盖的冗余高层测试。
- **AG-10-08** **契约测试**（consumer-driven）：跨服务边界用契约测试守住，不靠全链 E2E。
- **AG-10-09** 通过**依赖注入/端口替换**使用测试替身（数据库网关可替换为内存 fake）；不 mock 被测对象自身。
- **AG-10-10** **测试代码同等待遇**：可读性优先、一个测试一个条件、AAA/Given-When-Then；可重复、快、确定性。
- **AG-10-11** 遗留系统改造先补**特征测试**（characterization test）锁住现有行为；识别 seam 再动手（见 `13` 演进）。
- **AG-10-12** 测试执行分层：本地/CI 只跑受影响测试段，全量留给收尾或 CI（环境性价比，实践）。

## 现实取舍与常见例外

- 测试覆盖率是启发式不是目标：盲目追 100% 与"每类必有测试类"同样有害。
- 集成测试（真实 DB/HTTP）是信心的甜区，别一味只信 mock 单测。
- UI/前端测试可"单元测 UI 组件"，金字塔分层名称（service/component）可按团队定义统一。

## 反面模式

- 测试直接连真实数据库/网络、要 https/外服，跑一次 10 分钟。
- 每个 Controller 一个 `@SpringBootTest`，慢且脆。
- 测试 API 以生产权限暴露在线上。
- 写了单测但全是 mock 验证调用顺序（实现细节耦合）。

## 实践观察（本机，单列）

- Java：service/domain 单测（JUnit5+Mockito+AssertJ，手工 `mock(X.class)` + 构造器注入）＋ 1 个 `@SpringBootTest` 装配冒烟（H2）＋ JaCoCo 三件套阈值 ＋ PIT 变异测试；`mvn -B verify` 全量卡门、本地只跑受影响类。
- 前端：vitest + 测试装配注入 localStorage；`pnpm run gate` 全绿合入；只检查 ESLint 时用 `pnpm exec eslint . --cache`（避免 `--fix` 改源码）。

## 来源

- 书：CH23（谦卑对象与测试性）、CH28（测试边界：测试专用 API、结构性耦合、可测试性设计）
- 权威源：Ham Vocke, *The Practical Test Pyramid* (martinfowler.com, 2018) — https://martinfowler.com/articles/practical-test-pyramid.html
- 权威源：microservices.io — Consumer-side/Consumer-driven Contract Test — https://microservices.io/patterns/index.html
- 权威源：Michael Feathers《Working Effectively with Legacy Code》（seam/characterization test 标注见 `13` 来源）
- 待补：Kent C. Dodds Testing Trophy

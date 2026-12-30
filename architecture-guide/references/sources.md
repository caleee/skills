# references/sources.md — 权威源索引

> 口径：**权威一手源**（著作/标准/官方文档）与《架构整洁之道》**同级**；更有力/更新的源可部分覆盖书。
> 核验：✅ 本仓库整理时 WebFetch 实抓核对（2026-12-29）｜◐ 仅页面/摘要 ｜○ 待补核验条目。
> 每块正文的「来源」节以块内为准；本表做跨块索引与待补清单。

## 时效核查（2026-12-30）

- 分级：🟢 ≤12 个月 · 🟡 1–3 年 · 🔴 >3 年（经典需时代注脚）· ⚪ 长期经典书 · ❓ 待核。
- 关键版本：**ASVS 5.0.0（2025-05-30，5.0.1 计划中）** · **OpenAPI 3.2.1（2026-09-10）** · **AWS WAF 2026-11-16** · **Google Cloud Architecture Framework 2026-10-13** · **Zalando 2026-12-09** · **MS Azure REST API Guidelines 2026-10-30** · **Android 架构 2026-10-05** · **OTel Primer 2026-04-23**。
- 需复核：**Fundamentals 笔记基于 1st ed.(2020)，2025 有第二版 → 对照复核**；ISO 25010 版本号待按正式渠道确认；ISO 42010 未取得（403）。
- 完整时效审计为本地过程材料（不入仓）；本文件只保留结论摘要。

## 按块索引

| 块 | 权威源（核心） |
|---|---|
| 01 基础 | SEI ATAM（质量属性权衡）· **Team Topologies**（4 团队类型/3 交互模式/认知负荷）✅ · 书 CH1/2/15/16/19/21 |
| 02 依赖规则/边界 | Alistair Cockburn, *Hexagonal Architecture (Ports and Adapters)* — https://alistair.cockburn.us/hexagonal-architecture/ ✅ · 书 CH17/18/22/24/25/26/28 |
| 03 设计原则 | John Ousterhout, *A Philosophy of Software Design* — https://web.stanford.edu/~ouster/cgi-bin/aposd.php ◐（deep module）· Fundamentals of Software Architecture（Ch3 LCOM / Ch7 connascence·quantum / Ch10 open-closed layers）✅ · Shopify 模块化单体 ✅ · 书 CH3–14（编程范式/SOLID/组件定义与度量） |
| 04 架构风格 | Fowler *MonolithFirst* ✅ · Fowler *MicroservicePremium* ✅ · Shopify *Deconstructing the Monolith* ✅ · microservices.io patterns ✅ · Cockburn 六边形 ✅ · 书 CH22/27/34 |
| 05 领域与用例 | Eric Evans *DDD* / DDD Reference — https://www.domainlanguage.com/ddd/reference/ ◐ · Microsoft Learn *Use Domain Analysis to Model Microservices* ✅ · MS *Anti-Corruption Layer* ✅ · 书 CH20/21/33 |
| 06 代码组织 | Shopify *Deconstructing the Monolith* ✅ · Ousterhout APoSD ◐ · 书 CH34 |
| 07 集成与契约 | MS *Anti-Corruption Layer* ✅ · MS *Use Domain Analysis*（OHS/PL/context map）✅ · microservices.io（Saga/Outbox/Idempotent/CQRS/Event Sourcing/Contract Test/BFF·API Gateway）✅ · Zalando RESTful API Guidelines（含事件 §19–21）✅ · MS Azure REST API Guidelines ✅ · OpenAPI 3.2.1 ✅ · Google API Improvement Proposals — https://google.aip.dev/ ◐ |
| 08 数据与持久化 | 书 CH23/30 · microservices.io（Database per Service/Saga/CQRS/Event Sourcing）✅ · MS *Use Domain Analysis* ✅ |
| 09 Web/框架 | 书 CH23/26/31/32 · MS *Anti-Corruption Layer* ✅ |
| 10 测试架构 | Ham Vocke, *The Practical Test Pyramid* — https://martinfowler.com/articles/practical-test-pyramid.html ✅ · microservices.io（契约测试）✅ · 书 CH23/28 |
| 11 质量属性 | SEI *ATAM* — https://www.sei.cmu.edu/library/architecture-tradeoff-analysis-method-collection/ ✅ · ISO/IEC 25010 — https://iso25000.com/index.php/en/iso-25000-standards/iso-25010 ◐（部分特征）· OWASP ASVS v5.0.0 — https://asvs.owasp.org/ ✅ · 书 CH15/16 |
| 12 可观测性/运行 | *The Twelve-Factor App* — https://12factor.net/ ✅ · OpenTelemetry *Observability Primer* — https://opentelemetry.io/docs/concepts/observability-primer/ ✅ · 书 CH15/16 |
| 13 演进与治理 | Fowler bliki *Architecture Decision Record*（Nygard 2011）— https://martinfowler.com/bliki/ArchitectureDecisionRecord.html ✅ · *Building Evolutionary Architectures*（fitness function）— https://evolutionaryarchitecture.com/ ✅ · MS *Strangler Fig* ✅ · MS *Anti-Corruption Layer* ✅ · 书 CH14/16 |
| 14 文档与沟通 | Simon Brown, *C4 model* — https://c4model.com/ ✅ · arc42 — https://arc42.org/overview ✅ · Fowler ADR bliki ✅ |
| 15 场景与栈 | 书 CH29（嵌入式）/CH34 · Cockburn 六边形 ✅ · dbt/Kubernetes/SwiftUI/littlefs/GLFW/Tokio 官方文档或示例仓（见块内来源） |
| 16 评审与执行 | Shopify（Packwerk）✅ · Vocke 测试金字塔 ✅ · 书 CH14/28 |

## 二轮补采（2026-12-29 已核，要点入各块「来源」节）

- DDD Reference PDF（Evans 2015，已抽文）：https://www.domainlanguage.com/wp-content/uploads/2016/05/DDD_Reference_2015-03.pdf
- ISO/IEC 25010 完整 9 特性（第 1 页 + ?start=5）：https://iso25000.com/index.php/en/iso-25000-standards/iso-25010
- OWASP ASVS 5.0 验证等级 L1/L2/L3：https://github.com/OWASP/ASVS/blob/master/5.0/en/0x03-What-is-the-ASVS.md
- MS DDD 战术 + 微服务边界：https://learn.microsoft.com/en-us/azure/architecture/microservices/model/tactical-domain-driven-design · .../microservice-boundaries
- MS 多租户 considerations / approaches / tenancy-models：https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/considerations/overview · .../approaches/overview
- Google AIP 1/121/122/131/132/133/134/135/136/158/180/185/193：https://google.aip.dev/1 等（标准方法/自定义方法/分页/错误/兼容性/版本化）
- Feature-Sliced Design：https://feature-sliced.design/docs/get-started/overview
- Android App architecture：https://developer.android.com/topic/architecture
- Google Cloud MLOps：https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning
- Data Mesh（Dehghani 2019）：https://martinfowler.com/articles/data-monolith-to-mesh.html
- Google SRE Monitoring Distributed Systems（四黄金信号）：https://sre.google/sre-book/monitoring-distributed-systems/
- microservices.io API Composition：https://microservices.io/patterns/data/api-composition.html
- Mark Seemann, Composition Root：https://blog.ploeh.dk/2011/07/28/CompositionRoot/
- Sam Newman, Monolith to Microservices：https://samnewman.io/books/monolith-to-microservices/
- Michael Feathers, Working Effectively with Legacy Code：https://www.informit.com/store/working-effectively-with-legacy-code-9780131177055
- Fundamentals of Software Architecture 官网：https://fundamentalsofsoftwarearchitecture.com/
- C4 FAQ（C4+arc42 映射）：https://c4model.com/faq ；arc42 §5：https://docs.arc42.org/section-5/

## 三轮补采（4 项书籍细目，2026-12-29 已核）

- Feathers《Working Effectively with Legacy Code》：InformIT 目录 + GitHub 笔记 github.com/Arkham/WEWLC（seam/sensing-separation/sprout/wrap/TDD）；characterization test 为二手书摘 + 书 TOC（原书页未点名）
- Richards & Ford《Fundamentals of Software Architecture》：Ch6 治理/适应度函数（定义）、Ch19 架构决策/ADR/三反模式（github.com/agung-ap/csi-book 全书笔记 + nikolovlazar 目录）
- 《Software Architecture: The Hard Parts》(2021, Ford/Richards/Sadalage/Dehghani)：目录 15 章（github.com/nimil/SoftwareArchitecture-TheHardParts SUMMARY）
- Cockburn & Garrido de Paz《Hexagonal Architecture Explained》(2024)：OpenLibrary 记录 + Garrido de Paz 2018 文章（github.com/asterkin/bz-taew 引用）
- Vernon《Implementing Domain-Driven Design》(2013)：InformIT 目录 14 章 + Appendix A

## 二次补采（消除少沉淀，2026-12-29 已核）

- Fundamentals of Software Architecture 全书笔记（Ch3/4/5/7/8/10/14/17/20）：https://github.com/agung-ap/csi-book
- C4 abstractions：https://c4model.com/abstractions
- arc42 §4/§8/§9/§10/§11：https://docs.arc42.org/section-4/ 等
- Google SRE *Embracing Risk*（error budget/policy）：https://sre.google/sre-book/embracing-risk/
- microservices.io：Saga / Transactional Outbox / Database per Service / Idempotent Consumer 详页
- Google AIP-131/134/136/185（标准方法 / Update / 自定义方法 / 版本化）：https://google.aip.dev/131 等
- MS Azure Tenancy Models（隔离谱系 / 四种模型 / 托管模型）：https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/considerations/tenancy-models
- Zalando 事件指南（§19–21）：https://opensource.zalando.com/restful-api-guidelines/#events
- 深模块（二手笔记）：https://github.com/gauravahujame/digital-garden/blob/main/content/tech/Deep%20modules.md

## 竞品/精品源（对照，2026-12-29）

- AWS Well-Architected Framework（6 支柱）：https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- Azure Well-Architected Framework（5 支柱）：https://learn.microsoft.com/en-us/azure/well-architected/pillars
- Google Cloud Architecture Framework（6 支柱+跨支柱视角）：https://docs.cloud.google.com/architecture/framework
- Google Cloud 官方架构评审资料：github.com/google/skills
- AWS 官方 Well-Architected 评审资料：github.com/aws/agent-toolkit-for-aws
- 社区对标实践（本地调研材料，不入仓）

## 竞品/精品源 — 第二轮（2026-12-30）

- Azure Architecture Center — Design Principles：https://learn.microsoft.com/en-us/azure/architecture/guide/design-principles/
- DORA Capability Catalog / Loosely coupled teams：https://dora.dev/capabilities/ · https://dora.dev/capabilities/loosely-coupled-teams/
- OWASP SAMM：https://owaspsamm.org/about/
- Software Engineering at Google（TOC / Deprecation）：https://abseil.io/resources/swe-book/html/toc.html · .../ch15.html
- 社区对标实践（第二轮；本地调研材料，不入仓）

## 待补核验清单（剩余）

- Feathers characterization test 一手页码（仅二手）
- 各语言模块系统文档（Java module、Python packages）
- Kent C. Dodds Testing Trophy
- ISO/IEC 42010；文档即代码工具链
- 云厂商数据管线细目（Data Mesh 已覆盖数据架构层面）
- 深模块精确措辞（二手笔记；作者页仅证实书与差异）

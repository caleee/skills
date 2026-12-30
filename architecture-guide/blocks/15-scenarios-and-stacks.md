# 15 · 场景与技术栈适配

> 何时读：项目属于特定场景（Web/服务/CLI/移动端/嵌入式/数据/AI）或已知技术栈，需要默认建议时。
> 判据前缀：`AG-15-`

## 判据

- **AG-15-01** 场景决定默认值，不决定原则：依赖规则/边界/用例/测试边界在各场景通用，本节只给各场景的默认结构与重点。
- **AG-15-02** **后端服务（Java/Spring 类）**：feature-first 顶层业务域 + 横切 common；域内 controller/service/mapper/entity/dto；跨域经 Query/Service/DTO；构造器注入；ArchUnit 一类工具守边界。
- **AG-15-03** **前端（Vue/TS 类）**：`api/request.ts` 唯一请求层、`api/modules/<域>.ts` 与 `views/<域>/` 成对、`types/` 统一类型、`stores/` setup 式、路由守卫；禁在视图拼 URL、禁硬编码样式 token、禁 `v-html`、`VITE_*` 禁密钥。
- **AG-15-04** **Python**：CLI/脚本用 stdlib 优先；包结构 mirror 领域；读写 `--dry-run` 默认、`--apply` 显式；退出码约定；模块导入方向用 import-linter/自检。
- **AG-15-05** **Go**：内部包不暴露 (`internal/`)；接口定义在消费方；main 做装配；领域包不 import 框架。
- **AG-15-06** **移动端 / Swift**：Core 为可测 Package（分层 Model/Imaging/Recognition（协议+实现）/Security/Layout/Persistence）；App 只做 UI 与装配；平台差异优先文件级 filter。
- **AG-15-07** **嵌入式**：分层 软件 / OS / 固件 / 硬件；**HAL**（API 按上层软件需要设计，不暴露硬件细节）、**OSAL**；处理器/OS 是实现细节；面向接口、可替代；用标准类型（`stdint.h`）替代厂商头文件；DRY 条件编译（`#ifdef BOARD_V2` 泛滥）改由 HAL 隔离；整洁的嵌入式架构＝可测试。
- **AG-15-08** **CLI / 库 / SDK**：无 UI；核心逻辑可独立测试；公开 API 面最小化（深模块）。
- **AG-15-09** **数据管线 / AI 应用**：数据契约与 schema 先行；管线分层（ingest / transform / serve）；模型/提示/外部服务当**可替换的适配器**（端口由内核定义）；AI 供应商/模型是细节，不是产品词汇（driver ≠ product vocabulary）。
- **AG-15-10** **小项目/脚本**（Tier 0–1）：不套分层；单文件或简单结构即可；不要为假想扩展造层。
- **AG-15-11** **多租户**（MS Azure）：先定义 tenant（B2B 组织/部门/地区；B2C 消费者/家庭/群组）；是商业决策（业务目标/合规/规模/自动化/SLA）；**tenant 与 deployment（stamp/supertenant）可一对多**（需 tenant→deployment 映射路由）；隔离是**谱系**（全隔离↔全共享；共享靠应用+tenant 标识，隔离靠基础设施），影响安全/成本/性能（噪声邻居）/可靠性/定制响应；模型：**automated single-tenant deployments**（隔离好/无噪声邻居/渐进发布 ↔ 成本高/运维重/跨部署报表难）· **fully multitenant**（成本低 ↔ 隔离/sharding/噪声邻居/变更全量影响/配额上限）· **vertically partitioned**（混合/按地域）· **horizontally partitioned**（共享应用层 + 每租户独立 DB 缓解噪声邻居）；**hosting/managing 模型**：provider-hosted shared / dedicated、provider-managed in tenant subscription、tenant-managed、hybrid-edge；**避免为个别托管模型造永久 fork**；**测试隔离模型**（跨租户泄漏、噪声邻居）。
- **AG-15-12** **前端（Feature-Sliced Design）**：七层 App→(Processes 已弃)→Pages→Widgets→Features→Entities→Shared；层内按业务域切 **slices**、slice 内按技术目的切 **segments**（ui/api/model/lib/config）；**只能 import 严格更低的层**；**同层 slice 间不得互相 import**；App/Shared 无 slice；可增量迁移。
- **AG-15-13** **移动端（Android 官方推荐）**：UI 层（UI 元素 + 状态持有者 ViewModel）／Data 层（按数据类型一个 Repository，聚合多数据源并承载业务逻辑；每个数据源只管一种来源）／可选 Domain 层（use case，跨 VM 复用或复杂业务才加）；原则：SSOT（只由 SSOT 修改、对外不可变）、UDF（状态向下/事件向上）、**不在 app 组件里存数据/状态**（会被系统销毁重建）、少依赖 Android 类、模块少暴露、DI（Hilt）。
- **AG-15-14** **AI/ML 系统（MLOps）**：L0 手工 → L1 ML 流水线自动化（data validation / model validation / feature store / metadata management / triggers）→ L2 CI/CD 流水线自动化（CI 也测数据/schema/模型；CD 交付训练流水线本身；CT 持续训练）；增量推进。
- **AG-15-15** **数据架构（Data Mesh 视角）**：避免集中式数据单体（按管线阶段分解与变化轴正交、中央团队孤岛化）；四原则——领域去中心化（领域自己拥有并 serve 数据产品，source/consumer-aligned/shared 域）、Data as a Product（discoverable/addressable/trustworthy/self-describing/interoperable/secure）、自助平台（域无关、测量 time-to-first-data-product）、联邦治理（全局标准 + 按数据集策略）。
- **AG-15-16** **dbt / 数据建模**：`staging → marts` 分层（`stg_*` → 业务表）；`schema.yml` 的列级测试/描述作**数据契约**（unique/not_null/accepted_values）；源与种子集中管理；`dbt_project.yml` 是配置入口。
- **AG-15-17** **Kubernetes Controller / Operator**：标准 `informer + workqueue + reconcile`（`processNextWorkItem → syncHandler`，幂等 reconcile）；CRD types 在 `pkg/apis`，**生成代码（clientset/informers/listers）与手写逻辑分离**并用 codegen verify 守护；勿手改生成代码。
- **AG-15-18** **SwiftUI / Apple 多平台**：领域/状态放独立 **Swift Package**（`Package.swift`，可单测），App 只做视图与平台胶水；Widgets/扩展独立 target；示例仓停更信号要纳入时效判断。
- **AG-15-19** **C 跨平台/图形/嵌入式库**：公有头（`include/.../x.h`）与私有头（`internal.h`）分离；跨平台后端用**函数指针表/回调结构**（如 `_GLFWplatform`、`lfs_config`）作依赖反转；条件编译/build-tag 变体集中隔离。
- **AG-15-20** **Rust 工作区/库**：workspace 拆 crates（core/macros/stream/util/test 等）；**feature flags 作编译期能力边界**（`default=[]`、`full` 显式列）；集成测试独立目录；crate 依赖按能力单向（matcher→searcher→printer→cli）。
- **AG-15-21** **Skill 集合 / 文档型单仓（包式发布）**：无 import 级分层边界（包间零代码依赖）时，**边界＝发布单元**——每包 `<pkg>.md + <pkg>/ + VERSION` 自包含、可独立打包；用**派生清单**（如 `skills.json`）＋结构测试锁「包结构完整 / 根索引同步 / 架构声明 `[modules]` 同步」作**适应度函数**，不强上 AST 层检查（`[checks]` 关）；人工根索引（README/AGENTS 表）与派生清单并存时须由测试锁一致，防漏登漂移。

## 技术栈默认分层映射（简表）

| 栈 | 默认建议 | 主要参考 |
|---|---|---|
| Java / Spring | 业务域包（feature-first）＋域内分层；common 横切；构造器注入；配置全 `${}` 占位 | AG-15-02 / 本机 V2/V3 |
| Vue / TS | views↔api modules 成对；唯一请求层；类型集中于 `types/`；tokens 主题 | AG-15-03 / 本机 V7 |
| Python | 领域包 + 适配器；stdlib 零依赖 CLI；dry-run 默认 | AG-15-04 |
| Go | `internal/` 守边界；接口在消费方；main 装配 | AG-15-05 |
| Swift / 移动 | Core Package（可测）＋ App 壳（UI/装配） | AG-15-06 / 本机 V9 |
| 嵌入式 | HAL/OSAL 分层；可测试优先 | AG-15-07 / 书 CH29 |
| dbt / SQL | staging → marts；schema.yml 测试/文档作数据契约 | AG-15-16 |
| Kubernetes Controller | informer + workqueue + reconcile；生成代码与手写分离 | AG-15-17 |
| SwiftUI / Apple 多平台 | 领域包（Swift Package）＋ App 视图壳；扩展独立 target | AG-15-18 |
| C 跨平台 / 图形库 | 公有/私有头分离；平台后端函数指针表（vtable/HAL） | AG-15-19 |
| Rust 工作区 / 库 | workspace 拆 crates；feature flags 作编译期边界 | AG-15-20 |
| Skill 集合 / 文档型单仓 | 边界＝发布单元；派生清单＋结构/索引同步测试作适应度函数 | AG-15-21 |

## 反面模式

- 跨场景照搬：把 Java 的多层模板硬套进 50 行脚本；或反过来，在大型多团队项目里全靠"约定"不设边界。
- 前端视图里直连 axios/拼 URL/散写主题色。
- 嵌入式代码里 `#ifdef BOARD_*` 到处飞、直接在业务里操作寄存器。

## 实践观察（本机，单列）

- 本机栈：tenant（Java/Maven + Vue/TS + Python）、本机知识库 CLI（Python stdlib）、forge（Go + 零构建 Vue CDN，工具以 `definition.json` 自动发现/通用渲染——插件式）、papr（Swift Package Core + App）、skills（文档型单仓，AG-15-21 来源：2026-12-30 自评审——无 import 边界时用清单/结构/索引同步测试代守边界，`[checks]` 关）。

## 来源

- 书：CH29（整洁的嵌入式架构：HAL/OSAL/stdint.h/DRY 条件编译）、CH34（代码组织）
- 权威源：Alistair Cockburn, *Hexagonal Architecture* — https://alistair.cockburn.us/hexagonal-architecture/
- 权威源：Microsoft Azure Architecture Center, *Architect Multitenant Solutions on Azure* — https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/overview
- 权威源：Feature-Sliced Design — https://feature-sliced.design/docs/get-started/overview
- 权威源：Android 官方 App architecture — https://developer.android.com/topic/architecture
- 权威源：Google Cloud MLOps — https://docs.cloud.google.com/architecture/mlops-continuous-delivery-and-automation-pipelines-in-machine-learning
- 权威源：Data Mesh（Zhamak Dehghani, 2019）— https://martinfowler.com/articles/data-monolith-to-mesh.html
- 权威源：Microsoft Learn, *Tenancy Models for a Multitenant Solution* — https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/considerations/tenancy-models
- 权威源：dbt docs — https://docs.getdbt.com/ （staging→marts 分层/测试/文档）
- 权威源：Kubernetes sample-controller — https://github.com/kubernetes/sample-controller （informer/workqueue/reconcile 与 codegen 分离）
- 权威源：Apple Developer, *SwiftUI* — https://developer.apple.com/documentation/swiftui
- 权威源：littlefs — https://github.com/littlefs-project/littlefs ；GLFW — https://github.com/glfw/glfw （HAL/平台后端函数指针）
- 权威源：Tokio — https://github.com/tokio-rs/tokio （workspace crates / feature flags）
- 实践观察（本机，单列）：AG-15-21 来自 2026-12-30 skills 仓自评审（文档/包型单仓，无 import 边界）

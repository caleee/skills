# 16 · 评审与执行（检查清单 · 自动检测 · 度量）

> 何时读：每次架构评审（`flows/review.md` 的主入口）、把架构规则变成可执行检查时。
> 判据前缀：`AG-16-`

## 判据

- **AG-16-01** **评审按改动面裁剪**（Tier 0–3，SKILL §2）：只查被触碰的结构与边界；不要把 Tier 3 的全量清单套到 Tier 0/1。
- **AG-16-02** 评审 finding 必须带：**级别（阻断/建议/提示）＋ 判据 ID（AG-xx）＋ 位置证据（file:line/模块）＋ 建议修法**；无证据不下判断，不确定项单列。
- **AG-16-03** **不重开既定决策**：项目声明/ADR 已明确的取舍（如"不追求域间无环"）不重复争论，除非前提变了。
- **AG-16-04** **评审清单（按需下钻）**：
  - 依赖方向/分层违规/循环依赖/禁止依赖 → 02、03
  - 跨边界数据（Entity/行结构泄漏、DTO 缺失）→ 02、07、08
  - 框架污染（注解/基类/SDK 进核心）→ 09
  - 模块边界/内聚/变更轴 → 01、05、06
  - 测试边界/可测试性/结构性耦合 → 10
  - 质量属性风险（配置缺失/可观测性/安全最小项）→ 11、12
  - 文档/ADR/声明是否随变更更新 → 13、14
- **AG-16-05** **把规则变成工具**：能用生态工具守的边界就配规则——Java: ArchUnit；Python: import-linter；JS/TS: dependency-cruiser（或 eslint-plugin-boundaries）；Ruby: Packwerk；.NET: NetArchTest。工具配置与项目声明（`.architecture-guide.toml`）一致。
- **AG-16-06** **度量作线索不作红线**：I（不稳定性）/ A（抽象度）/ D=|A+I−1|（距主序列）用于定位可疑组件（如靠近痛苦区 (0,0)），不要卡门。
- **AG-16-07** **可选检测脚本**：本 skill 提供 `scripts/arch_check.py`（Python stdlib AST，读 `.architecture-guide.toml`；只做高确定性三类：`layer_violations` / `framework_leaks` / `cycles`；按 `[checks]` 开关启用，**非强制**）。非 Python 栈用生态工具（下表）；不用脚本也可按评审清单人工/工具检查。
- **AG-16-08** **评审要看声明是否缺失**：未声明项目按默认模板评，并在报告里标「未声明（使用默认模板）」，建议补 `.architecture-guide.toml`。
- **AG-16-09** **结构评审与代码风格分离**：命名/格式/复杂度交语言 lint；架构 finding 只谈依赖、边界、数据流、可测性、质量属性、演进风险。
- **AG-16-10** **只报高价值项**：同类问题合并为一条（列出位置清单）；不让报告被低价值项淹没。（评审操作约定，经验）
- **AG-16-11** **来源时效**：引用外部规范/指南/标准时须**注明版本或核查日期**；**易变源**（标准、云文档、API 指南、AIP）>12 个月未复核或已有新版 → 先复核再引；**经典书籍**不因旧而弃但须注时代背景（缺失主题由 WAF/云指南/标准等现代源补位）；二手笔记标二手并看最近提交。

## 自动检测工具映射

| 语言/生态 | 工具 | 守什么 |
|---|---|---|
| Java | ArchUnit | 层/包依赖方向、禁止依赖、注解/类不得出现 |
| Python（内置可选） | `scripts/arch_check.py` | `[layers]/[dependencies]` 跨层违规、`[forbidden]` 框架泄漏、`[modules]` 模块级环或文件级环（读 `.architecture-guide.toml`） |
| Python | import-linter | 分层 import 规则、禁止模块 import |
| JS/TS | dependency-cruiser / eslint-plugin-boundaries | import 方向/禁止跨层/循环 |
| Ruby | Packwerk | 常量引用/组件边界 |
| .NET | NetArchTest | 依赖方向/命名规则 |

> 以上工具文档均已本轮实抓核验（2026-12-29）：ArchUnit — https://www.archunit.org/userguide/html/000_Index.html （含 `layeredArchitecture` / `onionArchitecture` / `slices().beFreeOfCycles()` / `modules()` / `FreezingArchRule` 渐进冻结）；import-linter — https://import-linter.readthedocs.io/en/stable/ （`.importlinter` INI，类型：Forbidden/Protected/Layers/Independence/Private modules/Acyclic siblings/Custom）；dependency-cruiser — https://github.com/sverweij/dependency-cruiser （`forbidden` 规则 path/pathNot、cycles、`--init`）；NetArchTest — https://github.com/BenMorris/NetArchTest （流式 Types/Predicates/Conditions、Policy）；Packwerk — https://github.com/Shopify/packwerk （只检静态常量引用，接受少量假阴性；`bin/packwerk init`）。

## 机械初筛命令示例（grep 级，仅初筛；最终以 AST/工具为准）

> 机械校验（Verify Mechanically）：按项目声明（`.architecture-guide.toml` 的层/禁止依赖）调整路径与模式。grep 有假阳/假阴，结果只作线索，不直接当 finding 证据。

```bash
# ① 核心层反向引用外层（Java：domain 包 import adapter/infra —— 按声明改包名）
grep -rnE '^\s*import\s+.*\.(adapters?|infrastructure|infra)\.' src/main/java/ --include='*.java' | grep -i '/domain/'
# ② 核心层引入框架（Python：domain 目录 import web/orm 框架）
grep -rnE '^\s*(from|import)\s+(fastapi|django|flask|sqlalchemy|requests)' src/domain --include='*.py'
# ③ 跨层直调：controller 直接引用 mapper/repository 实现
grep -rnE '(Mapper|RepositoryImpl|Jdbc|Sql)' src/main/java/ --include='*Controller.java'
# ④ 循环/跨模块引用线索：业务域 A 引用业务域 B 的内部实现（entity/mapper/web）
grep -rnE '^\s*import\s+.*\.(entity|mapper|web)\.' src/main/java/ --include='*.java'
```

## 常见症状排障表

| 症状 | 根因（候选判据） | 修法 |
|---|---|---|
| 用例测试必须起数据库/网络 | 用例依赖具体仓储实现（AG-02-03） | 端口/接口 + 内存 fake（AG-09-07、AG-10-09） |
| 层间循环 import | 依赖未反转/层边界不清（AG-03-07、AG-02-03） | DIP 反转或抽新组件；工具（ArchUnit/import-linter/pydeps）检出环 |
| 领域实体里出现框架 decorator | 框架污染核心（AG-09-03） | 移出到适配器/代理；核心只留纯领域对象 |
| 所有逻辑都在 controller 里 | Web 层写业务（AG-09-06） | 抽取 use case/应用服务（AG-05-02） |
| 值对象校验报错太晚/不一致 | 校验边界不清（AG-05-16、AG-07-01） | 值对象构造期校验；跨边界 DTO 校验（shared validation） |
| 跨 bounded context 上下文串味 | 模型共享/上下文边界不清（AG-05-08/09） | bounded context 隔离 + ACL/context map |

> 症状表只作**定位线索**，判定仍按对应 AG 判据与证据。

## 评审报告格式

按 `references/review-report.template.md` 输出：开头**覆盖度声明**（范围/已覆盖/未覆盖/是否 PARTIAL），随后结论摘要与「阻断 / 建议 / 提示 / 不确定」分区。

## 实践观察（本机，单列）

- Java ArchUnit 守卫（`common` 不依赖业务域；跨域只经 `*Query/*Service/dto`）已在 `mvn verify` 卡门；"不追求域间无环"已入规范。
- 门禁过重会反噬：全量测试留 CI，本地只跑受影响测试类；规范本身分层索引、按需加载。

## 来源

- 书：CH14（组件度量/主序列）、CH28（测试边界）
- 权威源：Shopify Engineering — https://shopify.engineering/shopify-monolith （Packwerk 守组件边界）
- 权威源：Ham Vocke, *The Practical Test Pyramid* — https://martinfowler.com/articles/practical-test-pyramid.html
- 权威源（已实抓核验）：ArchUnit / import-linter / dependency-cruiser / NetArchTest / Packwerk（见上文工具映射注）

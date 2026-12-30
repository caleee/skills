# 06 · 代码组织与模块化

> 何时读：定目录/包结构、封装与可见性、模块边界、文件归属时。
> 判据前缀：`AG-06-`

## 判据

- **AG-06-01** 代码组织必须**映射依赖规则**：目录/包结构应与层或模块边界一致；看不懂结构就判不出违规。
- **AG-06-02** 四种基本组织：**按层封装**（水平）、**按功能封装**（垂直）、**端口与适配器**（domain 内 / infrastructure 外）、**按组件封装**；**顶层分区**（Technical vs Domain，Fundamentals Ch8）：技术分区（layered）vs 领域分区（modular）；选择依据是变更原因与边界（不是团队习惯）。
- **AG-06-03** **封装必须真生效**：若所有类型都是 public，四种风格在语法上没区别、包只是文件夹；要用语言的访问控制/模块系统（包内可见性、Java 9 module、OSGi 等）或工具规则来守边界。
- **AG-06-04** 模块/业务域必须有**公开入口**：跨模块只经公开接口、Query/Service、DTO、值对象/枚举；**禁止**跨域依赖他人 `entity`/`mapper`/`web` 等内部实现。
- **AG-06-05** 模块内分层：域内再分 controller/service/mapper/entity/dto（或等价层），层间单向依赖。
- **AG-06-06** 共享内容（validation/util）放在**被依赖方明确归属的公共模块**，不要复制到各处；对公共模块加反向依赖规则（业务域不得被公共模块依赖，参考本机 `common` 规则）。
- **AG-06-07** 目录规范写进项目声明/域规范；**新增/删除目录同步更新**（结构与文档一致）。
- **AG-06-08** 垂直切片命名成对：如前端 `views/<域>/` 与 `api/modules/<域>.ts` 同名成对；业务按域分目录而不是大杂烩目录。
- **AG-06-09** 文件/目录粒度：一个文件一个主要概念；过大的"上帝文件"应拆分；过碎的"一文件一个函数"要合并（按深度/内聚判断）。（经验判断，非权威源）
- **AG-06-10** 物理边界（单仓/多仓、大仓/小仓）按团队协作与发布节奏定；仓边界不等同于架构边界；判据是能不能独立开发/发布。
- **AG-06-11** **松耦合团队架构检验**（DORA *Loosely coupled teams*）：大设计变更无需外部批准 · 无需细粒度跨团队协调 · 可按需独立部署（不依赖上下游）· 无需共享集成环境即可测试 · 工作时段部署低停机；实施：渐进演进（strangler）不重写 · 按阶段选原型（单体/微服务无普适最佳）· 跨职能团队 + Inverse Conway Maneuver · test doubles + contract testing · 蓝绿/滚动+向后兼容迁移 · API 同时支持 ≤2 版本/迁移窗口 ≤6 个月/退役返回 `410 Gone`；服务候选五问（单一业务功能/最小交互/独立 build-scale-deploy/轻量通信/技术自由）；度量：需外部批准的变更占比、需协调的部署占比、无共享环境可验证占比、handoff 次数等。
- **AG-06-12** **Monorepo 工作区边界**：`apps/* → packages/*` 单向（apps 依赖 packages，不反向）；package 间经 `workspace:*`/公开 exports，不深引内部路径；工具配置抽 `tooling/` 共享；生成代码（codegen 产物）与手写分离、可重新生成不手改；用 dependency-cruiser / eslint-plugin-boundaries 等守住（AG-16-05）。

## 现实取舍与常见例外

- 按层 vs 按功能没有绝对正确：小项目按层可接受；中大型优先 feature-first + 域内分层。
- 语言不支持严格封装（Python/JS 的弱私有）时，用约定（公开入口文件 `__init__`/index、lint 规则、目录 ACL）替代。
- 大仓双轨（大仓管文档、小仓管交付）是物理组织，不影响代码内的依赖规则。

## 反面模式

- 所有 public + 任意 import 跨层（组织风格形同虚设）。
- 跨域直接调对方的 mapper/SQL 或 entity。
- 新建目录不更新规范，规范与实际结构漂移。
- 公共 util 模块反向依赖业务域（common 依赖 tenant）。

## 实践观察（本机，单列）

- Java 后端：顶层业务域 + 横切 `common`，域内分层；ArchUnit 守卫跨域边界；"common 不得依赖任何业务域"。
- 前端：`src/api/request.ts` 唯一 axios 实例、`api/modules/<域>.ts` 与 `views/<域>/` 成对、统一 `types/api.d.ts`、组件 PascalCase、测试与源码 colocate。
- 规范以「分级规范索引」组织：根只留底线与路由，细节下沉。

## 来源

- 书：CH34（拾遗：按层/按功能/端口适配器/按组件封装 + 封装/public 警告）
- 权威源：Shopify Engineering, *Deconstructing the Monolith* — https://shopify.engineering/shopify-monolith
- 权威源：John Ousterhout, *A Philosophy of Software Design* — https://web.stanford.edu/~ouster/cgi-bin/aposd.php （深模块/复杂度）
- 待补：各语言模块系统文档（Java module、Python packages）
- 权威源：DORA, *Loosely coupled teams* — https://dora.dev/capabilities/loosely-coupled-teams/

# 09 · Web 与框架（实现细节 · DI · 谦卑对象）

> 何时读：涉及 Web 层职责、框架集成边界、依赖注入/装配、展示器/视图时。
> 判据前缀：`AG-09-`

## 判据

- **AG-09-01** **Web 是实现细节**：Web 只是 GUI 的一种、I/O 设备；核心业务不因交付形式（Web/CLI/桌面/API）而改。
- **AG-09-02** **框架是实现细节**：把框架放最外圈当插件用；不围绕框架组织架构（目录/基类/主流程不由框架主导）。
- **AG-09-03** 框架**注解/基类/SDK 不进核心**：业务对象不出现 `@Autowired`/`@Entity`/框架基类等；需要时用代理对象/适配器包裹。
- **AG-09-04** **组合根 / Main 组件**（AG-02-08）：依赖注入框架只负责在启动装配层组装对象；业务对象用构造器注入、显式依赖；单实现不抽象接口（避免投机抽象）。
- **AG-09-05** **依赖方向**：框架只依赖核心（核心定义端口）；任何"核心依赖框架"都是违规。
- **AG-09-06** Web 层（Controller/Handler）只做：解析请求 → 调用例 → 格式化响应/错误；不写业务规则、不直接调 repository、不含 SQL。
- **AG-09-07** **Humble Object 模式**：把难测试行为（GUI、DB、服务监听器）剥离成极简"谦卑"组，其余可测：
  - 展示器（Presenter）格式化数据 → 视图（View）只填数据不做处理；
  - 数据库网关/数据映射器 → 谦卑；
  - 服务监听器（Service Listener）把外部报文转成内部格式 → 谦卑。
- **AG-09-08** 跨边界的响应结构用**内层的数据结构**（不把外层框架对象穿进内层）；Presenter 返回 ViewModel。
- **AG-09-09** 接受框架的"单向婚姻"（不对称依赖）：采用前评估退出成本、框架是否违反依赖规则、演进方向；标准库类无法避免但应是主动选择。
- **AG-09-10** **组合根（Composition Root, Seemann）**：全应用**唯一**的模块装配位置，尽量靠近入口（Main）；**只有应用有组合根**（库/框架没有）；DI 容器只允许在组合根被引用（Register–Resolve–Release），其他模块不得引用容器；禁止模块自行注册到共享容器；从应用代码解析服务＝Service Locator 反模式。

## 现实取舍与常见例外

- 大多数 Spring/Spring Boot 项目在注解使用上做不到 100% 纯净：划分**核心域禁止注解**、**适配层可少量注解**，比全盘教条可行；把注解集中到最薄的外层。
- "DI 容器"本身也是工具：使用它但别让业务代码知道容器存在（`@Autowired` 字段注入 vs 构造器注入）。
- 动态语言/函数式框架（FastAPI 依赖注入不要求类注解）约束不同，可按等价目标判断（核心不 import 框架）。

## 反面模式

- Controller 里 `if (业务规则) …` + 直接调用 Mapper。
- 领域实体带 JPA 注解、继承框架基类。
- Web 层返回 ORM entity（导致懒加载/序列化问题）。
- 框架升级牵连整个核心层改动。

## 实践观察（本机，单列）

- 前端用统一请求层（唯一 axios 实例）、统一响应契约 `{code,message,data}`、主题 token 禁硬编码色值、禁 `v-html`、`VITE_*` 禁放密钥。
- 后端横切清单化：traceId 透传（MDC+响应头）、时区/Jackson 格式、不配 CORS（nginx 同源）、Actuator health/info、优雅停机、Dockerfile HEALTHCHECK。
- 鉴权用 `AuthProvider` 端口 + 多实现（local/sso/super）按配置切换（本机多 Provider 架构）。

## 来源

- 书：CH23（展示器与谦卑对象/数据库网关/数据映射器/服务监听器）、CH26（Main 组件）、CH31（Web 是实现细节）、CH32（应用程序框架是实现细节）
- 权威源：Microsoft Azure Architecture Center, *Anti-Corruption Layer*（外部集成翻译层）
- 权威源：Mark Seemann, *Composition Root* (2011) — https://blog.ploeh.dk/2011/07/28/CompositionRoot/

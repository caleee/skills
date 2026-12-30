# TEMPLATE.md — 项目架构声明模板

> 判据来自 `architecture-guide` skill；本模板只给**取值**。把下面两块写进目标项目：
> ① `AGENTS.md` 的 `## 架构` 段（人类可读、每轮注入的指针）；② 根目录 `.architecture-guide.toml`（机器可读）。
> 声明整体可选：不写 `.architecture-guide.toml` 就走内置默认模板，评审/设计输出里标注「未声明」。写了配置文件则 `[project].name` 必填。

## ① `AGENTS.md` 声明段（复制到项目 AGENTS.md）

```markdown
## 架构（architecture-guide 声明）

> 判据来自 `architecture-guide` skill，本节只给本项目的取值（模板见 skill 的 `TEMPLATE.md`）。

- **风格**：<clean | hexagonal | layered | modular-monolith | microservices | custom：…>
- **层（由内到外）**：<domain → application → adapters → infrastructure>
- **依赖规则**：<依赖只向内；跨模块/跨域只经 Query/Service/DTO；…>
- **禁止依赖**：<domain 层禁框架/ORM；application 层禁 Web 框架；…>
- **机器可读配置**：`.architecture-guide.toml`
- **决策记录**：<docs/adr/ 或项目既有台账>
```

## ② `.architecture-guide.toml`（复制到项目根目录）

```toml
[project]
name = "<项目名>"
style = "layered"            # clean | hexagonal | layered | modular-monolith | microservices | custom

# 逻辑层 → 源码路径（glob）；顺序即由内到外
[layers]
domain         = ["**/domain/**"]
application    = ["**/application/**"]
adapters       = ["**/adapters/**"]
infrastructure = ["**/infra/**", "**/config/**"]

# 允许依赖（from → 允许的 to）；只写允许项，未列即视为违规
[dependencies]
domain         = []
application    = ["domain"]
adapters       = ["application", "domain"]
infrastructure = ["application", "domain"]

# 层内禁止的第三方/框架（import 前缀或类名模式）
[forbidden]
domain         = ["org.springframework", "jakarta.persistence", "fastapi", "django", "sqlalchemy", "vue"]
application    = ["org.springframework.web", "fastapi"]

# 可选：模块化单体/多服务时的模块边界（每个模块一个 [modules.<name>] 表）
# [modules.auth]
# paths = ["src/auth/**"]
# allowed = ["common"]

[checks]
layer_violations = "error"   # error | warn | off
cycles           = "warn"    # error | warn | off
framework_leaks  = "error"

[adr]
dir = "docs/adr"
```

> 校验：`python3 <skill>/scripts/arch_check.py validate-config --config .architecture-guide.toml`；字段定义见 `references/architecture-guide.schema.json`。

## 填写提示

| 字段 | 说明 |
|---|---|
| `style` | 先选最接近的风格；`custom` 时在 `## 架构` 段文字描述 |
| `[layers]` | 层名自定义即可，但**顺序＝依赖方向**（靠前的层被靠后的层依赖）；用 glob 覆盖到实际源码目录 |
| `[dependencies]` | 只写**允许**的依赖；空数组表示「不得依赖其他任何层」 |
| `[forbidden]` | 想保证「核心层不沾框架」时必填（按实际技术栈填 import 前缀） |
| `[modules.*]` | 模块化单体/多域大仓才需要；单模块项目可省。`allowed` 列允许依赖的模块，未列即违规（由 `layer_violations` 检查） |
| `[checks]` | 检测开关（`error`=退出码 1 / `warn`=只报 / `off`=跳过）：同时供内置可选脚本 `scripts/arch_check.py` 与生态工具使用 |
| `[adr]` | 决策记录目录；无 ADR 习惯的项目填现有决策台账路径或省略 |

## 默认模板（未声明时的内置取值）

- **Clean Architecture 四层**：`domain`（Entities）→ `application`（Use Cases）→ `adapters`（Interface Adapters）→ `infrastructure`（Frameworks & Drivers）；依赖只向内。
- **六边形/端口适配器**：`domain` + `application` 在内，`adapters` 在外；port 由内层定义、adapter 在外实现。
- **分层（layered）**：`controller → service → repository`，依赖单向向下。
- **模块化单体**：按业务域分模块（feature-first），模块间只经公开接口/DTO；跨模块禁止直接引用内部实现。
- **Monorepo（Turborepo / pnpm / npm workspaces）**：`apps/*`（应用/前端/移动）→ `packages/*`（api/auth/db/ui/validators 等库）**单向依赖**；package 间经 `workspace:*`/公开 exports；共享工具配置放 `tooling/`；生成代码不手改。在 `.architecture-guide.toml` 用 `[modules.<包名>]`（paths + allowed）表达包图。**示例**（如 Java 多域服务）：`style = "modular-monolith"`，用 `[modules.<域>]` 逐个列 `paths` 与 `allowed`（横切 `common` 的 `allowed = []`）；域内再分 controller/service/mapper/entity/dto 时，在 `## 架构` 段写明「域内单向分层」并在 `## 架构` 段或 ADR 里写明检查口径（`[checks]` 只放三类开关，不接受说明键）。

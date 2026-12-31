# CONTEXT.md — skills

> skills 仓库的共享词汇表与边界。读本文件以对齐术语，写代码/文档/issue 时使用此处定义的词，避免同义词漂移。

## 共享词汇

| 术语 | 定义 | 禁用/易混别名 |
|------|------|---------------|
| **Skill** | 仓库中一个可独立发布的单元 = 根 `<name>.md`（frontmatter `name`/`description`）+ 同名目录 `<name>/`（含 `SKILL.md` + `AGENT.md` + `VERSION`） | — |
| **VERSION 文件** | skill 目录下的纯文本文件，内容为该 skill 的 semver（如 `0.1.0`），是版本号的单一事实来源。首次由作者手动创建 | — |
| **版本号** | semver 格式 `MAJOR.MINOR.PATCH`，无 `v` 前缀；每次发布 PATCH +1 | — |
| **Tag** | git tag，格式 `<skill>-v<version>`（如 `commit-message-v0.1.4`），标识某 skill 的一次发布 | — |
| **Release** | GitHub Release，附 zip 资产 + skill 用途简介（来自根 `.md` frontmatter 的 `description`） | — |
| **包（zip）** | Release 的资产，用 `git archive` 生成，含 `<name>.md` + `<name>/` 的所有 git tracked 文件 | — |
| **bump commit** | 发版时由 `github-actions[bot]` 产生的自动提交，更新 VERSION 文件与派生清单 `skills.json`，message 格式 `chore(<skill>): release v<ver> [skip ci]` | — |
| **description** | skill 根 `.md` frontmatter 中的 `description` 字段，作为 Release 说明的 skill 用途简介 | — |
| **持久化 plan（plan-persist）** | 复杂任务的执行看板：先落盘再开工（载体 `.agents/plans/`；触发条件与骨架见 `plan-persist` skill） | planning / planning-plan / 计划文档（泛称） |
| **业务类型目录（biz dir）** | `.agents/plans/` 下的第一层分组（自由命名，如 `mt`/`fp`/`infra`）；`NN` 在组内自增（何时可省略见 skill） | 分类/子目录（泛称） |
| **Doctor（自检）** | 对 agent 环境做**只读**健康检查的机制；**本体是零 agent 依赖的脚本**、skill 仅作入口（skill 机制失效时仍可运行）。只诊断不修复 | health check / 体检（泛称） |
| **流水线（pipeline）** | DSH 的**工作编排**机制：六环顺序与硬门禁（对齐→计划→执行→简化→审查→收尾）、任意环节接入续跑、取证与验证证据；**默认 `idle`，仅显式触发才启用**（触发判据见 `pipeline/SKILL.md` §入口；见 ADR-0012）；硬门由 `dsh-pipeline` 插件执行，**判据来自 skill，命令与落点来自项目声明**（`## 工作流水线` 段） | workflow / 流程 / SOP（泛称） |
| **idle（流水线默认态）** | `pipeline` 的默认状态：不自动分诊、不拦截工具、不要求流程动作；仅用户显式触发才进入六环；`done` 后下一用户回合回到 `idle` | 未激活 / 放行态（泛称） |
| **续跑（接入）** | `pipeline action="start"` 按计划文件痕迹（detectStage）或显式 `stage` 定位当前环；证据不足退到能确证的最早环 | 位置探针（旧称）/ 断点续跑 |
| **模块** | 一组强内聚的文件/职责簇（如一个 skill、一个子系统、一个文档域），是 plan 中拆分与验收的单位 | 组件/子任务（粒度不定） |
| **步骤** | 单个可验证的原子动作（改 N 个文件、跑一次验证、发一个 commit）——plan 拆分与验收的计数单位 | task（易与 issue tracker 混） |
| **落盘** | 将 plan 写入 `.agents/plans/` 并同步 `index.md`（骨架见 skill） | 保存/持久化（口语） |
| **续作** | 新会话接着做未完成的 plan，不重问已定事项（发现机制见 skill） | 恢复/重启 |
| **进度表** | plan 内的状态矩阵：每行一模块，列含计划/状态/产出；状态采用五态机 | 进度清单 |
| **执行记录** | plan 末尾按时间追加的日志：日期 + 动作 + 备注，用于回溯 | 变更日志（易与 git log 混） |
| **五态机** | 模块/plan 状态：`待办 → 进行中 → 已完成 → 已归档 / 已废弃(→ archived/)` | 三态/两态（已废弃） |
| **软链兼容** | `.claude/plans → ../.agents/plans` 相对软链，使 Muse / Claude Code 的原生路径能找到 `.agents/plans/` | 双写/绝对软链 |
| **llm-wiki（知识库体系）** | 管知识资产**空间轴**的 skill：三层模型 / 目录四理念 / 落库分流 / 三操作。**判据来自 skill，取值来自项目 `## 知识库` 声明段** | 文档规范（泛称） |
| **md-bundle（交付包工具链）** | 管 Markdown **材料化交付**的 skill：目录打包 zip / 离线 VitePress 站 / 产物校验；不判断内外、不碰正文（内容清洗归 llm-wiki 出口层） | 文档打包（泛称） |
| **三层模型** | 源层（不可变素材，人策展）／编译层（LLM 维护的结论）／出口层（对外成品，人签发）；**跨层不直连** | 三段式（泛称） |
| **目录四理念（P1–P4）** | P1 目录预算 ≤24 · P2 增长轴被有界轴包夹 · P3 分组轴真实语义化 · P4 结构即导航 | — |
| **落库分流** | 五类性质各归唯一落点：决策／范围／机制／时间线／环境事实，禁重复记 | 分类存储（泛称） |
| **ext-repo-guard（外部参考仓只读治理）** | 管**外部只读参考仓**的 skill：整棵树去写权限锁定／按清单精确解锁／钉生产分支／更新／修剪／可写副本（`cli/ext-repo-guard`）。**判据来自 skill，取值来自 `.ext-repo-guard.toml`** | 外部仓治理（泛称） |
| **nested-repos（大小仓双轨）** | 管大仓内嵌可写小仓的 skill：双轨模型／初始化六步／提交确认／快照绑定（`cli/nested-repos snapshot`，取值 `.nested-repos.toml`） | 嵌套仓管理（泛称） |
| **`.llm-wiki.toml`** | 项目根的**机器可读**配置（端口/目录/预算/drift watch）；与 `AGENTS.md` 的 `## 知识库`（自然语言）声明段配套 | — |
| **office-docs（办公文档）** | 管办公文档**内容轴**的 skill：PPTX 零依赖定点编辑（只改目标字节、可 diff 回填）／XLSX 读取与 md↔xlsx／DOCX md↔docx 渲染与出口自检、交付目录树（`office-docs docx …`）／三域逆推 md 与差异回填（`to-md`／`diff`／`backfill-md`）。**判据来自 skill，基线取值来自项目 `## 办公文档` 声明段 ＋ `.office-docs.toml`** | 汇报材料编辑（泛称） |
| **ref（office-docs 寻址）** | PPTX 内定位单元的坐标语法（`slide2!sp[3]`／`slide2!tbl0.r1.c2`／`.p0`）；序号与 `dump` 一致，坐标一律 pt | 位置引用（易与行号混） |
| **`.office-docs.toml`** | 项目根的**机器可读**配置（`[baseline]` 只读模板基线目录；`[docx]` 模板/清洗规则集/IP 白名单/交付目录树）；与 `AGENTS.md` 的 `## 办公文档`（自然语言）声明段配套 | — |
| **mysql-cli（数据库访问）** | 管**数据库访问与搬运**的 skill：连通探测／查询／脚本／表清单／采样／备份／批量导入（INSERT→DDL）／Flyway checksum 自检。**判据来自 skill，连接取值来自项目 `## 数据库` 声明段 ＋ `.mysql-cli.toml`** | DB 工具（泛称） |
| **redis-cli（缓存访问）** | 管 **Redis 访问**的 skill：连通探测／任意命令透传／键枚举。**判据来自 skill，连接取值来自项目 `## 缓存` 声明段 ＋ `.redis-cli.toml`** | 缓存工具（泛称） |
| **svc-ops（服务编排）** | 管**本地服务生命周期**的 skill：服务表驱动的 start/stop/restart/status/health；PID/日志落盘、等就绪、端口**只回收监听者**。**判据来自 skill，服务表来自项目 `## 本地服务` 声明段 ＋ `.svc-ops.toml`** | 进程管理（泛称） |
| **http-probe（接口调试）** | 管 **HTTP 探测**的 skill：任意方法／JSON 体／query／鉴权头；非 2xx 回显响应体、可选契约解包。**判据来自 skill，base_url/鉴权来自项目 `## 接口调试` 声明段 ＋ `.http-probe.toml`** | 接口测试（泛称） |
| **github-repo-search（GitHub 项目搜索）** | 管 **GitHub 开源项目搜索与选型**的 skill：gh search repos 多查询合并去重/过滤排序 → gh api 取元数据 + latest release + README 摘要 → 对比推荐；WebSearch 仅候选不足时补线索并回 gh 验真。**只读、不装 MCP**，底层 `gh` CLI | GitHub 找项目 / 搜仓库（泛称） |
| **skills.json** | 仓根的**机器可读** skill 清单（name/description/version/path）；由 `scripts/gen_skills_json.py` 从 `<name>.md` ＋ `<name>/VERSION` **派生**，`--check` 拦漂移 | — |
| **软链安装（`install.sh`）** | 把本仓 skill 软链进工程（`.agents/skills/`＋`.claude/skills/`）的机制：**单一真源、改库即生效**；工程声明清单 `.agents/skills.txt`，快照 `.agents/skills.lock`。代价＝工程 clone 不自举（重跑补偿） | 复制入仓（旧法） |
| **architecture-guide（架构指导）** | 管**软件架构判据/流程/声明**的 skill：三层结构 `SKILL.md`（路由）→ `flows/`（设计/重构/评审）→ `blocks/`（16 功能域知识块，按需加载）；判据 ID `AG-<块>-<条>`；取值来自项目声明（`AGENTS.md ## 架构` ＋ `.architecture-guide.toml`）；内置可选检测脚本 `scripts/arch_check.py`（Python stdlib，非强制） | 架构规范/架构审查 skill（泛称） |
| **AG-ID** | architecture-guide 的判据编号 `AG-<块号2位>-<条号2位>`（如 `AG-02-03`）：**稳定、不复用**；废弃不删除（标注 `（已废弃→…）`）；新增追加块末新号 | 判据编号（泛称） |

## 边界与引用

- **正文归属**：判据只在各 skill 的 `SKILL.md`（单一真源）；本仓文档**不复述判据**，只写取值与指针。历史两次踩坑都是复述：全局路由行内联阈值（`MT-145`）、本仓 `## Plan 约束` 内联 plan-persist 的阈值与骨架（2026-09-30 已收拢为指针）。
- **声明段**：项目 `AGENTS.md` 只写声明段——`## 架构`（architecture-guide：风格/层/依赖规则/禁止依赖，模板见 `architecture-guide/TEMPLATE.md`）、`## 工作流水线`（pipeline：落点/命令/红线，模板见 `pipeline/TEMPLATE.md`）与 `## 知识库`（llm-wiki：知识库取值，模板见 `llm-wiki/TEMPLATE.md`）、`## 办公文档`（office-docs：基线取值，模板见 `office-docs/TEMPLATE.md`）、`## 数据库`（mysql-cli：连接取值，模板见 `mysql-cli/TEMPLATE.md`）、`## 缓存`（redis-cli：连接取值，模板见 `redis-cli/TEMPLATE.md`）、`## 本地服务`（svc-ops：服务表，模板见 `svc-ops/TEMPLATE.md`）、`## 接口调试`（http-probe：base_url/鉴权，模板见 `http-probe/TEMPLATE.md`）；机器可读值写 `.llm-wiki.toml`／`.office-docs.toml`／`.mysql-cli.toml`／`.redis-cli.toml`／`.svc-ops.toml`／`.http-probe.toml`／`.ext-repo-guard.toml`／`.nested-repos.toml`／`.architecture-guide.toml`。
- **本仓取值**：见根 `AGENTS.md` 的 `## 工作流水线` 段。

## 采纳

- 本表是**术语与别名的单一真源**：新增/改动术语须同步更新本表，并在 ADR 留痕。

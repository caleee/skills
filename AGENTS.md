# AGENTS.md — for agents working in this repo

> 协作语言先读 [`CONTEXT.md`](CONTEXT.md)；发布机制详见 [`docs/adr/0001-version-and-release-strategy.md`](docs/adr/0001-version-and-release-strategy.md)（发布触发与 bump 内容已被 [`docs/adr/0010`](docs/adr/0010-release-trigger-delegation.md) 修订）。

## 仓库类型

Claude Code skill 集合仓库（人类入口见 [`README.md`](README.md)）。每个 skill 可独立发布：根 `<name>.md` + 同名目录 `<name>/`。

## 架构（architecture-guide 声明）

> 判据来自 `architecture-guide` skill，本节只给本项目的取值（机器可读版 `.architecture-guide.toml`）。

- **风格**：modular-monolith（单仓多包，**每个 skill 是一个独立发布单元**）
- **依赖规则**：skill 间**禁止代码依赖**（各自可独立发布、自包含）；根支撑（`scripts/`、`tests/`、`install.sh`、`.github/`、`docs/`）可读取 skill；skill 发布包（`<name>.md` + `<name>/`）不得反向依赖仓根（`git archive` 打包边界保证）
- **目录约定**：可执行入口放 `cli/<name>`（无扩展名 Python 单文件，10 个）或 `scripts/*.py|*.sh`（例外：`agent-doctor/scripts/doctor.sh`、`architecture-guide/scripts/arch_check.py`）
- **已知取舍**（详见 `docs/adr/0009`）：大单文件 CLI（office-docs ≈5k 行、llm-wiki 626 行）暂不拆分；测试以 CLI 公开面 + `SourceFileLoader` 直载并存；跨 skill 文档互引仅作路由/边界说明，不构成代码依赖；架构证据摘要入 `docs/architecture-guide/`，详版 pilot/评审报告留 `.agents/`（不入仓）
- **机器可读配置**：`.architecture-guide.toml`（`[modules]` 每 skill 一项、`allowed = []`；`[checks]` 三类 AST 检查关掉，由 `tests/` 清单/结构/索引同步测试代守）
- **决策记录**：`docs/adr/`

## Skill 清单

| Skill | 索引 | 实现目录 | 一句话 |
|-------|------|----------|--------|
| commit-message | `commit-message.md` | `commit-message/` | 按 Conventional Commits 生成提交信息 |
| plan-persist | `plan-persist.md` | `plan-persist/` | 复杂任务先落盘（`.agents/plans/<业务>/NN-<slug>.md`）再开工，进度表驱动中断续作 |
| obscura | `obscura.md` | `obscura/` | 隐身无头浏览器 — JS 渲染抓取、截图对比、CDP/MCP 自动化 |
| agent-doctor | `agent-doctor.md` | `agent-doctor/` | 本机多 agent 能力自检 — 全局指令/扩展加载/MCP/软链/hooks/密钥 |
| pipeline | `pipeline.md` | `pipeline/` | DSH 工作流水线（默认 idle，仅显式 /pipeline 触发）— 六环顺序与硬门禁（dsh-pipeline 插件）、任意环节续跑、取证与验证证据格式 |
| llm-wiki | `llm-wiki.md` | `llm-wiki/` | 知识库体系与知识治理 — 三层模型/目录四理念/落库分流/lint·drift·export·pdf·move·clean CLI（站点工具链归 brain site） |
| md-bundle | `md-bundle.md` | `md-bundle/` | Markdown 交付包工具链 — md 目录打包为 UTF-8 zip、离线 VitePress 站点、产物校验（编码/属性/断链） |
| office-docs | `office-docs.md` | `office-docs/` | 办公文档定点编辑与转换 — PPTX 文字/形状/表格/连线/图片精确改 · XLSX 读取与 md↔xlsx · DOCX md↔docx 渲染/出口自检/交付目录树 · 三域逆推 md 与差异回填 · 只读模板基线 |
| mysql-cli | `mysql-cli.md` | `mysql-cli/` | MySQL 访问与管理 — 连库/查询/脚本/表清单/采样/备份/批量导入（INSERT→DDL）/Flyway checksum 自检 |
| redis-cli | `redis-cli.md` | `redis-cli/` | Redis 访问 — 连通探测 · 任意命令透传 · 键枚举 |
| svc-ops | `svc-ops.md` | `svc-ops/` | 服务生命周期编排 — 服务表驱动 start/stop/restart/status/health · PID/日志/就绪/端口回收 |
| http-probe | `http-probe.md` | `http-probe/` | HTTP 探测与 API 调试 — 任意方法/JSON 体/query/鉴权头 · 响应契约解包 |
| nested-repos | `nested-repos.md` | `nested-repos/` | 大仓/小仓双轨 Git 管理 — 双轨索引/初始化六步/LF 换行符/提交推送确认/Zed 单仓面板与故障排查 |
| ext-repo-guard | `ext-repo-guard.md` | `ext-repo-guard/` | 外部只读参考仓治理 — 整棵树去写权限锁定/按清单精确解锁 · 钉生产分支 · 更新/修剪/可写副本 |
| github-repo-search | `github-repo-search.md` | `github-repo-search/` | GitHub 开源项目搜索 — gh search/api 为主干（关键词扩展/合并去重/README 体检），WebSearch 仅补位并回 gh 验真 |
| architecture-guide | `architecture-guide.md` | `architecture-guide/` | 全量 IT 项目架构指导与规范 — 设计/重构/评审三流程 · 16 功能域判据块(按需加载) · 项目声明 `.architecture-guide.toml` |

## 文档层次（agent 视角）

- **根 `<name>.md`**：frontmatter `name` + 单行 `description`（Release 说明唯一来源，正则按行提取，多行截断）；正文仅一句指引，不重复 `SKILL.md`
- **`<name>/SKILL.md`**：Anthropic 标准 skill 入口，完整定义；`cc-switch` 从 ZIP 安装、Claude Code 识别均依赖它
- **`<name>/AGENT.md`**：skill 运行时指引（命令/架构/扩展）
- **`<name>/` 内其他文件**：仅放运行时依赖的文档/代码
- **根 `AGENTS.md`（本文件）**：仓库级 agent 约束与清单
- **根 `CONTEXT.md`**：共享词汇与边界（`Skill`/`VERSION`/`plan-persist`/五态机等）
- **根 `.architecture-guide.toml`**：机器可读架构声明（`[modules]` = 每个 skill 一项；见 `## 架构` 段）
- **`docs/adr/`**：架构决策；`docs/{skill}/`：skill 参考文档（运行时不依赖）

## 结构硬约束（新增 skill 必满足，否则 `release-skill.yml` 校验失败）

- skill 名仅 `[a-zA-Z0-9_-]`（workflow 输入校验，防注入/路径遍历）
- 根 `<name>.md` 的 `description` 必须单行
- 目录内所有文件必须 `git add` 跟踪（发布用 `git archive` 仅打包 tracked 文件）
- 首次发布前必须手动创建 `<name>/VERSION`（`0.1.0`，无 `v` 前缀，单一事实源）
- 新增/删除 skill 时同步：`AGENTS.md` 清单、`README.md` 表格、`.architecture-guide.toml` `[modules]`（三者均由 `tests/test_skills_manifest.py` 锁住），并重生成 `skills.json`

## 清单与安装

- **`skills.json`**（仓根）：机器可读 skill 清单，由 `scripts/gen_skills_json.py` 从各 `<name>.md` frontmatter ＋ `<name>/VERSION` **派生**——新增/改 skill 后重跑；`--check` 拦漂移（`tests/test_skills_manifest.py` 已锁）。**不要手改**。
- **`install.sh`**：把 skill **软链**进工程——`<工程>/.agents/skills/<skill>` → 本仓，`<工程>/.claude/skills/<skill>` → 兼容链；工程声明清单 `<工程>/.agents/skills.txt`，快照写 `.agents/skills.lock`。软链＝单一真源、改库即生效；代价是工程 clone 不自举（重跑 `install.sh` 补偿）。

## VERSION 与发布

- `VERSION` 语义 `MAJOR.MINOR.PATCH`，每次发布 patch+1（不按 commit 类型分）
- **发布触发**：仅当用户明确点名某 skill 时，agent 执行 `scripts/release.sh <skill>`（内部 `gh workflow run release-skill.yml --ref main -f skill=<skill>`）；支持 `--dry-run`（只校验并打印计划命令，不触网）与 `--no-wait`。不得自行决定发布
- **workflow 自动升版并提交（保留）**：`release-skill.yml` 在远端原子完成 **bump `VERSION` → 重生成 `skills.json` → commit `chore(<skill>): release v<ver> [skip ci]` → tag `<skill>-v<ver>` → 打包 zip → 建 Release**；bump 由 `github-actions[bot]` 提交，Tag 打在 bump commit 上
- **发版后同步**：`scripts/release.sh` 等待 run 成功后自动 `git fetch --tags origin main && git merge --ff-only origin/main` 把 bump commit（`<skill>/VERSION` + `skills.json`）拉回本地并校验版本；若用 GitHub 网页/裸 `gh workflow run` 手动触发，需自行 `git pull --ff-only` 拉回版本文件。真实触发要求 `main` 分支、工作区干净、本地与 `origin/main` 齐平（领先或落后都拒绝）
- 修改仅影响发布机制时，同步更新 `docs/adr/0001` 与本文件（见 `docs/adr/0010`）

## 回归网

- `tests/` 是仓级冒烟测试（stdlib `unittest`）：`python3 -m unittest discover -s tests`；CI 见 `.github/workflows/ci.yml`（push/PR 触发，显式钉 Python 3.11）
- 测试**不进发布包**（`git archive` 只打包 `<name>.md` + `<name>/`），故不受「skill 目录内仅放运行时依赖」约束
- 改 CLI 实现时同步加测试——CI 用来拦 P0 级回归（历史教训：`deploy` 的 `NameError` 随着 3 个 Release 发出去而无人发现）

## 工作流水线

> 判据见 `pipeline` skill；**本段只写取值**。未列出的字段走该 skill 的最小默认（字段定义真源：`pipeline/TEMPLATE.md`）。

- **计划落点**：`.agents/plans/`，索引 `.agents/plans/index.md`（`.agents/` 已 gitignore，**计划不入仓**；`.claude/plans → ../.agents/plans` 仅作 Muse / Claude Code 兼容软链）
- **决策台账**：无（本仓决策落 `docs/adr/`，非 append-only 台账）
- **设计稿落点**：`docs/adr/`（架构决策）；`docs/<skill>/`（skill 参考文档）
- **时间线**：无
- **环境事实落点**：本文件
- **门禁命令**：测试 `python3 -m unittest discover -s tests`；构建 无；文档 无
- **审查基准**：该 skill 的最新 Release tag `<skill>-v<ver>`（＝上次对外发布的版本）
- **报告落点**：`.agents/reviews/`（同样不入仓）
- **红线**：
  - **不手改 `<name>/VERSION`**——版本号由 `release-skill.yml` bump，手改会让文件与 tag 对不上
  - **发布须用户点名**——仅当用户明确点名某 skill 时才可执行 `scripts/release.sh <skill>`（内部 `gh workflow run release-skill.yml --ref main -f skill=<skill>`）；agent 不得绕过脚本用裸 `gh workflow run` 或网页触发（网页/裸触发仅作人工兜底，发版后自行 `git pull --ff-only`）；不得自主决定发布；不在本地手打 tag；不 dispatch 除 `release-skill.yml` 外的 workflow；流水线收尾不自动触发发布
  - **push 边界**——普通 `git push` 沿用既有约定（用户指示 / 个人仓精确推送预授权）；发布提交与 tag 由远端 workflow（`github-actions[bot]`）推送，不手工 push/tag 模拟发布

## 完成检查清单

1. `<name>.md` 含 `name` + 单行 `description`，正文仅一句指引
2. `<name>/` 含 `AGENT.md` + `SKILL.md` + `VERSION`（合法 semver）
3. 目录内文件已全部 `git add`
4. `AGENTS.md`（本文件）与 `README.md` 索引已同步（`tests/test_skills_manifest.py` 已锁，勿只手改）
5. `CONTEXT.md` 词汇已对齐新增术语
6. `python3 -m unittest discover -s tests` 全绿（本批改动含 CLI 时）
7. `python3 scripts/gen_skills_json.py --check` 绿（新增/改 skill 后已重生成 `skills.json`）
8. `.architecture-guide.toml` `[modules]` 与 skill 目录同步（`tests/test_skills_manifest.py` 已锁）

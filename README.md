# skills

Claude Code skill 集合 — 按需取用的可独立发布技能。

每个 skill 可单独下载安装：根目录 `<name>.md` + 同名目录 `<name>/`，开箱即用。

## Skills

| Skill | 一句话 | 适合谁 |
|-------|--------|--------|
| [commit-message](commit-message.md) | 按 Conventional Commits 生成提交信息 | 写提交时想规范化 |
| [plan-persist](plan-persist.md) | 复杂任务先落盘再开工，进度可中断续作 | ≥3 步骤或需跨会话执行的任务 |
| [obscura](obscura.md) | 隐身无头浏览器 — JS 渲染抓取、截图对比、CDP/MCP 自动化 | 需渲染抓取/反指纹/浏览器自动化 |
| [agent-doctor](agent-doctor.md) | 本机多 agent 能力自检 — 一条命令核验配置是否真生效 | 装了一堆 agent 工具、担心“装了没生效” |
| [pipeline](pipeline.md) | DSH 工作流水线（默认 idle，仅显式 /pipeline 触发）— 六环顺序与硬门禁（dsh-pipeline 插件）、任意环节续跑、取证与验证证据格式 | 想让 DSH agent 按固定六环流程干活 |
| [llm-wiki](llm-wiki.md) | 知识库体系与知识治理 — 三层模型、目录四理念、落库分流、lint/drift/export/pdf/move/clean CLI（站点工具链归 brain site） | 文档越用越乱、想目录可导航且能保鲜 |
| [md-bundle](md-bundle.md) | Markdown 交付包工具链 — md 目录打包为 UTF-8 zip、离线 VitePress 站点、产物校验（编码/属性/断链） | 要交付 md 包或离线文档站的人 |
| [office-docs](office-docs.md) | 办公文档定点编辑与转换 — PPTX 精确改（文字/形状/表格/连线/图片）、md↔xlsx、DOCX 渲染与出口自检/交付目录树、三域逆推 md 与差异回填 | 改汇报 pptx、做 xlsx 交付表、出接口 docx 交付稿、手改后回填 md 源 |
| [mysql-cli](mysql-cli.md) | MySQL 访问与管理 — 连库/查询/脚本/采样/备份/批量导入/迁移 checksum 自检 | agent 需连库查数或导入 |
| [redis-cli](redis-cli.md) | Redis 访问 — 连通探测、任意命令透传、键枚举 | agent 需看/改 Redis 数据 |
| [svc-ops](svc-ops.md) | 服务生命周期编排 — 服务表驱动起停/重启/状态/健康 | 本地多服务要一键起停 |
| [http-probe](http-probe.md) | HTTP 探测与 API 调试 — 任意方法、JSON 体、鉴权头、契约解包 | agent 需调接口/探服务 |
| [nested-repos](nested-repos.md) | 大仓/小仓双轨 Git 管理 — 双轨索引、初始化六步、LF 换行符、提交/推送确认、Zed 单仓面板 | 一个仓里嵌多个独立团队仓的人 |
| [ext-repo-guard](ext-repo-guard.md) | 外部只读参考仓治理 — 整棵树锁定/精确解锁、钉生产分支、更新/修剪/可写副本 | 要只读引用外部仓（被调研仓）的人 |
| [github-repo-search](github-repo-search.md) | GitHub 开源项目搜索 — gh 搜索主干、README/元数据对比，WebSearch 仅候选不足时补位并回 gh 验真 | 想找现成开源项目/做技术选型的人 |
| [architecture-guide](architecture-guide.md) | 全量 IT 项目架构指导与规范 — 设计/重构/评审三流程、16 个按需加载的知识块、项目架构声明 | 要定架构/分层/模块边界、做架构评审或重构的开发者与 agent |

更多能力见各 `SKILL.md`。

## 安装

### 方式一：整包装（适合单机／外部 skill）

1. 打开 [Releases](https://github.com/caleee/skills/releases)，选目标 skill 的版本（`{skill}-v{ver}`）
2. 下载 `*.zip` 并解压，得 `<name>.md` + `<name>/`
3. 放到本地 skill 目录：
   - Claude Code：`~/.claude/skills/`
   - Codex / 通用：`~/.agents/skills/` 或 `~/.config/opencode/skills/`

> 升级已有安装位时请**整目录覆盖**（含 `<name>/VERSION`）——`VERSION` 是版本号的
> 单一真源，只换实现文件会让它停留在旧值，与 Release 页对不上。

### 方式二：按工程软链（推荐，多工程共享单一真源）

clone 本仓后，用 `install.sh` 把 skill **软链**进工程——改库即改所有已装工程（即时生效）：

```bash
git clone https://github.com/caleee/skills ~/repository/skills
~/repository/skills/install.sh --list                  # 看可用 skill
~/repository/skills/install.sh <工程根> office-docs     # 或读 <工程根>/.agents/skills.txt
```

落点：`<工程>/.agents/skills/<skill>` → 本仓；`<工程>/.claude/skills/<skill>` → 兼容链。
**代价**：工程 clone **不自举**（需在有本仓的机器上重跑 `install.sh` 补偿）——换来的是
「一处改、处处新」与零副本漂移。机器可读清单见 [`skills.json`](skills.json)。

## 给维护者

新增 skill 需同时满足仓库规范与发布机制，详见 [AGENTS.md](AGENTS.md) 与 `docs/adr/0001-version-and-release-strategy.md`（发布触发与 bump 修订见 `docs/adr/0010`）。

简要步骤：建 `<name>.md`（单行 description）+ `<name>/SKILL.md`/`AGENT.md`/`VERSION`（`0.1.0`）→ `git add` 全部跟踪 → 更新 `AGENTS.md`/`README.md` 索引 → 用户点名 skill 后执行 `scripts/release.sh <skill>` 发布（触发 Actions `Release Skill` 并自动拉回 bump commit；网页手动触发仍可兜底，发版后自行 `git pull --ff-only`）。

## 词汇

- 协作语言见 [CONTEXT.md](CONTEXT.md)
- 发布机制 ADR 见 [docs/adr/](docs/adr/)

## 许可

[LICENSE](LICENSE)

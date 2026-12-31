# AGENT.md — pipeline

`SKILL.md` 是流水线正文；本文件是**运行指引**：怎么装、怎么接到一个项目、怎么续跑、怎么维护。

## 安装（DSH）

- **skills 库**：本仓 `pipeline/` 即 skill 源；`./install.sh <项目根> pipeline` 可把 `pipeline` 软链进项目 `.agents/skills/`。
- **本机全局**：`~/.agents/skills/pipeline`（DSH 从 `~/.dsh/skills`、`~/.agents/skills`、项目 `.dsh/skills`/`.agents/skills` 发现）。
- **硬门在插件**：DSH 侧由 `dsh-pipeline` 插件（acp-enhanced profile）执行 `tools/pre-execute` 门禁与 `pipeline` 工具；skill 负责判据与操作说明，插件负责状态机与拒绝。
- 改完 skill 内容无需重装（软链即时生效）；插件状态在 `$DSH_HOME/pipeline/<session>.json`。

## 首次接入一个项目

1. 读 `TEMPLATE.md`，把声明段复制进项目根 `AGENTS.md` 的 `## 工作流水线（pipeline 声明）`。
2. 填 6 个必填字段（计划落点、报告落点、门禁命令、审查基准、红线、提交纪律）；可选补充项按需。
3. 跑自检三条：路径存在或可创建、门禁命令真跑得通、红线是「永不」。
4. 试一次接入：在 DSH 会话里发 `/pipeline`（或明说「走流水线 / 走 pipeline」）触发，插件自动置 `align`；计划已存在时 `pipeline action="start"` 带 `planPath` 看位置判定是否符合现状。

## 痕迹位（插件检测用）

计划文件（`计划落点` 下，`.agents/plans/…` 等）是**唯一痕迹源**，固定区块名：

| 区块 | 用途 |
|---|---|
| `## Context` / `## Context（取证）` | 取证证据（`file:line` / 命令+退出码 / URL）——plan→execute 门禁 |
| `## 验证` | 验证命令与基线——plan→execute 门禁 |
| `## 执行记录` | 追加式；含 `验证: <cmd> → before/after`——execute→simplify 门禁 |
| `## 简化` | 简化轮记录（`sonata-simplify`/已简化）——simplify→review 门禁 |
| `## 审查` | 双轴结论（同时含 `Standards` 与 `Spec`）——review→finish 门禁 |

> 区块名是插件解析依据；项目可加自己的小节，但不要改名这五个。

## 触发方式

| 场景 | 怎么起 |
|---|---|
| 显式（默认/唯一入口） | 用户消息以 `/pipeline` 命令开头，或明确口语「走流水线 / 走 pipeline / 进入流水线 / 启动流水线」→ 插件置 `align` 开启六环硬门；疑问/否定/纯讨论不触发；模型不得自行激活（判据见 SKILL §入口） |
| 续跑 | `pipeline action="start"` 带 `planPath`（自动按计划痕迹定位）或显式 `stage=<环>`；输出一行位置报告；换 `planPath` 重置 `planApproved` |
| 退出 | 用户明确说「退出流水线 / 停止 pipeline / 不用走流水线了」→ 插件在用户回合自动回 `idle`（同回合文本变化同样生效）；`done` 后下一用户回合自动回 `idle`；模型不得自行退出 |
| 逃生阀 | **仅用户** 在消息里明说「跳过 pipeline 门禁」「本次例外」等 → `pipeline action="override"`；下一用户回合自动清除（不重置 stage） |
| 计划审批 | 用户开 T3 Plan mode → 模型调 `exit_plan_mode` 提交计划 → Approve 记 `planApproved` |

## 与 plan-persist 的分工

- **`plan-persist`**：执行期的**载体**——计划落盘、五态机、进度表驱动中断续作。
- **`pipeline`**：**编排与硬门禁**——六环顺序、接入判定、证据/验证格式、override 规则；`dsh-pipeline` 插件强制。

一句话：`plan-persist` 回答「这个计划做到哪了」；`pipeline` 回答「整件事走到哪一步了、下一步该谁、门禁过没过」。

## 维护

`TEMPLATE.md` 是**声明字段定义的单一真源**。改字段 ⇒ 同步 `SKILL.md` 与插件判据，并在 Release 说明标注——**声明字段集合＝接口版本**。
发布走 `release-skill.yml`（`VERSION` bump → tag `<name>-v<ver>`）；**不手改 `VERSION`**（红线）。

---
name: pipeline
description: DSH 工作流水线（默认 idle，仅用户显式 /pipeline 或明说走流水线才启用）— 六环（对齐→计划→执行→简化→审查→收尾）的顺序与硬门禁、任意环节接入续跑、取证与验证证据格式；硬门由 dsh-pipeline 插件执行，判据来自本 skill、取值来自项目声明
user-invocable: true
---

# pipeline — DSH 工作流水线

把「对齐 → 计划 → 执行 → 简化 → 审查 → 收尾」编排成一条**有硬门禁、可中断、可从任意环节续跑**的工作流水线。

> **一句话原则**：**判据来自本 skill，取值来自项目声明，硬门由 `dsh-pipeline` 插件执行。**

## 定位与边界

- **两级分工**：本 skill 写语义（每环做什么、证据长什么样、怎么续跑）；`dsh-pipeline` 插件写硬门（`tools/pre-execute` 拦截 + `pipeline` 工具状态机 + `advance` 校验）。模型不能自授权跳过门禁。
- **DSH-only**：不写 Claude Code / pi / Codex 分支与命令映射；能力名优先（`ask_user_question` / `exit_plan_mode` / `code-review` / `commit-message` / `/sonata-simplify`）。
- **零项目路径假设**：计划落点、报告落点、门禁命令、审查基准、红线、提交纪律由项目 `AGENTS.md` 的 `## 工作流水线` 段声明（模板见 `TEMPLATE.md`）；未声明走最小默认（`.agents/plans/`、无独立报告落点、门禁命令空）。
- **不越权**：推送/发布/破坏性操作按项目声明与红线走。

## 入口：显式触发（插件强制）

pipeline **默认不介入日常任务**：插件处于 `idle`，不重置、不分诊、不拦截工具、不要求任何流程动作；普通任务按常规方式直接做完。

**仅当用户消息显式触发**时才进入六环（判据：`dsh-pipeline` 的 `lib.isTriggerUtterance`；判定前剥离 T3/DSH 注入块如 `<t3_code_instructions>`、`<system-reminder>`、`<user_request>`）：

- `/pipeline` 斜杠命令，位于**消息开头**：`/pipeline`、`/pipeline start`、`/pipeline <任务>`；或
- 明确口语（祈使）：「走流水线」「走 pipeline」「进入流水线」「启动流水线」「开始流水线」「跑流水线」等。

纯讨论（「把 pipeline 改成显式调用」「按 pipeline 规范来」）、疑问句（「为什么走流水线会卡住？」「要不要走流水线？」）、否定句（「不要走流水线」「不想走流水线」「没走流水线之前一切正常」）与非消息开头的 `/pipeline`（引用/代码块）**不触发**；**模型不得自行激活**——`idle`/`done` 下无当前用户回合的触发语时调 `pipeline action="start"` 会被拒（`PIPELINE_NOT_USER_TRIGGERED`），此时直接按普通任务处理即可。

触发后插件自动把会话置为六环起点 `align` 并开启全部硬门（触发语绑定当前用户回合，跨回合不残留）：

| 状态 | 含义 | 工具面 |
|---|---|---|
| `idle`（默认） | 未激活 | 全放行；不自动分诊 |
| `align` / `plan` | 活跃起始两环 | 只读工具 + 写计划目录（`bash`/`pwsh` 不放行） |
| `execute` → `finish` | 活跃后四环 | 工具全放行，`advance` 按硬门校验 |
| `done` | 刚收尾 | 全放行；下一用户回合自动回 `idle` |

- **生命周期**：显式触发后状态**跨用户回合保持**到 `done`；`done` 后自动回 `idle`（下一次显式触发重新激活）。用户中途说「退出流水线 / 停止 pipeline / 不用走流水线了 / 停止走流水线」→ 回 `idle`（新回合或同回合文本变化都生效）；模型不得自行退出（`pipeline action="stop"` 仅在最近用户原话含退出语时生效，否则拒 `STOP_NOT_USER_AUTHORIZED`；`idle`/`done` 下 `stop` 幂等返回 ok）。
- **续跑**：`pipeline action="start"`（带 `planPath` 时按计划文件痕迹自动定位；或显式 `stage="<环>"`）。先给用户一行位置报告：`位置：第 N 环 <名>（依据：……）`。
- **工具会返回 `guidance`**：该环该用的技能/命令，照着做即可。

## 六环

每环：**目的｜进入证据｜动作｜退出判据（硬门）｜痕迹位｜可重入**。

### ① align 对齐

- **目的**：把未定口径问到共享理解，不边做边猜。
- **进入证据**：`stage=align`。
- **动作**：有口径未定 → 用 `ask_user_question` 追问（T3 中经 ACP elicitation 选项表单；多选/自定义均支持）。需要更严的拷问门时，用户可 `/grill hard`（`dsh-grill` 硬门：本轮无实答问题前禁状态变更工具）。
- **退出判据**：无阻塞问题 → `pipeline action="advance"` 进入 `plan`（本环无自动硬门；更严的问答约束由可选 `/grill hard` 提供）。
- **痕迹位**：计划「缘起/裁决」段（可后补）。
- **可重入**：新增未决项只问新的 frontier，不重开已决项。

### ② plan 计划（取证 + 审批）

- **目的**：先取证、落盘、获批，再动手。
- **进入证据**：`stage=plan`。
- **动作**（计划文件写进项目声明的计划落点；本阶段只允许写计划目录 + 只读工具）：
  1. 写 `## Context（取证）`：每条证据必须是插件可解析的三类之一 —— `path.ext:line`（如 `src/a.ts:12`）、命令 + 退出码（如 `… 退出码 0`）、URL；**空壳描述不算**。
  2. 写 `## 验证`：验证命令 + 基线（改前/改后预期）；纯文档改动写明「无需运行验证」。
  3. （推荐）写 `## 执行记录` / `## 简化` / `## 审查` / `## 收尾` 区块，后续只追加。
  4. **审批**：在 T3 打开会话的 **Plan mode** 开关，调用 `exit_plan_mode` 提交完整计划（`#` 开头）；用户 Approve 后 plan mode 自动退出，插件记录 `planApproved=true`。
- **退出判据（硬门）**：`## Context` 有可解析证据 + `## 验证` 非空 + `planApproved`（或用户 override）→ `pipeline action="advance"` 进入 `execute`。
- **痕迹位**：计划文件 `## Context（取证）`、`## 验证`。
- **可重入**：已有计划只补缺段，不重写、不重排编号。
- **失败处理**：未开 plan mode 时 `exit_plan_mode` 不可用（会话从未进入 plan mode）——请用户开开关后再提交；`advance` 会返回缺失项。`start` 更换 `planPath`（换计划）时 `planApproved` 重置为 false，新计划需重新审批。

### ③ execute 执行（验证先行）

- **目的**：按计划改完，并留下可核查的验证证据。
- **进入证据**：`stage=execute`。
- **动作**：
  - 按计划范围改代码；超范围先回 ② 补计划。
  - **验证先行**（按改动类型自动选，可参考 `tdd` skill）：有测试 → red→green；无测试 → 基线 before/after 对比；纯文档 → 写「无需运行验证」及理由。
  - 在计划 `## 执行记录` 追加：`- 验证: <cmd> → before <…> / after <…>`（或 `退出码 0` / `PASS`）。
  - 证据不足时不要进入下一环。
- **退出判据（硬门）**：执行记录含验证证据（或文档豁免）→ `advance` 进入 `simplify`。
- **痕迹位**：计划 `## 执行记录`。
- **可重入**：按进度表跳过已完成模块。

### ④ simplify 简化

- **目的**：清掉「能跑但脏」的部分（去重、拆复杂、砍浪费）。
- **进入证据**：`stage=simplify`。
- **动作**：调用 `/sonata-simplify`（Sonata 插件；用 `--branch <base>` 或 `--files` 收窄范围；`report` 出计划→确认→apply；`sub` 隔离子代理；保持 15 项行为不变 + 门禁）。把结果记入 `## 简化` 或执行记录（含 `sonata-simplify` / `已简化`）。
- **退出判据（硬门）**：存在简化记录 → `advance` 进入 `review`。
- **痕迹位**：计划 `## 简化` 或 `## 执行记录`。
- **可重入**：无记录视为未做。

### ⑤ review 审查（双轴）

- **目的**：Standards（符合本项目成文规范）× Spec（忠实实现原始诉求）。
- **进入证据**：`stage=review`。
- **动作**：调用 `code-review`（mattpocock 双轴，两轴各自独立并行子代理，不得互相遮蔽）；基准点取声明 `审查基准`；报告落声明 `报告落点`；在计划 `## 审查` 写明两轴结论（必须同时出现 `Standards` 与 `Spec`）。
- **退出判据（硬门）**：`## 审查`（或执行记录）含双轴记录 → `advance` 进入 `finish`。
- **痕迹位**：计划 `## 审查` + 报告文件。
- **可重入**：无记录视为未做。

### ⑥ finish 收尾

- **目的**：把后果落到该落的地方，不留悬空。
- **进入证据**：`stage=finish`。
- **动作**：
  1. 核对四项证据：计划完成 / 验证证据 / 简化记录 / 双轴审查记录。
  2. 用 `commit-message` 规范提交（Type 英文 + subject 中文 ≤50/72、禁 emoji、一逻辑一 commit、body 写 why；`git commit --only <精确 pathspec>`，禁裸 `git add -A`/`git commit`）。
  3. 跑项目声明 `门禁命令`（全绿）。
  4. 回填计划状态/索引（与项目声明一致）；按项目约定 `git push`。
  5. `pipeline action="advance"` → `done`。
- **退出判据**：提交完成、门禁全绿、计划状态回填。
- **痕迹位**：计划状态 + 索引 + 提交。
- **可重入**：缺哪项补哪项。

## 门禁语义

- **硬拒绝**：`tools/pre-execute` 与 `pipeline advance` 直接拒绝并返回缺失项与可操作修复指令；模型**不得**自行绕过或改写门禁判据。
- **`advance` 只能进下一环**：越级目标（如 align → finish）被拒；跳环续跑走 `start`（显式指定 `stage`）。
- **显式触发与生命周期**：见上文「入口」（默认 `idle` 全放行；仅用户原话触发才进 `align`；模型不得自行激活或自行退出）。
- **用户逃生阀**：仅当**最近一条用户消息**含显式逃生语（「跳过 pipeline 门禁」「本次例外」「skip pipeline gate」等）时，`pipeline action="override"` 才被接受（记录原话与理由）；模型自说自话不算；下一个新用户回合自动清除 override（只清 override，不重置 stage）。
- **plan 阶段工具面**：只读工具 + 写计划目录；`bash`/`pwsh` 被拒（防止绕过路径检查）。
- **子代理**：subagent 会话不受本流水线门禁约束（不继承状态）；由主会话对其结果负责。

## `pipeline` 工具速查

| action | 作用 |
|---|---|
| `start {planPath?, stage?}` | 接入/续跑（`idle`/`done` 下须当前用户回合的触发语，否则 `PIPELINE_NOT_USER_TRIGGERED`）；无 stage 时按计划痕迹 `detectStage`（可返回 `done`）；换 `planPath` 重置 `planApproved`；否则落到指定环 |
| `advance` | 校验当前环硬门并进入**下一环**（越级会被拒；跳环续跑用 `start`）；被拒时返回原因与修复指令 |
| `status` | 当前状态、`detectedStage`、`next`、`guidance` |
| `override {reason}` | 用户显式逃生（校验最近用户原话，落痕） |
| `stop` | 活跃态下用户显式退出（校验最近用户原话，回 `idle`）；`idle`/`done` 幂等返回 ok |

## 常见失败

| 现象 | 处置 |
|---|---|
| `PIPELINE_NOT_USER_TRIGGERED` | `idle`/`done` 下无当前用户回合的触发语；模型不得自行激活，等用户明说 `/pipeline` 或「走流水线」，或直接按普通任务处理 |
| `STOP_NOT_USER_AUTHORIZED` | 活跃态下最近一条用户消息没有退出语；请用户原话说明，或继续当前流水线 |
| `PIPELINE_PLAN_ONLY`（bash / 非计划文件写入） | 当前在 align/plan：只用只读工具，写只写计划文件；完成计划并获批后 advance |
| plan → execute 被拒（缺证据/缺验证/未批准） | 补 `## Context` 的 `file:line`/退出码/URL 与 `## 验证`；让用户开 Plan mode 后 `exit_plan_mode` |
| plan → execute 被拒（`planApproved` 未记录） | `exit_plan_mode` 未成功或未调用；检查 T3 Plan mode 开关 |
| execute → simplify 被拒 | `## 执行记录` 补 `验证: <cmd> → before/after`（或「无需运行验证」+ 理由） |
| simplify/review 被拒 | `## 简化` 写简化记录；`## 审查` 写明 `Standards` 与 `Spec` 两轴结论 |
| `OVERRIDE_NOT_USER_AUTHORIZED` | 最近一条用户消息没有逃生语；请用户原话说明，或补证据过门禁 |
| `advance` 在 idle/done 被拒 | 流水线未激活或已收尾：默认放行，无需 advance；需用户显式触发才进入六环 |

## 硬性禁止

- 模型自行激活流水线（无用户触发语时 `start` / 直接按六环做）或自行退出
- 跳过当前环的硬门就做状态变更（绕过 `advance` 校验）
- 模型自行调用 `override` 或改写门禁
- 计划缺证据/缺验证就进入执行
- 无验证证据就进入简化；无简化记录、无双轴审查就收尾
- plan 阶段用 `bash` 绕过只写计划文件的限制
- 把任何具体项目的落点/命令硬编码进本 skill（取值一律来自项目声明）

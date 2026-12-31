# ADR-0012: pipeline 改为显式调用（默认 idle，退役自动分诊）

- 状态：已接受（用户 2026-12-31 指示「pipeline 改为显式调用吧，不要自动触发，很影响日常普通任务」，经 `/grilling` 三轮确认）
- 日期：2026-12-31
- 前序：ADR-0011（pipeline — DSH 六环工作流水线）；修订其「triage 自动入场、每用户回合重置」的入口设计

## 背景

ADR-0011 把 `dsh-pipeline` 插件做成自动分诊：每个新用户回合把会话置回 `triage`，triage 完成前只放行只读工具，模型必须先 `pipeline classify`（L0 只读放行 / L1+ 进六环）。实际使用中这一自动入口干扰日常普通任务——每回合都要先分诊、写类工具被拦；全局指令 §4 也要求「L1 及以上自动进入六环」。用户 2026-12-31 要求改为**显式调用**，不自动触发。

## 决策

1. **默认 `idle`**：插件不随用户回合重置、不要求 `classify`、不拦截任何工具；日常任务零介入。
2. **显式触发（只看用户消息）**：仅当用户消息为 `/pipeline` 斜杠命令（行首：`/pipeline`、`/pipeline start`、`/pipeline <任务>`）或明确口语（「走流水线」「走 pipeline」「进入流水线」「启动流水线」等）时，`agent/pre-step` 把会话置为 `align` 并开启原有六环硬门。纯讨论（如「pipeline 改成显式」）与否定/退出句不触发。判据在 `lib.isTriggerUtterance` / `lib.isExitUtterance`。
3. **模型不得自行激活/退出**：`idle` 下无用户触发语而调 `pipeline action="start"` 被拒 `PIPELINE_NOT_USER_TRIGGERED`；无用户退出语而调 `stop` 被拒 `STOP_NOT_USER_AUTHORIZED`；用户中途说「退出流水线 / 停止 pipeline / 不用走流水线了」→ 回 `idle`。
4. **触发后直接从 `align` 起步**：退役 `classify` 动作、L0–L3 级别、`triage` 状态与 L0 只读终态；`pipeline` 工具保留 `start / advance / status / override / stop`。
5. **生命周期**：活跃状态跨用户回合保持到 `finish → done`；`done` 后下一新用户回合回 `idle`（再触发可重新激活）。`override` 逃生语语义不变（仅用户原话、下一新回合清除），且不再影响活跃状态。
6. **硬门全部保留**（ADR-0011 的 align/plan 只读＋计划文件、plan 证据＋验证＋批准、execute 验证证据、simplify 记录、review 双轴、finish 四项齐全、advance 只能进下一环、跳环续跑走 `start`）。
7. **文档同步**：本仓 `pipeline/SKILL.md`、`pipeline/AGENT.md`、`CONTEXT.md`；magpie library instructions §4（全局指令路由改为「仅显式触发，日常任务不自动进入、不分诊」）；`~/.config/magpie/library/skills/pipeline/` 与本仓同步（`magpie library sync`）。插件源码在 brain `code/ai/agent-harness/dsh-pipeline/`（测试同步更新）。

## 后果

- 普通任务不再被 `PIPELINE_TRIAGE_REQUIRED` 拦截；想要硬门必须在消息里显式 `/pipeline` 或明说走流水线。
- 模型若自行激活会被门禁拒绝；用户中途可显式退出。
- `acp-enhanced` profile 继续安装插件；desktop 等未装插件的 profile 不受影响。
- 旧状态文件中的 `triage` / `level` 读入时归一化为 `idle`。
- 历史文档 ADR-0011 与插件 `M3-M4-draft.md` 保留原设计记录（后者加历史草稿标注）。

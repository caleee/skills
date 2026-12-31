# ADR-0012: pipeline 改为显式调用（默认 idle，退役自动分诊）

- 状态：已接受（用户 2026-12-31 指示「pipeline 改为显式调用吧，不要自动触发，很影响日常普通任务」，经 `/grilling` 三轮确认）
- 日期：2026-12-31
- 前序：ADR-0011（pipeline — DSH 六环工作流水线）；修订其「triage 自动入场、每用户回合重置」的入口设计

## 背景

ADR-0011 把 `dsh-pipeline` 插件做成自动分诊：每个新用户回合把会话置回 `triage`，triage 完成前只放行只读工具，模型必须先 `pipeline classify`（L0 只读放行 / L1+ 进六环）。实际使用中这一自动入口干扰日常普通任务——每回合都要先分诊、写类工具被拦；全局指令 §4 也要求「L1 及以上自动进入六环」。用户 2026-12-31 要求改为**显式调用**，不自动触发。

## 决策

1. **默认 `idle`**：插件不随用户回合重置、不要求 `classify`、不拦截任何工具、不要求任何流程动作；日常任务零介入。
2. **显式触发（只看用户消息；判定前剥离注入块）**：仅当用户消息为 `/pipeline` 斜杠命令（位于**消息开头**：`/pipeline`、`/pipeline start`、`/pipeline <任务>`，允许紧跟空格/冒号/逗号）或明确祈使口语（「走流水线」「走 pipeline」「进入流水线」「启动流水线」「开始流水线」「跑流水线」等）时，`agent/pre-step` 把会话置为 `align` 并开启原有六环硬门。**不触发**：纯讨论（「把 pipeline 改成显式调用」「按 pipeline 规范来」）、疑问句（「为什么走流水线会卡住？」「要不要走流水线？」）、否定句（「不要走流水线」「不想走流水线」「没走流水线之前一切正常」）、非消息开头的 `/pipeline`（引用/代码块）。判定与 `lastUserText` 捕获前剥离 T3/DSH 注入块（`<t3_code_instructions>`、`<user_request>`、`<system-reminder>`、`<environment_details>`、`<runtime_info>`、`<state>`、`<pull_request_linking>`）。判据：`lib.isTriggerUtterance` / `lib.isExitUtterance` / `lib.stripInjectedBlocks`。
3. **模型不得自行激活/退出**：`idle`/`done` 下调 `pipeline action="start"` 仅当 `triggerTurn === turn`（触发语来自**当前用户回合**）且 `lastUserText` 匹配触发判据时放行，否则被拒 `PIPELINE_NOT_USER_TRIGGERED`；触发语绑定当前回合，跨回合不残留（新回合无触发时 `lastUserText` 被覆盖、`triggerTurn` 清空）。活跃态下无用户退出语调 `stop` 被拒 `STOP_NOT_USER_AUTHORIZED`；`idle`/`done` 下 `stop` 幂等返回 ok。
4. **触发后直接从 `align` 起步**：退役 `classify` 动作、L0–L3 级别、`triage` 状态与 L0 只读终态；`pipeline` 工具保留 `start / advance / status / override / stop`。
5. **生命周期**：活跃状态跨用户回合保持到 `finish → done`；`done` 后下一新用户回合回 `idle`（再触发可重新激活）。用户中途说「退出流水线 / 停止 pipeline / 不用走流水线了 / 停止走流水线 / 取消走流水线」→ 回 `idle`（新回合或同回合文本变化都生效）。`override` 逃生语语义不变（仅用户原话、下一新回合清除），且只清 override、不重置 stage。
6. **硬门全部保留**（ADR-0011 的 align/plan 只读＋计划文件、plan 证据＋验证＋批准、execute 验证证据、simplify 记录、review 双轴、finish 四项齐全、advance 只能进下一环、跳环续跑走 `start`）。补充：`start` 更换 `planPath` 时 `planApproved` 重置为 false（新计划需重新审批）；`start` 允许把已完成计划接入为 `done`。
7. **旧状态迁移**：v1 状态文件（`version !== 2`、含 `level`、或 stage 非法）读入时**整份重置为 `idle`**（清 `planPath`/`planApproved`/`override`/`triggerTurn`，history 追加 `reset-legacy`），避免旧活跃态的硬门延续到新版本；判据：`lib.normalizeLoadedState`。
8. **纯函数分层**：触发/退出/override 判定、`applyPreStep`、`normalizeLoadedState`、动作分发 `decideAction`、`gateForAdvance`、`advanceTarget`、`toolGateDecision` 都在 `lib.js`；`index.js` 只做 state 读写与 DSH 事件/工具接线，便于单测覆盖。
9. **文档同步**：本仓 `pipeline/SKILL.md`、`pipeline/AGENT.md`、`CONTEXT.md`、`pipeline.md` 描述与 README/AGENTS 清单、ADR-0011 修订行；magpie library instructions §4 与 skills 副本（`magpie library sync`）；brain 插件 `README.md`、`M3-M4-draft.md` 历史标注、计划 121 修订横幅。

## 质量轮落修（2026-12-31）

三路独立只读子代理（简化轮 / Standards 轴 / Spec 轴）审查后落修并复测：

- 触发/退出判据：补否定（不想/不要自动/没说/没走/别把）、疑问（为什么/是什么/要不要/走不走/用不用/是否）、讨论（按 pipeline 规范来）、非消息开头 `/pipeline` 反例；去掉弱动词「按/用/执行」；补「停止走流水线」「取消走流水线」；`/pipeline：`、`/pipeline，` 允许紧跟标点；注入块剥离（真实 T3 状态样本含 46KB 注入块）；同回合文本变化也判定 trigger/exit。
- 状态：v1（含 `execute` 等活跃 stage）整份重置；`triggerTurn` 绑定当前回合，`done` 时清空；新回合空文本清空 `lastUserText`；`start` 接受已完成计划 `done`；`planPath` 变化重置 `planApproved`。
- 可测性：抽出 `decideAction`、`normalizeLoadedState`、`stripInjectedBlocks`；测试从 17 项扩到 28 项，覆盖 start/stop/override/advance/迁移/注入剥离/同回合判定。
- 文档：统一触发词与 `stop` 语义（活跃态校验、idle/done 幂等）；CONTEXT 词条不复述判据并补 `idle` 术语；根 `pipeline.md` description 与 README/AGENTS 清单标明默认 idle/显式触发；ADR-0011 加修订行；插件 README/M3-M4/计划 121 同步标注；去除重复横幅与近重复生命周期段落。

## 后果

- 普通任务不再被 `PIPELINE_TRIAGE_REQUIRED` 拦截；想要硬门必须在消息里显式 `/pipeline` 或明说走流水线。
- 模型若自行激活会被门禁拒绝；用户中途可显式退出；旧 v1 活跃态不会继续生效。
- `acp-enhanced` profile 继续安装插件；desktop 等未装插件的 profile 不受影响。
- 已知限制：触发判据是启发式正则——「不得不走流水线」会被否定过滤（罕见）；口语「用流水线做」不再触发（请用 `/pipeline` 或「走/跑/进入/启动/开始 流水线」）；升级时 v1 状态整份重置，旧活跃流水线需用户重新触发并从计划文件 `start` 续跑。
- 历史文档 ADR-0011 与插件 `M3-M4-draft.md` 保留原设计记录（后者加历史草稿标注）。

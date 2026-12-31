# ADR-0011: pipeline — DSH 六环工作流水线（agent-pipeline 重写与退役）

- 日期：2026-12-31
- 修订（2026-12-31）：入口改为「默认 idle、用户显式触发」，退役 triage / classify / L0–L3——见 ADR-0012
- 前序：ADR-0004（agent-pipeline）
- 依据：brain 计划 121（`.agents/plans/brain/121-dsh-pipeline-redesign.md`）

## 背景

`agent-pipeline` 是跨 agent 的七环编排（追问→计划→审阅→执行→简化→审查→收尾…），带托管模式与多计划外层循环。实际使用中 `research`/`tdd` 从未触发，质量环靠模型自觉。DSH 成为主入口后改用**插件硬门**。

## 决策

- 技能改名为 **`pipeline`**（本仓 `pipeline/`），**DSH-only**：六环＝对齐→计划→执行→简化→审查→收尾；`research` 并入②的 `## Context` 取证门；`tdd` 并入③的验证先行门。
- **硬门由 `dsh-pipeline` 插件执行**（brain `code/ai/agent-harness/dsh-pipeline/`）：triage 自动入场、每用户回合重置、`align/plan` 只读＋只写计划文件、`plan→execute` 需证据＋验证＋`exit_plan_mode` 批准、`execute→simplify` 需验证证据、`simplify→review` 需简化记录、`review→finish` 需双轴记录、`finish→done` 需四项齐全＋状态已完成；`advance` 只能进下一环，跳环续跑走 `start`；override 仅用户原话。
- **声明接口变更**：`TEMPLATE.md` 精简为 6 必填（计划落点／报告落点／门禁命令／审查基准／红线／提交纪律）＋可选补充；删 `模式`／`力度阈值`／`质量轮触发`／`TDD 风味`／`托管默认`。
- **退役**：`agent-pipeline/` 目录与清单条目移除；七环／托管／多计划外层循环／上下文卫生不再有效（历史见 ADR-0004）。交叉引用统一改 `pipeline`。
- **版本**：沿用 `VERSION=0.1.4`（不手改）；下次发布由 `release-skill.yml` bump 生成 `pipeline-v0.1.5` 起的新 tag 序列。

## 影响

- 四处项目 `AGENTS.md`（brain／tenant／papr／skills）同步为 `pipeline` 声明；全局指令 §4 改指 `pipeline`。
- 与 `mattpocock-skills-dsh` 插件重名的 23 个库技能从 `~/.agents/skills` 移出（备份 `~/.agents/skills-moved-mattpocock-20261231b/`），DSH 用插件版；注意 `magpie library sync` 会重建共享软链，需再次清理或 `magpie library skill off-here`（本机限制）。

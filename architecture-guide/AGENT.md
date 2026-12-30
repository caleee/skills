# AGENT.md — architecture-guide

> 完整定义见 [`SKILL.md`](SKILL.md)；项目声明模板见 [`TEMPLATE.md`](TEMPLATE.md)；三流程见 `flows/`；16 个知识块见 `blocks/`。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 新项目 / 新模块 / 搭架子 / 定分层与边界 | 先判 Tier（SKILL §2）→ 读 `flows/design.md` → 按需读 blocks |
| 结构变更 / 抽接口 / 拆模块 / 解循环 / 遗留改造 | 读 `flows/refactor.md` → 按需读 blocks |
| 架构评审 / code review 分层依赖问题 / 质量轮 | 读 `flows/review.md` → 以 block 16 为入口下钻 |
| 问"这块代码该放哪层 / 要不要抽接口" | 先读项目声明（`AGENTS.md ## 架构` + `.architecture-guide.toml`），再按需读对应块 |
| 琐碎改动（Tier 0/1） | 直接改，不套流程 |

## 加载路线（不要全量加载）

按 `SKILL.md §1`：读 SKILL → 判 Tier（§2）→ 选一条 `flows/` → 只读流程指向的 `blocks/`。溯源查 `references/sources.md`，术语查 `references/glossary.md`。

## 项目声明（判据来自 skill，取值来自项目声明）

声明段与 `.architecture-guide.toml` 模板见 `TEMPLATE.md`；无声明 → 用默认模板并在输出中标注「未声明（使用默认模板）」。

## 输出约定

- 引用判据用 `AG-<块>-<条>`（如 `AG-02-03`）
- 评审 finding：级别（阻断 / 建议 / 提示）＋ 判据 ID ＋ 位置证据 ＋ 建议修法
- 权威源冲突 → 取更新/更权威源并并列溯源；「实践观察」单列，不冒充权威

## 参考

- `references/sources.md` — 权威源索引（按块）
- `references/glossary.md` — 术语表
- `TEMPLATE.md` — `## 架构` 段 + `.architecture-guide.toml` 模板
- `references/architecture-guide.schema.json` — 声明配置 schema（概念版；机器校验用 `scripts/arch_check.py validate-config`）
- `references/review-report.template.md` — 评审报告模板 · `references/adr.template.md` — ADR 模板

## 可选检测器（scripts/arch_check.py，Python stdlib，非强制）

```bash
python3 <skill>/scripts/arch_check.py validate-config --config .architecture-guide.toml
python3 <skill>/scripts/arch_check.py check --root . [--json]
```

- 只做三类高确定性检查：`layer_violations`（跨层 import 不在 `[dependencies]` 允许表；`[modules.*].allowed` 同样校验跨模块依赖）、`framework_leaks`（`[forbidden]` 前缀出现在该层）、`cycles`（`[modules]` 模块级环；未配置 `[modules]` 时文件级环）；按 `[checks]` 的 `error|warn|off` 决定退出码。
- 只写 `[layers]` 未写 `[dependencies]` 时视为不允许任何跨层依赖（与「未列即违规」一致）。
- 只支持 Python 项目，导入根为项目根与 `src/`；其他布局/非 Python 栈用生态工具（见 `blocks/16-review-and-enforcement.md`）。

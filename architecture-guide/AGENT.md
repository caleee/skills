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

1. 读 `SKILL.md`（触发/分级/索引）
2. 选一条 `flows/<flow>.md`
3. 只读该流程"按需加载"列出的 `blocks/NN-*.md`
4. 需要溯源时查 `references/sources.md`；术语拿不准查 `references/glossary.md`

## 项目声明（判据来自 skill，取值来自项目声明）

```markdown
## 架构（architecture-guide 声明）
- 风格：<clean | hexagonal | layered | modular-monolith | microservices | custom>
- 层（由内到外）：<domain → application → adapters → infrastructure>
- 依赖规则：<依赖只向内；跨模块/跨域只经 …>
- 禁止依赖：<domain 层禁 …>
- 机器可读配置：`.architecture-guide.toml`
- 决策记录：`docs/adr/`
```

无声明 → 用默认模板并在输出中标注「未声明（使用默认模板）」。

## 输出约定

- 引用判据用 `AG-<块>-<条>`（如 `AG-02-03`）
- 评审 finding：级别（阻断 / 建议 / 提示）＋ 判据 ID ＋ 位置证据 ＋ 建议修法
- 权威源冲突 → 取更新/更权威源并并列溯源；「实践观察」单列，不冒充权威

## 参考

- `references/sources.md` — 权威源索引（按块）
- `references/glossary.md` — 术语表
- `TEMPLATE.md` — `## 架构` 段 + `.architecture-guide.toml` 模板

# ADR-0009：本仓采用 architecture-guide 声明与首次自评审落地

- 状态：已接受
- 日期：2026-12-30
- 前序：ADR-0008（architecture-guide skill）

## 背景

`architecture-guide` v0.1.0 写成后（2026-12-30 提交 `8f13392`、`163e660`），用其 `flows/review.md` 对**本仓**做了首次整仓架构评审（Tier 2，只读）。评审结论：本仓无 `.architecture-guide.toml` 与 `AGENTS.md` `## 架构` 段（未声明）；根清单与真实 skill 目录漂移（`md-bundle` 自 2026-11-06 起存在，但 AGENTS.md / README.md / CONTEXT.md 未登记）；测试/CI 适应度函数覆盖不均（`agent-doctor/scripts/doctor.sh` 无回归测试；CI 只校验 3 个入口，实际共 10 个：8 个 `cli/<name>` + `doctor.sh` + `arch_check.py`）。

需要裁决：本仓如何落地架构声明与这些修补；哪些"不美"作为取舍接受。

## 决策

1. **采用 `modular-monolith` 声明**：`.architecture-guide.toml` 的 `[modules]` 每个 skill 一项（`paths = ["<name>.md", "<name>/**"]`、`allowed = []`），表达「skill 间禁止代码依赖、各自独立发布」；`AGENTS.md` 增 `## 架构（architecture-guide 声明）` 段写人类可读取值、目录约定（`cli/<name>` 为主，`scripts/*` 两处例外）与已知取舍。
2. **关掉 AST 机械检测**：本仓无 import 级分层边界（skill 间零代码依赖、无外部框架），`[checks]` 三类置 `off`；适应度函数改由 `tests/` 承担：
   - `tests/test_skills_manifest.py` 锁 `AGENTS.md` 清单 / `README.md` 表格 / `.architecture-guide.toml` `[modules]` 与 skill 目录一致（防 `md-bundle` 式漏登）；
   - 同一测试枚举 `*/cli/*` 逐个 `--help` 冒烟；
   - 新增 `tests/test_agent_doctor.py` 覆盖 `doctor.sh` 的 `bash -n` / `--help` / 未知参数退出码 2；
   - CI 的「各 CLI 可解析」改为自动枚举全部入口（不再手列 3 个）。
3. **补登 `md-bundle`**：补入 `AGENTS.md` 清单、`README.md` 表格、`CONTEXT.md` 术语表。
4. **证据摘要入仓**：`.agents/architecture-guide/` 的试点报告与质量轮报告留在本地（gitignored），摘要落入 `docs/architecture-guide/pilot-evidence.md`（`docs/{skill}/` 参考文档约定），供仓内检索与复用。
5. **接受并显式登记的取舍**（不改）：
   - 大单文件 CLI（`office-docs` ≈3.5k 行、`llm-wiki` ≈1.3k 行）暂不拆分——单文件自包含便于 `git archive` 发布；后续如需还债，可在 skill 目录内拆子模块（发布包仍自包含）；
   - 测试以 CLI 公开面与 `SourceFileLoader` 直载内部并存——单文件/无扩展名入口下可接受；
   - 跨 skill 文档互引仅作路由/边界说明，已确认无代码级依赖；与 `architecture-guide` 的严格自包含口径不同，保留；
   - 发布（tag / `workflow_dispatch`）仍由人执行（沿用 AGENTS.md 红线）；`architecture-guide-v0.1.0` 尚未发布。

## 后果

- **合规**：新增/删除 skill 需同步四处——`AGENTS.md` 清单、`README.md` 表格、`.architecture-guide.toml` `[modules]`、重生成 `skills.json`；前三者由 `tests/test_skills_manifest.py` 自动拦漂移，`skills.json` 由 `gen_skills_json.py --check` 拦。
- **评审基线**：后续架构评审按本声明 + `docs/architecture-guide/pilot-evidence.md` 取值，不再标「未声明」。
- 本 ADR 不影响任何 skill 的 `VERSION`（未手改）；不改变既有发布机制（ADR-0001）。

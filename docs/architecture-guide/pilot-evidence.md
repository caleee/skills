# architecture-guide — 试点与评审证据摘要

> `architecture-guide` 写成后的实战记录摘要（入库版；详版报告留在本机 `.agents/architecture-guide/` 与 `.agents/reviews/`，不入仓）。最近更新：2026-12-30。

## 1. 开发期试点（2026-12-30，只读）

| 试点 | 流程 | 目标 | 结果 | 回流修补 |
|---|---|---|---|---|
| brain（`~/Documents/repository/brain`） | `flows/design.md`（Tier 2） | 验证设计流程 + 声明草案 | 3 备选→选 layered；**发现真实缺陷**：`cli/brainlib/commands/assets.py ↔ plans.py` 循环依赖 | design 步 7：只读/试点场景声明与 ADR 只写报告不写目标仓 |
| tenant（`multi-tenant/*`） | `flows/review.md`（域聚焦） | 验证评审流程 + 声明机制 | R1/R2 静态扫描 0 违规（与 ArchUnit 一致）；3 建议（`mt-org-service` 缺 ArchUnit、缺声明、`PushController` 直连 Mapper）+ 2 提示 | review 步 1：无声明时从 `AGENTS.md`/`README`/`docs`/`ADR`/守卫推断取值，不硬套 Clean 四层；TEMPLATE 补 modular-monolith（feature-first）示例 |
| GitHub 真实项目 × 2 轮（9 + 9 类） | `flows/review.md`（只读） | 验证跨技术栈适用性 | 18 个代表仓（Web 分层 / SPA / Python 库 / Clean 六边形 / 模块化单体+DDD / 微服务 / Android / 嵌入式 C / 小脚本 ML / Go CLI / SwiftUI / dbt / Rust CLI / K8s controller / TS monorepo / UI 组件库 / Rust 运行时 / C 图形库）；**无声明推断生效 18/18（两轮各 9/9）**；AG-16-11 时效命中（archived、停更仓） | TEMPLATE 补 monorepo 模板；block 15 增 AG-15-16..20、block 06 增 AG-06-12、review 步 1 推断来源补 `README/docs/ADR` |

## 2. 质量轮与检测器

- 质量轮两轮（简化轮 / Standards 轴 / Spec 轴 / 终审）：自包含化（去第三方 skill 点名并由测试锁住）、blocks 结构修复、`arch_check.py` 6 处修复、schema↔validator 对齐、来源补齐、AG-ID 纪律（当时 222 条，块内连续/跨文件引用可解析；本轮新增 AG-15-21 后 223 条）。
- `architecture-guide/scripts/arch_check.py`（Python stdlib AST，可选）：单测覆盖于 `tests/test_arch_check.py`；在 brain 冒烟时检出 `assets ↔ plans` 循环。

## 3. 本仓首次自评审与落地（2026-12-30）

- 按 `flows/review.md` 对 `skills` 仓做整仓只读评审（Tier 2）。当时**未声明**；发现：缺声明、`md-bundle` 根索引漏登、`doctor.sh` 无回归测试、CI 只校验 3 个入口（共 10 个）、布局/大文件/证据入库等提示。
- 落地见 `docs/adr/0009-adopt-architecture-guide-self.md`：补 `.architecture-guide.toml`（`[modules]` 每 skill 一项、`allowed = []`）+ `AGENTS.md` `## 架构` 段；补登 `md-bundle`；`tests/test_skills_manifest.py` 增索引同步 / `[modules]` 同步 / 全 CLI `--help` 冒烟；新增 `tests/test_agent_doctor.py`；CI 自动枚举 CLI；本文件入库作证据摘要。
- 结论：本仓作为**文档/包型单仓**（无 import 级边界），`arch_check` 三类 AST 检测收益低（`[checks]` 关）；有效的是清单/结构/索引同步测试作适应度函数——该场景已回流为 `architecture-guide` 的 AG-15-21。

## 4. 本地详版路径（不入仓）

- 试点：`.agents/architecture-guide/pilot-brain.md`、`pilot-tenant.md`、`pilot-github.md`、`pilot-github-round2.md`、`pilot-summary.md`
- 质量轮：`.agents/reviews/13-architecture-guide-quality-round.md`、`13-architecture-guide-final-review.md`
- 计划：`.agents/plans/self/13-architecture-guide.md`

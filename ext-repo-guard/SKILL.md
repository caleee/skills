---
name: ext-repo-guard
description: 外部只读参考仓治理 — 整棵树去写权限锁定／按清单精确解锁、钉生产分支、更新、修剪分支、可写副本；只读参考仓与可写小仓边界清晰
---

# ext-repo-guard — 外部参考仓只读治理

把一棵**被调研的外部仓目录树**（只读参考、无提交权限）锁成文件系统只读，并钉在配置的生产分支上；解锁只走本 CLI，确保可逆。

> **一句话原则**：外部仓的**写权限由 CLI 管**——锁定＝整棵去写位（含 `.git`），解锁＝按落盘例外清单精确还原；**禁止手工 `chmod`**。

## §1 定位与边界

- **管**：外部只读参考仓（`ext-repos/` 式目录树）的物理只读锁定、生产分支钉住、更新/清理、可写副本复制。
- **不管**：内嵌**可写**小仓的双轨 Git 管理（大仓/小仓索引、提交节奏、快照）→ 归 `nested-repos` skill。
- **不管**：普通仓的 git 提交规范 → 归 `commit-message`。
- **零项目路径假设**：判据在本文件；项目取值（外部仓目录、分支映射、素材目录）走项目根 `.ext-repo-guard.toml` ＋ `AGENTS.md` 声明段（模板见 [`TEMPLATE.md`](TEMPLATE.md)）。

## §2 核心原则

1. **物理只读**：整棵目录树（工作区＋`.git`，含素材目录）去写位。读取、`git status`／`log`／`branch` 正常；写入、`checkout`、`commit`、`fetch` 一律失败。解锁只走 `ext-repo-guard unlock`。
2. **精确可逆**：锁前把「非默认」权限记入例外清单（如 pack 文件的 `444`）；解锁按清单原样还原，不把文件放宽成 644。无清单时回落为「加回用户写位」。
3. **钉生产分支**：本地同名分支 = `origin/<branch>`；`[defaults] branch` 为缺省（默认 `prd`），`[repo."<相对路径>"] branch` 按仓覆写。更新走 `update --apply`（解锁 → fetch → reset → clean → 重锁）。
4. **不原地构建**：需要编译或跑起来时 `copy <仓>` 到可写副本，不改只读原件；查其他分支用 `git show origin/<branch>:<path>`、`git grep <ref>`，不切分支。
5. **写操作默认预演**：`pin`／`update`／`prune` 缺省只打印计划，确认后加 `--apply`；`--dry-run` 阻止一切实际变更；`-h/--help` 任意位置只打印帮助、不触发真操作。

## §3 命令面（`cli/ext-repo-guard`）

| 命令 | 作用 |
|---|---|
| `status` | 各仓锁定状态／当前分支／脏文件数／与 `origin/<branch>` 的领先落后 |
| `pin [仓…] [--apply]` | 舍弃工作区改动、fetch 后切到配置的生产分支，随后整棵树上锁 |
| `update [仓…] [--apply]` | 解锁 → fetch → reset 到 `origin/<branch>` → clean → 重锁 |
| `prune [仓…] [--apply]` | 删除除生产分支外的本地分支与 `origin/*` 远程跟踪分支 |
| `lock [--dry-run]` | 对配置的外部仓目录整棵树去写权限（含 `.git`） |
| `unlock [--dry-run]` | 按落盘的例外模式清单精确恢复写权限 |
| `copy <仓> [目标目录]` | 把外部仓复制为可写副本（默认 `<项目根>/.ext-repo-guard/work/<仓>`） |

**公共旗标**：`--root DIR`（项目根：`--root` → `EXT_REPO_GUARD_ROOT` → 向上找 `.ext-repo-guard.toml` → `.git`）／`--json`／`--apply`／`--dry-run`／`--no-fetch`。
仓名可用相对路径（`ext-repos/pm/foo`）、目录名或去掉根前缀的相对路径；同名命中多仓时报错，要求写更精确路径。

**配置**（项目根 `.ext-repo-guard.toml`，缺省 `[root] dir = "ext-repos"`、`[defaults] branch = "prd"`）：

```toml
[root]
dir = "ext-repos"
# 可选：素材子目录（随整棵树一起锁，状态输出时显示）
assets = ["nacos", "db"]

[defaults]
branch = "prd"

[repo."ext-repos/pm/example-repo"]
branch = "dev"
```

**状态文件**：锁清单 `<项目根>/.ext-repo-guard/modes.json`；可写副本默认 `<项目根>/.ext-repo-guard/work/`。

## §4 判定与安全

- **仓发现**：`[root] dir` 下含 `.git`（目录或文件）的目录自动视为外部仓，无需逐仓登记；新增外部仓默认受同一套治理。
- **`pin`/`update` 预检**：目标 `origin/<branch>` 不存在时直接报错（先解锁并手动 `fetch` 或修正分支映射），不静默跳过。
- **默认分支名拼写**按 `[repo]` 覆写优先于 `[defaults]`；`prune` 只保留映射的生产分支（本地＋远程跟踪）。
- **大小写不敏感文件系统**：上游同目录同时提交仅大小写差异的同名文件时，对 `samefile` 证明是同一文件的索引项标 `skip-worktree` 并警告；大小写敏感 FS 上两个不同文件不做标记。
- **失败可观测**：单仓失败不阻断其余仓；`pin`/`update`/`prune` 无论成败都尝试重新上锁，并把重锁失败单独报出。

## §5 与其它 skill 的边界

| skill | 管什么 | 交叉点 |
|---|---|---|
| `nested-repos` | 大仓内嵌**可写**小仓的双轨 Git 管理 | 外部**只读**参考仓归本 skill；可写小仓归它 |
| `commit-message` | 提交信息格式 | 本 skill 不做提交 |

## §6 变更记录

- 2026-12-30：初版（自 tenant `tzkit.extcmd` 外置；`--root` ＋ `.ext-repo-guard.toml` 通用化）。

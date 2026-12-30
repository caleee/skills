# TEMPLATE.md — ext-repo-guard 项目声明模板

把下面这段粘进项目的 `AGENTS.md`（或等价常驻指令文件），并在项目根放 `.ext-repo-guard.toml`。

> 只写**指针与取值**，不复制 skill 判据。

## 声明段模板

```markdown
## 外部仓只读治理（ext-repo-guard 声明）

> 外部参考仓是**只读参考**（被调研仓，无提交权限）；取值 `.ext-repo-guard.toml`，操作用 `ext-repo-guard`。

- **物理只读**：整棵外部仓目录树（工作区＋`.git`）去写权限；解锁只走 `ext-repo-guard unlock`，禁止手工 `chmod`。
- **钉生产分支**：本地同名分支 = `origin/<branch>`；映射以 `.ext-repo-guard.toml` 为准，新增外部仓默认 `<defaults.branch>`。
- **更新/清理**：`ext-repo-guard update --apply`、`pin --apply`、`prune --apply`（缺省只预演）。
- **不原地构建/运行**：需要编译用 `ext-repo-guard copy <仓>` 到可写副本；查其他分支用 `git show origin/<branch>:<path>`。
- **检查**：`ext-repo-guard status`。
```

## 配置模板（项目根 `.ext-repo-guard.toml`）

```toml
# ext-repo-guard — 外部仓只读治理（CLI 读取）
# 仓由「目录下含 .git」自动发现，无需逐仓登记；默认钉 [defaults].branch，例外按仓覆写。
# 改分支映射后跑 `ext-repo-guard pin --apply` 收敛并重新上锁。

[root]
dir = "ext-repos"
# 可选：素材子目录名（随整棵树一起锁，status 时展示）
assets = ["nacos", "db"]

[defaults]
branch = "prd"

[repo."ext-repos/demo/example-repo"]
branch = "dev"
```

## 字段说明

| 字段 | 取值 |
|---|---|
| `[root] dir` | 外部仓目录（相对项目根；缺省 `ext-repos`） |
| `[root] assets` | 可选素材子目录列表（仅展示用） |
| `[defaults] branch` | 缺省生产分支（缺省 `prd`） |
| `[repo."<相对路径>"] branch` | 按仓覆写生产分支（键为相对项目根路径） |

## 状态与默认路径

| 用途 | 路径 |
|---|---|
| 锁例外清单 | `<项目根>/.ext-repo-guard/modes.json` |
| 默认可写副本 | `<项目根>/.ext-repo-guard/work/<仓名>` |

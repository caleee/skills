# TEMPLATE.md — nested-repos 项目声明模板

把下面这段粘进项目的 `AGENTS.md`（或等价常驻指令文件）。**这是常驻指针**：它保证 agent 每轮都能看到「这里有小仓」，从而在动手前加载 `nested-repos` skill。

> 只写**指针与取值**，不复制 skill 判据。

---

## 声明段模板

```markdown
## 大小仓（nested-repos 声明）

> 本仓为 nested-repos 结构。操作小仓前先加载 skill `nested-repos`。

- **大仓**：本仓根目录（个人工作仓；逐文件跟踪小仓源码，小步提交）
- **小仓**：
  - `<path/a>/`：团队仓，工作分支 `dev-<user>`，local identity `<team-email>`
  - `<path/b>/`：同上
- **小仓确认**：默认不动；用户明确说提交/推送才弹选单确认
- **版本**：真源 `<台账路径>`；bump 命令 `<bump 命令>`；提交信息 `<type>: 摘要（vX.Y.Z）`
- **换行符**：小仓 `.gitattributes` 为 `* text=auto eol=lf`，`*.cmd` 例外 CRLF
- **IDE**：Zed Git 面板为单仓视图，固定选大仓（`Select a repository…`）
```

## 字段说明

| 字段 | 取值 |
|---|---|
| 大仓 | 外层仓根目录；说明其定位与提交节奏 |
| 小仓路径 | 每个内嵌独立仓的相对路径 |
| 主分支 | 远端主分支名（`main` 或 `master`，按团队平台） |
| 工作分支 | `dev-<user>`（每人一个，从主分支新建） |
| local identity | 团队要求的 `user.name` / `user.email` |
| 确认方式 | 默认「不动」；用户明确说提交/推送后走 `AskUserQuestion` 选单 |
| 版本真源 | 项目声明的发布版本台账路径（如 `infra/<env>/versions.tsv`）；无台账的项目写「工件版本字段」 |
| bump 命令 | 递增台账版本的命令（如 `tz mt release bump <目标> [patch|minor|major]`） |
| 提交信息 | 小仓变体：`<type>: 摘要（vX.Y.Z）`；格式本体归 `commit-message` |
| 门禁 | 小仓提交前的构建/测试命令 |
| IDE | 默认 Zed；写明面板固定选大仓 |

## 配置模板（项目根 `.nested-repos.toml`）

`cli/nested-repos snapshot` 读本文件（给机器读；`AGENTS.md` 声明段只给人／agent 读）：

```toml
[snapshot]
# 小仓相对大仓的路径列表（每项须是含 .git 的嵌套仓）
repos = [
  "multi-tenant/mt-platform-service",
  "multi-tenant/mt-platform-web",
  "multi-tenant/mt-org-service",
]
```

## 可选：项目级检查命令

若项目有统一脚本（`tz`／`make`／`pnpm`），可在声明段补一行：

```markdown
- **门禁**：小仓提交前运行 `<命令>`；换行符体检 `<命令>`
```

# AGENT.md — github-repo-search

> 判据见 [`SKILL.md`](SKILL.md)。本文件给运行时用法：命令面、输出与退出码、测试、扩展点。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 找开源项目 / 找库 | `cli/github-repo-search search -q "<英文关键词>" ...` |
| 多组关键词合并找 | 重复 `-q`（一次进程内合并去重筛选） |
| 候选体检（README/元数据） | `cli/github-repo-search inspect owner/repo ...` |
| 只要机器可读 | 任一子命令加 `--json` |
| 只读查询而非找项目 | 不需要本 skill，直接用 `gh` |

## 命令面（`cli/github-repo-search`）

### `search`

```bash
github-repo-search search -q QUERY [-q QUERY...]
    [--min-stars 100] [--days 365] [--limit 10]
    [--sort stars|updated|best-match] [--json]
```

- 对每个 `-q` 自动追加 `stars:>=N` 与 `pushed:>=YYYY-MM-DD`（若 query 里已有同名限定符——含 `-stars:` / `-pushed:` 否定写法——则不重复追加）。
- 调 `gh search repos --limit max(limit*3,30) [--sort <sort>] --json ... -- <query>`（`--` 终止符保证 `-` 开头的查询按搜索词处理，不被当旗标）。
- `--sort` 透传：`stars` / `updated` 传 `--sort`（`updated` 时 gh 按 `updatedAt` 预取、本地再按 `pushedAt` 重排）；**`best-match` 不传 `--sort`**（gh 默认即 best-match，传该值会被 gh 拒绝）。
- 合并多个查询结果：按 `fullName`（大小写不敏感）去重；过滤 archived / fork / 低于 `--min-stars` / 超过 `--days` 未 push / 缺 `pushedAt`；按 `--sort` 排序（`stars`＝stars 降序（同星按 push 时间）；`updated`＝最近 push 降序；`best-match`＝保持 gh 原始顺序）；截断到 `--limit`。
- `--json` 输出筛选后的原样字段数组。
- 人读输出 Markdown 对比表（序号/项目/Stars/最近 push/语言/License/简介）。

### `inspect`

```bash
github-repo-search inspect OWNER/REPO [OWNER/REPO...]
    [--readme-chars 1200] [--json]
```

- 每仓三取：`gh api repos/<slug>`（元数据）、`releases/latest`（可无）、`readme`（`Accept: application/vnd.github.raw`，可无）。
- README 清洗：去 HTML 注释与标签、badge/图片、链接转文本、标题去 `#`、压缩空行，截断到 `--readme-chars`（超出加 `…`）。
- 单仓失败（404/无权限/格式错/非对象 JSON）→ 该项带 `error`，继续处理其余；全部失败退出码 2；但 `gh` 缺失/未登录属**环境级**错误（`GhEnvError`），直接退出码 1，不当普通单仓失败。
- `--json` 输出每仓对象数组：`repo,url,description,stars,forks,language,license,archived,pushedAt,createdAt,topics,openIssues,homepage,latestRelease,readme[,error]`。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功（search 有结果 / inspect 至少一仓成功） |
| 1 | 用法或环境错误（参数错或非法数值、`gh` 缺失或未登录、全部查询失败） |
| 2 | 无结果（search 筛选后 0 条 / inspect 全部仓库级失败——不含 `gh` 缺失/未登录） |

## 依赖

- `python3`（stdlib only：`argparse`/`json`/`re`/`subprocess`/`datetime`；`gh` 调用带 60s 超时）
- `gh` CLI 已安装并 `gh auth login`（本机已具备；scope 含 `repo` 即可）

## 冒烟与测试

```bash
python3 -m unittest discover -s tests -v    # 仓根运行；tests/test_github_repo_search.py 用 mock gh，不联网
github-repo-search/cli/github-repo-search --help
github-repo-search/cli/github-repo-search search -q "mcp server" --limit 3
github-repo-search/cli/github-repo-search inspect cli/cli --readme-chars 200
```

## 架构

```
github-repo-search/
├── SKILL.md      判据：触发条件 / 五步工作流 / 输出模板 / 失败边界
├── AGENT.md      本文件（运行时指引）
├── VERSION       semver（首次 0.1.0；由发布 workflow bump）
└── cli/github-repo-search  单文件 stdlib-only CLI：search / inspect
```

- `run_gh()` 是唯一外部调用点（`subprocess.run([gh, ...])`）：负责 `gh` 缺失、未登录、非零退出转 `GhError`。
- 纯函数（`build_search_query` / `filter_and_rank` / `clean_readme`）与 I/O 分离，测试直接覆盖。

## 扩展点

- **新增筛选维度**：`filter_and_rank`（例如 license 白名单、`--language` 透传）。
- **新增元数据字段**：`inspect_repo` 的 `info.update({...})` 与 `_inspect_block`。
- **换 gh 路径**：`--gh <path>`（顶层或子命令位置均可）。
- **扩展搜索排序**：`search` 子命令 `--sort` choices 与 `filter_and_rank` 的排序分支。

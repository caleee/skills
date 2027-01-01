# AGENT.md — github-repo-search

> 判据见 [`SKILL.md`](SKILL.md)。本文件给运行时用法：命令面、JSON 字段、退出码、测试、扩展点。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 找开源项目 / 找库 | `cli/github-repo-search search -q "<英文关键词>" ...` |
| 多组关键词合并找 | 重复 `-q`（一次进程内合并去重筛选） |
| 候选体检（元数据 + README 摘要） | `inspect owner/repo ...` |
| 多候选并排对比（不读 README） | `compare owner/repo-a owner/repo-b ...` |
| 看依赖规模与安装提示 | `deps owner/repo ...` |
| 读关键文件确认 API/用法/限制 | `read owner/repo PATH [--ref ...]` |
| 找代码用法、已知 issue/PR | `search-code -q ...` / `search-issues -q ...` |
| 只要机器可读 | 任一子命令加 `--json` |
| 只读查询（不涉及找项目/选型） | 不需要本 skill，直接用 `gh` |

## 命令面（`cli/github-repo-search`）

所有子命令支持 `--gh <path>`（顶层或子命令位置均可）与 `--json`。参数非法/缺省用法错误统一退出码 1。

### `search`

```bash
github-repo-search search -q QUERY [-q QUERY...]
    [--min-stars 100] [--days 365] [--limit 10]
    [--language LANG] [--license SPDX] [--topic TOPIC ...]
    [--include-archived] [--include-forks]
    [--sort stars|updated|best-match] [--json]
```

- 每个 `-q` 自动追加 `stars:>=N` 与 `pushed:>=YYYY-MM-DD`；再按需追加 `language:<LANG>`、`license:<SPDX>`、每个 `topic:<TOPIC>`。若 query 里已有同名限定符（含 `-stars:` 等否定写法）则不重复追加；含空白的限定值会加双引号。
- 调 `gh search repos --limit max(limit*3,30) [--sort <sort>] --json ... -- <query>`（`--` 终止符保证 `-` 开头的查询按搜索词处理）。
- `--sort`：`stars` / `updated` 传 `--sort`（`updated` 时本地按 `pushedAt` 重排）；`best-match` 不传（gh 默认即 best-match）。
- 合并多查询按 `fullName` 去重；过滤 archived / fork（除非 `--include-archived` / `--include-forks`）/ 低于 `--min-stars` / 超过 `--days` 未 push / 缺 `pushedAt`；按 `--sort` 排序后截断到 `--limit`。
- 部分查询失败：stderr 打 `⚠`，其余结果照常；全部查询失败退出 1。
- `--json` 输出筛选后的原样字段数组；人读输出 Markdown 对比表（序号/项目/Stars/最近 push/语言/License/简介）。

### `inspect`

```bash
github-repo-search inspect OWNER/REPO [OWNER/REPO...] [--readme-chars 1200] [--json]
```

- 每仓取：`gh api repos/<slug>`（元数据 + `sizeKB`、`defaultBranch`）、`releases/latest`（可无）、`readme`（`Accept: application/vnd.github.raw`，可无）；再由 `fetch_repo_summary` 统一成摘要对象。
- README 清洗：去 HTML 注释与标签、badge/图片、链接转文本、标题去 `#`、压缩空行，截断到 `--readme-chars`（超出加 `…`）。
- 单仓失败（404/无权限/格式错/非对象 JSON）→ 该项带 `error`，继续处理其余；全部失败退出 2；`gh` 缺失/未登录属环境级错误（`GhEnvError`），直接退出 1。
- `--json`：每仓对象数组，字段 `repo,url,description,stars,forks,language,license,archived,pushedAt,createdAt,topics,openIssues,homepage,sizeKB,defaultBranch,latestRelease,readme[,error]`。

### `compare`

```bash
github-repo-search compare OWNER/REPO OWNER/REPO [...] [--json]
```

- 至少 2 个仓库（否则用法错 1）。
- 每仓只取元数据 + latest release（**不读 README**）；单仓失败带 `error` 不中断。
- 人读输出并排表：Stars / Forks / 语言 / License / 最近 push / 归档 / Open issues / 最新 Release / 体积(KB)。
- `--json`：与 `inspect` 同构的摘要对象数组（无 `readme`）。
- 退出码：任意成功 0；全部仓库级失败 2。

### `deps`

```bash
github-repo-search deps OWNER/REPO [...] [--json]
```

- 列仓库根目录（`gh api repos/<slug>/contents`），只读取**根部** 8 种标准清单文件的文本：`package.json`、`pyproject.toml`、`requirements.txt`、`Cargo.toml`、`go.mod`、`composer.json`、`pubspec.yaml`、`Gemfile`。
- 解析出依赖名与数量（`count`），并给出安装提示（`install`：npm install / pip install . / pip install -r requirements.txt / cargo fetch / go mod download / composer install / flutter pub get / bundle install）；不解析锁文件，不递归子目录/多包仓库。
- 读取失败进 `errors`；清单能读到但无法解析时依赖为空列表（不记 `errors`）；`gh` 环境错误直接抛。
- `--json`：每仓 `{repo,url,manifests:{<file>:{dependencies:[...],count:N,install:"..."}},errors:[...]}`；整仓失败为 `{repo,url,error}`。
- 退出码：任一仓有清单 0；全无清单/全失败 2。

### `read`

```bash
github-repo-search read OWNER/REPO PATH
    [--ref REF] [--start-line 1] [--max-lines 0] [--max-chars 8000] [--json]
```

- 经 `gh api repos/<slug>/contents/<path>[?ref=...] -H "Accept: application/vnd.github.raw"` 读取单文件（计入 core 配额）；`PATH` 必须是仓库内相对路径（禁止绝对路径与 `..`）。
- 行窗口：先按 `--start-line`（1 起）切，再按 `--max-lines`（0=不限）切；随后按 `--max-chars` 截断字符。默认 8000 字符，适合分段读取大文件。
- 人读输出 `# repo/path @ ref` + 内容；截断时尾注 `… [已截断：共 N 行，自第 S 行起返回 M 行；可调大 --max-chars / --max-lines 或分段读取]`。
- `--json`：`{repo,path,ref,startLine,totalLines,lineCount,content,truncated,truncatedBy}`（`truncatedBy` 为 `chars` / `lines` / `""`）；失败：`{repo,path,error}`。
- 退出码：成功 0；仓库/路径/API 失败 2；`gh` 环境错误 1。

### `search-code`

```bash
github-repo-search search-code -q QUERY [-q QUERY...] [--language LANG] [--limit 10] [--json]
```

- 调 `gh search code --limit N --json "path,repository,sha,textMatches,url" [--language LANG] -- <query>`；多查询合并按 `url` 去重、截断到 `--limit`。
- 查询串经 `_query_args` 按 shell 规则拆成独立词传给 gh（`gh search code/issues` 会把含空格的单个参数当成短语）；引号内空格保留为一个短语。
- 需登录；GitHub 代码搜索为旧索引，结果可能不全。
- 人读表格：仓库 / 文件 / 命中片段 / 链接。
- `--json`：gh 返回的原始字段数组。
- 退出码：有结果 0；无结果 2；全部查询失败 1。

### `search-issues`

```bash
github-repo-search search-issues -q QUERY [-q QUERY...] [--state open|closed] [--limit 10] [--json]
```

- 调 `gh search issues --limit N --json "number,title,state,isPullRequest,repository,url,updatedAt,commentsCount" [--state ...] -- <query>`；多查询去重截断。
- 查询串同样按 shell 规则拆词（如 `-q "repo:cli/cli bug"` → `repo:cli/cli` `bug`）。
- 人读表格：仓库 / 类型(PR|Issue) / 状态 / # / 标题 / 更新时间 / 链接。
- `--json`：gh 返回的原始字段数组。
- 退出码：有结果 0；无结果 2；全部查询失败 1。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功：search 有结果 / inspect·compare·deps 有任一成功项 / read 成功 / search-code·search-issues 有结果 |
| 1 | 用法或环境错误：参数非法/缺失、`gh` 缺失或未登录、search 或 search-code/search-issues 全部查询失败 |
| 2 | 无结果或对象级失败：search 筛选后 0 条；inspect/compare 全部仓库级失败；deps 无清单或全失败；read 读取失败；代码/issue 搜索无结果 |

## 依赖

- `python3`（stdlib only：`argparse`/`json`/`re`/`subprocess`/`datetime`/`urllib.parse`，以及 Python ≥3.11 自带的 `tomllib`；缺失时 `pyproject.toml` 走正则回退）
- `gh` CLI 已安装并 `gh auth login`
- 搜索接口的 GitHub 配额：search 约 30 次/分钟、core 约 5000 次/小时、code search 约 10 次/分钟；`--limit` 与深读范围要克制

## 冒烟与测试

```bash
python3 -m unittest discover -s tests -v     # 仓根运行；tests/test_github_repo_search.py 用 mock gh，不联网
python3 -m unittest tests.test_github_repo_search -v
github-repo-search/cli/github-repo-search --help
github-repo-search/cli/github-repo-search search -q "mcp server" --limit 3
github-repo-search/cli/github-repo-search compare cli/cli BurntSushi/ripgrep
github-repo-search/cli/github-repo-search deps cli/cli --json
github-repo-search/cli/github-repo-search read cli/cli README.md --max-lines 40 --max-chars 1200
github-repo-search/cli/github-repo-search search-code -q "package main" --language Go --limit 3
github-repo-search/cli/github-repo-search search-issues -q "repo:cli/cli bug" --state open --limit 3
```

## 架构

```
github-repo-search/
├── SKILL.md      判据：定位边界 / 触发 / 六步工作流 / 输出模板 / 失败边界 / CLI 速查
├── AGENT.md      本文件（运行时指引）
├── VERSION       semver（由发布 workflow bump）
└── cli/github-repo-search   单文件 stdlib-only CLI（约 1180 行）
```

- `run_gh()` 是唯一外部调用点（`subprocess.run([gh, ...])`）：负责 `gh` 缺失、未登录、非零退出转 `GhError`；环境错误为 `GhEnvError`（子类）。
- 纯函数（`build_search_query` / `filter_and_rank` / `clean_readme` / `fetch_repo_summary` 的摘要组装、`read_file` 的行窗截断逻辑、`parse_manifest` 的各清单解析器、`_match_snippet`）与命令层分离，测试直接覆盖。
- 网络只在 `run_gh`；测试全部注入 fake `gh` 脚本/函数，不联网。

## 扩展点

- **新增筛选维度**：`build_search_query`（限定符追加/去重/引号）与 `filter_and_rank`（过滤口径、排序）。
- **新增元数据字段**：`fetch_repo_summary` 的 `summary.update({...})`、`_inspect_block` / `_compare_table` / `_dep_*` 渲染。
- **新增依赖清单**：在 `_parse_<kind>` 里解析，并注册到 `_MANIFEST_PARSERS`、`MANIFEST_NAMES`、`MANIFEST_INSTALL_HINTS`。
- **换 gh 路径**：`--gh <path>`（顶层或子命令位置均可）。
- **扩展搜索排序**：`search` 子命令 `--sort` choices 与 `filter_and_rank` 的排序分支。

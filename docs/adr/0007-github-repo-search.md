# ADR-0007：github-repo-search —— 「找 GitHub 项目」用 gh CLI skill 而非 GitHub MCP

- 状态：已接受
- 日期：2026-12-24
- 前序：ADR-0004（agent-pipeline）

## 背景

用户需要「按需求在 GitHub 找合适开源项目 / 做选型对比」，希望有开关机制（不常用、担心 MCP 常驻 token）。评估了官方 GitHub MCP（`github/github-mcp-server`，支持 `--toolsets`/`--read-only`/remote）与社区 `YJGGZHK/github-search-skill`：

- 本机已装并登录 `gh` CLI（scope 含 repo），`gh search repos` + `gh api` 覆盖搜索 / 元数据 / README / issue-PR 读写；
- 官方 MCP 的工具 schema 与 server 进程对「偶尔找项目」不划算（本机已开 `ENABLE_TOOL_SEARCH` 仍不如走现成 Bash）；
- 社区 skill 底层用 WebSearch 搜 `site:github.com ... stars:>1000 2025`（不解析 GitHub 限定符），且 0 star、一年未更新；其「自动触发 + 筛选对比」编排思路可取。

## 决策

1. 不装 GitHub MCP、不采用社区 skill；在本仓新增 **`github-repo-search`** skill（只读、不依赖 MCP）：
   - `cli/github-repo-search`（stdlib Python）：`search` 多查询合并去重筛选（默认排除 archived/fork、stars≥100、pushed 近 365 天、按 stars top 10，参数可覆盖）＋ `inspect`（元数据 + latest release + README 前 1200 字纯文本）。
   - `SKILL.md`：中文需求→英文关键词扩展、WebSearch 仅候选不足时补线索且命中必须回 `gh api` 验真、输出对比表+选型建议+Sources；默认触发词限于「找 GitHub 项目/开源项目/类似项目/参考实现/技术选型/找库/哪个库好」，不为裸「我想做一个 X」触发；`user-invocable: true`。
2. 本机生效：真源在本仓，`~/.claude/skills/github-repo-search` 与 `~/.agents/skills/github-repo-search` 直接软链到真源目录（不经 magpie library）。
3. 未来若需要 GitHub 写操作 / Copilot 委派等专属能力，再评估官方 GitHub MCP（届时用 `--toolsets` 裁剪 + `--read-only` + 开关），不预装。

## 影响

- 零常驻 token（不改任何 MCP 配置）；`gh` 未登录/缺失时 CLI 以退出码 1 并提示 `gh auth login`。
- 术语 `github-repo-search` 已登记入 `CONTEXT.md`；回归网 `tests/test_github_repo_search.py`（mock gh，无网络）。

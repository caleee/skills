---
name: github-repo-search
description: 在 GitHub 找合适开源项目 — gh 搜索为主干，关键词扩展、合并去重筛选，读 README/release 元数据做对比；候选不足时 WebSearch 补线索并回 gh 验真。用户说「找 GitHub 项目 / 开源项目 / 类似项目 / 参考实现 / 技术选型 / 找库 / 哪个库好」时使用。
user-invocable: true
---

# github-repo-search — GitHub 开源项目搜索

> **一句话原则**：**判据来自本 skill，数据来自 gh 实测** —— stars／push 时间／链接只引用脚本输出，不凭记忆、不编造。

## 定位与边界

- **管**：按需求找 GitHub 开源项目、做选型对比（搜索 → 筛选 → 读 README／元数据 → 推荐）。
- **不管**：在仓库里写代码、clone、安装依赖、GitHub 写操作（issue/PR/评论）——找项目场景**只读**；其它 GitHub 操作按 `gh` 常规方式处理（本 skill 不装 MCP）。
- **底层**：`gh` CLI（已登录）＋ `cli/github-repo-search`（stdlib-only 薄脚本）。**不依赖 MCP**，无常驻工具 schema 开销。
- **数据可信**：脚本输出的 stars／pushedAt／license／README 是实测值；WebSearch 仅用于发现候选，**不得引用 WebSearch 里的数字**（须回 `gh api` 复核）。

> 下文的 `<skill>` 指本 skill 目录（如 `~/.claude/skills/github-repo-search`）。

## §1 触发条件

**自动触发**（`description` 命中）：用户明确提到——
- 「找 GitHub 项目 / 开源项目 / 类似项目 / 参考实现」
- 「有什么库 / 哪个库好 / 用哪个开源方案 / 技术选型 / 对比开源」
- 「GitHub 上有没有做 X 的」

**不触发**（避免误触发）：
- 裸的「我想做一个 X」「如何实现 Y」——除非同时表达「找现成的 / 开源项目 / 参考实现」。
- 普通编码、调试、命令咨询。

也可手动 `/github-repo-search` 调用。

## §2 工作流（五步）

### 1. 需求解析 → 关键词扩展（2–3 组查询）
- 抽：**核心功能**、**技术栈/语言**、**形态**（库/CLI/服务/模板）、**约束**（license、维护状态）。
- 中文 → 英文关键词；补 1–2 个同义词/社区惯用词（例：后台管理→`admin dashboard`；低代码→`low-code`；堡垒机→`bastion`）。
- 每组查询只放 1–2 个核心词 ＋ 必要限定符（`language:go` / `topic:cli`）；**不要堆成一句长 query**（命中会骤减）。

### 2. 调 `search`（多查询合并去重筛选）
```bash
python3 <skill>/cli/github-repo-search search \
  -q "admin dashboard vue" -q "vue3 admin template" \
  --min-stars 100 --days 365 --limit 10 --sort stars
```
- 默认口径：排除 archived/fork；`stars >= 100`；`pushed` 近 365 天；按 stars 降序 top 10。
- 可覆盖：`--min-stars` / `--days` / `--limit` / `--sort stars|updated|best-match`；用户明说门槛时按其改。
- 退出码 2（无候选）：放宽一档（如 `--min-stars 30 --days 730`）重试一次，并在输出说明已放宽。

### 3. WebSearch 补位（**仅候选不足时**）
触发：`search` 候选 < 3 个有意义结果，或中文语义需求难以翻成英文词。
- 用 WebSearch 搜 `site:github.com ...`、awesome list、对比文章，抽取候选 `owner/repo`。
- **每个候选必须**回 `gh api repos/<owner>/<repo>`（或 `inspect`）验真：存在、stars、pushedAt、archived。
- 输出中标 `来源：WebSearch 补位 → gh 已验真`；**stars/时间一律用 gh 实测值**，不引用搜索摘要里的数字。

### 4. 调 `inspect`（对比前体检）
```bash
python3 <skill>/cli/github-repo-search inspect owner/repo-a owner/repo-b --readme-chars 1200
```
- 每仓：stars、最近 push、语言、license、archived、topics、open issues、latest release、README 纯文本摘要（去 badge/HTML，默认前 1200 字符）。
- 单仓失败（404/无权限）不中断批处理，输出带 `error`；全部失败退出码 2。

### 5. 筛选 → 对比 → 推荐
- 剔除：archived、停更（>1 年无 push）、明显不符技术栈/语言、license 不满足用户要求（用户有要求时）、明显玩具但需求是生产可用。
- 排序依据：**契合度 > 活跃度（pushedAt） > stars**；stars 只是热度参考，不单独下结论。
- 按 §3 模板输出（中文）。

## §3 输出模板

```md
我找到 N 个相关开源项目（gh 实测数据，<日期>）。

| # | 项目 | Stars | 最近 push | 语言 | License | 简介 |
|---|------|------:|-----------|------|---------|------|
| 1 | [owner/repo](url) | 12345 | 2026-11-20 | Go | MIT | 一句话简介 |

### 逐个点评
1. **owner/repo** — 是什么 / 为什么适合你 / 注意点（README 提到的限制、依赖、维护节奏）。
...

### 选型建议
- 如果你要 <场景 A> → **owner/repo**（理由）
- 如果你要 <场景 B> → **owner/repo**（理由）

Sources:
- [owner/repo](url)
```
- 表格/链接必须来自脚本实测输出；缺失字段写 `—`，**不得编造 stars 或时间**。

## §4 失败与边界

| 情况 | 处置 |
|---|---|
| `gh` 未安装 / 未登录 | 脚本退出 1 并提示；引导 `gh auth login`（读公开仓库有登录态即可，勿要求额外 scope） |
| search 无候选 | 放宽参数重试一次；仍无 → 说明并建议 WebSearch 补位 / 调整关键词 |
| 部分查询 / 部分仓库失败 | search 部分查询失败：stderr 给 ⚠；inspect 单仓失败：该项带 `error`；其余结果照常输出，结论里注明缺失项 |
| 限流 | 减少 `-q` 数量与 `--limit`；GitHub search 约 30 次/分钟 |
| 用户要写操作（建 issue/PR） | 超出本 skill 边界：按 `gh` 常规方式单独确认后做，不走本 skill |

## §5 CLI 速查

命令面：`search`、`inspect`（详见 [`AGENT.md`](AGENT.md) 与 `--help`）。

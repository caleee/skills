# AGENT.md — llm-wiki

> 判据见 [`SKILL.md`](SKILL.md)；项目声明模板见 [`TEMPLATE.md`](TEMPLATE.md)。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 新建/重组知识库 | 先定三层（源/编译/出口），再按 P1–P4 排目录；站点交 brain `site` |
| 目录"越用越乱" | `llmwiki lint` 看超预算目录 → 按 P2/P3 重新分组 |
| 收尾/定期体检 | `llmwiki lint --semantic` ＋ 交叉引用核对 |
| 交付成品 | 出口层材料化；**源层不得直转出口** |
| 上游代码变了 | `llmwiki drift` 找过期的分析篇 |

## 快速开始

```bash
# 1) 读项目声明（AGENTS.md 的 `## 知识库` 段）；无声明则用最小默认
# 2) 体检（默认：目录预算／断链；可选 --semantic / --orphans）
llmwiki lint

# 3) 导航与站点（P4；VitePress-only，归 brain CLI 的 site 域）
brain site nav build
brain site check-deps
brain site build --strict
brain site serve start
```

## 架构

```
llm-wiki/
├── SKILL.md      判据（零项目路径假设）
├── TEMPLATE.md   项目声明段 + .llm-wiki.toml 模板
├── AGENT.md      本文件（运行时指引）
├── VERSION       semver（发布用）
└── cli/llmwiki   CLI：stdlib-only 知识治理（lint/drift/export/pdf/move/clean）
```

- **配置有两条互不代替的读取路径**（判据见 `docs/adr/0005-llm-wiki.md` 决策表）：
  - **CLI（机器值）**：命令行参数 → `.llm-wiki.toml` → 内置默认。`AGENTS.md` 的声明段**不参与**。
  - **agent／人（自然语言）**：`AGENTS.md` 的 `## 知识库` 声明段 ＋ `.llm-wiki.toml`。
  - 项目根定位：`--root` → `LLMWIKI_ROOT` 环境变量 → 向上按 `.llm-wiki.toml` → `.git` **分轮**查找（站点目录不再作为知识 CLI 的根标记）。
- **CLI 写文件只发生在这些命令**：`export` 的 `llms.txt`；`pdf` 的 `<outdir>/<stem>-N.mmd|.png` 与 `<stem>.pdf.md`；`move` 的移动与链接重算；`clean --apply` 的替换。其余只读。
- **站点构建/导航不在本 CLI**：`brain site` 负责 VitePress 的 `check-deps`/`build`/`deploy`/`serve`/`nav build` 及 `sidebar.auto.mts`/`config.mts` 写盘；MkDocs 与 `site.backend` 已退役。

## 扩展点

- **新增 lint 规则**：在 `cli/llmwiki` 加 `_lint_xxx(root, cfg) -> list[str]`，返回**已带 `[标签]` 前缀的字符串**（`cmd_lint` 只做拼接与计数）；规则须**机械可判**（有明确判据），启发式类归 `--semantic`。
- **导航生成器**：已迁到 brain CLI `site` 域（`brain/cli/brainlib/commands/site.py`），本 CLI 不再扩展 nav/站点后端；知识侧只扩展 lint / drift / export / clean 等判据。
- **新增知识 lint 规则**：加 `_lint_xxx(root, cfg) -> list[str]`；只做目录预算／断链／标记密度类机械判据，不引入站点导航可达性（归 brain site 构建校验）。

## 与其它 skill 的边界

| skill | 管什么 | 交叉点 |
|---|---|---|
| `pipeline` | **时间轴**：何时做哪一步 | 其收尾环引用本 skill 的落库判据 |
| `brain site`（CLI 域，非 skill） | VitePress 站点：构建/服务/部署/导航生成 | 本 skill 只提供知识判据与 lint；站点配置 `.vitepress/config.mts` 归 brain site |
| `plan-persist` | 执行期看板（`.agents/plans/`） | 本 skill 的「计划落点」声明指向它 |
| `domain-modeling` | 领域术语与 ADR | 术语表/ADR 归它；目录结构归本 skill |
| `writing-for-agents` | 怎么写给 agent 看的文档 | 本 skill 的文件本身按其规范写 |

## 注意事项

- **不要**在本 skill 里写任何具体项目的路径——那会立刻造成「判据 vs 取值」双真源（历史教训：路由行内联阈值）。
- 项目声明段只写**取值**，不写判据；判据永远只有一份（`SKILL.md`）。

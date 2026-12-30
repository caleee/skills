# AGENT.md — office-docs

> 判据见 [`SKILL.md`](SKILL.md)；项目声明模板见 [`TEMPLATE.md`](TEMPLATE.md)。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 改汇报 pptx 的文字 | `dump`/`find` 拿 ref → `set --at <ref> --text …` |
| 表格加/删行、批量填表 | `add-row`/`del-row`/`fill-table` |
| 画架构图（方框＋连线） | `add-shape`/`add-connector`；容器框标题用 `--anchor t --align l` |
| 拼图（克隆/移动/改尺寸/层级） | `copy-shape`/`move-shape`/`resize`/`reorder` |
| 换模板里的图 | `media` 找 imageN → `put-image`（同名同扩展名） |
| 把 xlsx 区域搬进 pptx | `xlsx dump` 看结构 → `pptx add-table --from <xlsx> --range <区域>` |
| md 表格 → xlsx | `xlsx from-md <md> --out <xlsx>` |
| 脚本生成的页面 | `pptx lint` 先拦越界／表格撑高；`pptx preview` 出逐页 PNG 肉眼核对 |
| 图／文字塞不进框 | `image-fit --box w,h` 先算落位与显示比例；`text-fit` 算折行与最大字号（`--apply` 降字号） |
| 收尾自证 | `pptx check [--render]`；差异 `pptx diff` 回填 md |
| 把 pptx／docx／xlsx 逆推成 md | `{pptx,docx,xlsx} to-md <文件>`（pptx：形状段落＋表格＋讲稿备注；docx：pandoc gfm；xlsx：逐 sheet 管道表） |
| 手改过的 office 文件回填 md 源 | `{域} backfill-md <源.md> --base <旧> --edited <新>`（默认只报告；`--apply` 原地写并留 `.bak.md`；`--json`） |
| docx／xlsx 差了什么 | `docx diff <旧> <新>`／`xlsx diff <旧> <新>`（`{ref,old,new}`） |
| md → 对外 docx | `docx render <src.md> --out <X.docx>`（模板由 `.office-docs.toml [docx].template` 指定） |
| 批量出交付 Word | `docx build [--only 前缀]`；一致性校验 `docx verify` |
| 交付目录树 | `docx tree build`（幂等建树）／`docx tree check`（镜像校验） |
| docx 出口自检 | `docx check <docx|目录|--all>`（内部编号／AI 字样／外链／IP／内部路径／结构） |
| mermaid 配图 | `docx figure <src.mmd> --out <X.png>` |

## 快速开始

```bash
# 1) 看结构、拿 ref
office-docs pptx dump deck.pptx
office-docs pptx find deck.pptx "低阈值预算"

# 2) 定点改（默认就地＋备份；--out 另存）
office-docs pptx set deck.pptx --at slide2!tbl0.r1.c2 --text "新描述"

# 3) 几何体检 + 逐页预览（脚本生成时先跑，省掉「改一次渲染一次」）
office-docs pptx lint deck.pptx
office-docs pptx preview deck.pptx

# 3.5) 排版前先算：图放多大会糊、这段字多大能放下
office-docs pptx image-fit deck.pptx --at slide2!pic[0] --box 340,212
office-docs pptx text-fit  --text "人员自动落到租户" --width 340 --height 60

# 4) 自证 + 回填
office-docs pptx check deck.pptx
office-docs pptx diff deck.pptx.bak.pptx deck.pptx

# 5) DOCX：渲染 / 自查 / 批量交付（需本机 pandoc；模板见 [docx].template）
office-docs docx init --out tpl.docx
office-docs docx render draft.md --out draft.docx --template tpl.docx
office-docs docx check draft.docx
office-docs docx build && office-docs docx verify

# 6) 逆推 md 与差异回填（三域通用：to-md／diff／backfill-md；默认只输出/只报告，不写源）
office-docs pptx to-md deck.pptx --out deck.md
office-docs pptx backfill-md 大纲.md --base base.pptx --edited edited.pptx
office-docs pptx backfill-md 大纲.md --base base.pptx --edited edited.pptx --apply   # 留 大纲.bak.md
office-docs xlsx to-md 表.xlsx
office-docs xlsx diff base.xlsx edited.xlsx --json
office-docs docx to-md 文档.docx --media-dir media
```

## 架构

```
office-docs/
├── SKILL.md      判据（零项目路径假设）
├── TEMPLATE.md   项目声明段 + .office-docs.toml 模板
├── AGENT.md      本文件（运行时指引）
├── VERSION       semver（发布用）
└── cli/office-docs   CLI：单文件 stdlib-only（pptx 定点编辑 + xlsx 读取/导入 + docx 渲染/校验/目录树 + 三域逆推 md／diff／backfill-md）
```

- **单文件自包含**：`cli/office-docs` 由 tenant `tzkit.report`（pptx／xlsx）＋ `tzkit.docxcmd`（docx）合并而成，`git archive` 单 skill 打包即完整可复现。
- **配置双路径**：CLI（机器值）读 `--root`／`--baseline-dir`／`OFFICE_DOCS_BASELINE`／`.office-docs.toml`（`[baseline]` 与 `[docx]` 段）；`AGENTS.md` 声明段**只给 agent／人读**，CLI 不读。
- **CLI 写文件的命令**：`set`／`add-*`／`del-*`／`move-shape`／`copy-shape`／`resize`／`reorder`／`fill-table`／`row-height`／`font-size`／`put-image`／`xlsx from-md`／`to-md --out`／`backfill-md --out|--apply`（写 md 源，`--apply` 留 `<名>.bak.md`）；其余只读。就地写回一律先备份。

## 扩展点

- **新增 pptx 子命令**：在 `cli/office-docs` 的 `pptx_main` 加分支（参数用 `_opt_val`／`_positionals`／`_missing_opt_value` 做严格解析，或 `_opt`／`_flag`），实现放 pptx 段；落盘必须 `ET.fromstring` 写前自检 ＋ 走 `_write_verified`。
- **新增 xlsx 输出**：在 xlsx 段加 `write_*`（零依赖手写部件），沿用 `write_table` 的「目标已存在默认拒绝、`--force` 覆盖」约定。
- **改基线判定**：`_is_readonly_baseline` 读 `CFG["baseline"]`（已配置化，不再硬编码路径）。
- **新增 docx 子命令**：在 `docx_main` 加分支（参数解析用 `_opt_val`／`_positionals`），取值走 `_docx_cfg()`（读 `.office-docs.toml` `[docx]` 段）；删改 DOCX 代码不要碰 pptx 的 `render`／`check` 同名函数（docx 侧以 `_dx_` 前缀隔离）。

## 注意事项

- **不要**在本 skill 里写任何具体项目路径——那会立刻造成「判据 vs 取值」双真源。
- 改**表格**后必跑 `check --render`；`dump`／`diff`／`ET` **都查不出**静默丢行与超页被裁。
- 多 run 段落（一段被拆成多段格式）默认拒绝改写，须 `--run N` 或 `--merge`。

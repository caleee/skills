# TEMPLATE — 项目声明段与配置

> 复制到项目 `AGENTS.md`（声明段）＋ 项目根 `.office-docs.toml`（可选配置）。

## 一、`AGENTS.md` 声明段

> **只写本 skill 独有取值**。落库分流（决策台账／计划／设计稿／时间线／环境事实）**归
> `agent-pipeline` 的 `## 工作流水线` 声明段**，本节**不重复**——两处都写＝双真源。

```markdown
## 办公文档

> 判据见 `office-docs` skill。

- 只读模板基线：`docs/report/template/`（就地改写需 `--force`，`--out` 另存不受限）
- 机器可读配置：`.office-docs.toml`
- 门禁：`office-docs pptx check <产出.pptx>`
```

**字段含义**：这条声明段是给 **agent／人**读的**自然语言取值**；**CLI 本身不读** `AGENTS.md`（它只读 `.office-docs.toml` 与命令行参数）。未声明则走内置默认（基线 `docs/report/template`）。

## 二、`.office-docs.toml`（项目根，可选）

```toml
[baseline]
# 只读模板基线目录（相对项目根）；落在其内的文件就地改写需 --force。
# 设为 "-" 或空串表示本工程不设只读护栏。
dir = "docs/report/template"
```

## 二·补、`.office-docs.toml` 的 `[docx]` 段（docx 域，可选）

| 字段 | 含义 |
|---|---|
| `template` | 模板 docx（缺省 `.office-docs/docx-template.docx`） |
| `skeleton` | 骨架样例 md（仅 init 提示用，可选） |
| `clean_rules` | 出口清洗规则集 JSON（未配置只跑 docx 固有检查） |
| `allowed_ips` | 对外稿允许写明的 IP 白名单（可选） |
| `delivery_root` / `source_root` | 正式交付目录与 md 真源影子目录 |
| `gitkeep` | 空目录保形文件名（缺省 `.gitkeep`） |
| `internal_path_dirs` | 内部路径拦截的目录名清单（可选；未配只拦绝对路径） |
| `attachment_dirs` | 正式目录允许的附件子目录对（可选） |
| `[docx.tree]` | 结构真源：二级 → 三级 → `[文档名…]` |

```toml
[docx]
# 模板 docx（render/build/verify 用；缺省 .office-docs/docx-template.docx，可 `office-docs docx init` 重建）
template = "templates/接口文档模板.docx"
# 骨架样例 md（仅 init 提示用，可选）
skeleton = "templates/骨架样例.md"
# 出口清洗规则集（JSON：common.report / common.replace 正则；未配置则只跑 docx 固有检查）
clean_rules = "docs/delivery/clean-rules.json"
# 对外稿允许写明的 IP 白名单（可选）
allowed_ips = ["10.0.0.1"]
# 正式交付目录与 md 真源影子目录（相对项目根；tree/build/verify/check --all 用）
delivery_root = "交付文档"
source_root = "交付文档-md源"
# 正式交付目录允许的附件子目录对（非 Word 证据包；不要求 md 真源镜像）
attachment_dirs = [["08系统测试", "05-性能测试结果附件"], ["10系统验收", "10.源代码"]]

# 正式目录空目录保形文件名（默认 .gitkeep）
gitkeep = ".gitkeep"
# 对外稿内部路径拦截的仓内目录名清单（未配则只拦 /Users/… 与 ~/… 绝对路径）
internal_path_dirs = ["docs", "tools", ".agents", ".tmp"]

# 交付目录树结构真源：二级目录 → 三级目录 → [文档名, ...]
[docx.tree."00项目立项"]
"01-立项材料" = ["项目立项报告"]
"02-合同与协议" = ["项目合同与协议"]
```

## 三、最小可用步骤

```bash
office-docs pptx dump deck.pptx            # 看结构、拿 ref
office-docs pptx find deck.pptx "关键词"    # 按文本找 ref
office-docs pptx set deck.pptx --at slide1!sp[2] --text "改一下"
office-docs pptx check deck.pptx           # 自证
```

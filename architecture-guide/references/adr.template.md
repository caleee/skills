# ADR-<NNNN>：<简短决策标题>

- 状态：<Proposed | Accepted | Superseded by ADR-XXXX | Deprecated>
- 日期：<YYYY-MM-DD>
- 决策人 / 参与者：<...>
- 关联：<前序 ADR / 计划 / 判据 AG-xx-yy>

## 背景（Context）

<问题与约束；技术、组织、业务因素；现有方案的痛点。列出候选方案及各自利弊。>

## 决策（Decision）

<采用什么；用肯定语气（"我们将采用 …"）。>

## 后果（Consequences）

- 正面：<...>
- 负面 / 代价：<...>
- 中性 / 待观察：<...>

## 备选方案（Alternatives，可选）

| 方案 | 优点 | 缺点 | 为何未选 |
|---|---|---|---|
| <A> | … | … | … |

## 约束 / 合规（Compliance，可选）

<哪些守卫/检查保证该决策被执行：ArchUnit / arch_check.py / 测试 / lint。>

## 复核触发（Revisit when，可选）

<什么条件下重新评估该决策（前提变化、规模阈值、新版本发布等）。>

## 备注（Notes，可选）

<链接、证据、相关讨论。>

---

> 纪律：Accepted 后不编辑内容；变更则新写 ADR 并把旧 ADR 状态改为 `Superseded by ADR-XXXX`（双向链接）。
> 模板参考：Nygard 2011 五字段（Title/Status/Context/Decision/Consequences）+ 可选 Compliance/Notes/Alternatives（`Fundamentals of Software Architecture` Ch19）。

# AGENT.md — ext-repo-guard

> 判据见 [`SKILL.md`](SKILL.md)；项目声明模板见 [`TEMPLATE.md`](TEMPLATE.md)。

## 何时用本 skill

| 场景 | 动作 |
|---|---|
| 看外部参考仓状态 | `ext-repo-guard status` |
| 锁定整棵外部仓树 | `ext-repo-guard lock` |
| 解锁（唯一合法方式，禁手工 chmod） | `ext-repo-guard unlock` |
| 把外部仓更新到上游生产分支 | `ext-repo-guard update --apply` |
| 修正外部仓分支映射后收敛 | `ext-repo-guard pin --apply` |
| 清理非生产分支 | `ext-repo-guard prune --apply` |
| 外部仓不能原地编译 | `ext-repo-guard copy <仓> [目标]` |

## 快速开始

```bash
# 1) 看状态（取值见项目根 .ext-repo-guard.toml）
ext-repo-guard status

# 2) 锁定 / 解锁
ext-repo-guard lock
ext-repo-guard unlock

# 3) 更新（先预演，再 --apply）
ext-repo-guard update
ext-repo-guard update --apply

# 4) 需要可写副本
ext-repo-guard copy pm/example-repo
```

## 架构

```
ext-repo-guard/
├── SKILL.md       判据（零项目路径假设）
├── TEMPLATE.md    项目声明段 + .ext-repo-guard.toml 模板
├── AGENT.md       本文件（运行时指引）
├── VERSION        semver（发布用）
└── cli/ext-repo-guard  CLI：单文件 stdlib-only
```

- **配置双路径**：CLI（机器值）读 `--root`／`EXT_REPO_GUARD_ROOT`／`.ext-repo-guard.toml`；
  `AGENTS.md` 声明段**只给 agent／人读**，CLI 不读。
- **状态落点**：`<项目根>/.ext-repo-guard/modes.json`（锁例外清单）、
  `<项目根>/.ext-repo-guard/work/`（默认可写副本目录）。
- **自包含**：来自 tenant `tzkit.extcmd`，skill 内不依赖任何外部包。

## 注意事项

- **不要**在本 skill 里写任何具体项目路径——那会立刻造成「判据 vs 取值」双真源。
- `lock` 后目录树只读；后续要 `update`／`pin`／`prune` 必须经 CLI（内部会自动解锁→操作→重锁）。
- 外部**只读**参考仓归本 skill；内嵌**可写**小仓归 `nested-repos`。

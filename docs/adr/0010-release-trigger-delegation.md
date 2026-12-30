# ADR-0010：发布触发委托 agent 与发版后版本文件同步

- 状态：已接受（用户 2026-12-30 指示「开工」）
- 日期：2026-12-30
- 前序：ADR-0001（版本与发布策略）；修订 ADR-0001 的触发方式与 bump commit 内容

## 背景

发布原为：人去 GitHub 网页手动 `Release Skill` workflow（`workflow_dispatch`）→ 远端 bump `VERSION` → commit → tag → Release。用户希望改为：**在会话里点名某 skill → agent 在本机触发远端 Action**。并追问两点：

1. Action 自动升版（bump `VERSION`）后的自动提交机制是否还有必要保留？
2. 若保留，发版后本地需要把版本文件 pull 回来。

取证：

- 本机 `gh` 已登录（token scopes 含 `workflow`）；`Release Skill` workflow active；历史有成功 `workflow_dispatch` run。
- `.github/workflows/release-skill.yml:69-83`（改前）：bump 步骤只写 `<skill>/VERSION` 并 `git add "<skill>/VERSION"`；**未重生成 `skills.json`** → bump 后 `skills.json` 的 `version` 滞后，`scripts/gen_skills_json.py --check` / `tests/test_skills_manifest.py::test_skills_json_in_sync` 会红（下一次非 `[skip ci]` push 的 CI 即失败）。
- `AGENTS.md` 红线原为「不手改 VERSION；不 push、不打 tag、不 workflow_dispatch 发布——发布是人的动作」。

## 决策

1. **保留自动升版 + 自动提交**：`VERSION` bump → commit → tag → Release 由同一 workflow 原子完成，不改为本地手动改 VERSION/打 tag（保持 `VERSION` ↔ tag ↔ Release 一致；延续「不手改 VERSION」红线）。
2. **修补 bump commit**：workflow 在写新版本号后同批执行 `python3 scripts/gen_skills_json.py` 并 `git add "<skill>/VERSION" skills.json`，bump commit 同时更新派生清单。
3. **新增 `scripts/release.sh <skill>`**（agent 与人均可用）：
   - 静态校验：skill 名合法、`<skill>.md` / `<skill>/` / `<skill>/VERSION` 存在、semver 合法、目标 tag 本地不存在；
   - 真实触发前检查：当前在 `main`、工作区干净、`git fetch origin main` 后本地与 `origin/main` **齐平**（领先或落后都拒绝，否则 bump 后版本推算错位或无法 fast-forward 拉回）；本地 `.git/release.lock.d` 互斥锁防并发；
   - 触发：`gh workflow run release-skill.yml --ref main -f skill=<skill>`，按 `--event workflow_dispatch` 的 `databaseId` 定位新 run（初始 `gh run list` 失败即报错退出；出现多个新 run 报错不猜）；
   - 等待 run 完成（轮询 `gh run view`），失败即非零退出并输出 run URL；
   - 成功后（merge 前复检工作区干净）：`git fetch --tags origin main && git merge --ff-only origin/main` **拉回 bump commit**，用 `HEAD:<skill>/VERSION` 校验 `== 新版本`，并 `python3 scripts/gen_skills_json.py --check` 校验派生清单一致，输出 tag 与 Release URL；
   - `--dry-run`：只做本地静态校验并打印将执行的命令，不调用 `gh`、不联网；`--no-wait`：触发并定位到新 run 后立即返回（不同步，提示稍后 `git pull --ff-only`）。
4. **红线口径更新**（`AGENTS.md`，边界重述）：「**发布须用户点名**」——仅当用户在会话中明确点名某 skill 时，agent 才可执行 `scripts/release.sh <skill>`；agent 不得绕过脚本用裸 `gh workflow run` 或网页触发（二者仅作人工兜底）；不得自主决定发布；不在本地手打 tag；不 dispatch 除 `release-skill.yml` 外的 workflow；流水线收尾不自动发布。原红线「不 push」与发布捆绑在一起，本次起单列 **push 边界**：普通 `git push` 沿用既有约定（用户指示 / 个人仓精确推送预授权）；发布提交与 tag 由远端 workflow 推送。
5. **若手动触发**（GitHub 网页或裸 `gh workflow run`）仍需人工 `git pull --ff-only` 拉回 `<skill>/VERSION` 与 `skills.json`——脚本自动同步只覆盖经脚本触发的路径。

## 后果

- 发布前必须 `main`、工作区干净且本地与 `origin/main` 齐平（脚本强制，领先/落后均拒绝）；发版后本地自动快进到 bump commit，`gen_skills_json.py --check` 不再因发版漂移。
- 需要本机 `gh` 已登录且 token 有 `workflow` scope（现状满足；否则 `gh workflow run` 报权限错）。
- 本机以 `scripts/release.sh --dry-run <skill>` 可预览版本递增与命令，不产生副作用。
- 新增回归测试 `tests/test_release_script.py`（offline：临时 git 仓 + PATH 假 `gh`；覆盖 dry-run 不触网、`--no-wait`、run list 失败 fail-fast、落后 origin 拒绝、run 失败退出 1、成功拉回 bump commit 并校验）。
- 本次不改 workflow 的触发方式（仍保留 `workflow_dispatch` 供网页手动兜底）；不自动执行任何发布。
- 已知限制：workflow 在 checkout 的固定基线上 commit/push；若 run 期间 `main` 被前进，push 会失败导致 run 失败（脚本会报错并给 URL，重跑即可）。不自动 `pull --rebase` 以免 `skills.json` 冲突。

#!/usr/bin/env bash
# release.sh — 由 agent 在用户点名后触发 Release Skill workflow（gh workflow run）并同步版本文件。
#
# 用法：
#   scripts/release.sh <skill>            校验 → 触发远端 Action → 等待 → 拉回 bump commit → 校验
#   scripts/release.sh <skill> --dry-run  只做本地静态校验并打印将执行的 gh 命令（不调用 gh / 不联网）
#   scripts/release.sh <skill> --no-wait  触发并定位到新 run 后立即返回（不同步版本文件；稍后手动 `git pull --ff-only`）
#   scripts/release.sh --help
#
# 机制：release-skill.yml 在远端原子完成 VERSION bump（patch+1）→ 重生成 skills.json → commit
#       `chore(<skill>): release v<ver> [skip ci]` → tag `<skill>-v<ver>` → zip → Release。
#       本脚本等待 run 成功后 `git fetch --tags origin main && git merge --ff-only origin/main`
#       把 bump commit 拉回本地并校验 `<skill>/VERSION` 与 `skills.json`。
#
# 约束：真实触发要求 当前在 main、工作区干净、本地与 origin/main 齐平（领先或落后都拒绝）；
#       仅当用户明确点名 skill 时才可执行（见 AGENTS.md「VERSION 与发布」/「工作流水线」红线）。
#
# 退出码：0 成功；1 校验/运行失败；2 参数/用法/名称格式错误
set -uo pipefail

SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
REPO_ROOT="$(cd "$(dirname "$SELF")/.." && pwd)"
cd "$REPO_ROOT" || exit 1

WORKFLOW="release-skill.yml"
BRANCH="main"
WAIT_TIMEOUT="${RELEASE_WAIT_TIMEOUT:-1800}"   # 等待 run 完成上限（秒）
FIND_TIMEOUT="${RELEASE_FIND_TIMEOUT:-90}"    # 等待新 run 出现上限（秒）
SEMVER_RE='^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$'
NAME_RE='^[a-zA-Z0-9_-]+$'

ERR_FILE="$(mktemp 2>/dev/null || mktemp -t release-err)"
LOCK_DIR="$REPO_ROOT/.git/release.lock.d"
LOCK_HELD=0
cleanup() {
  rm -f "$ERR_FILE"
  if [ "$LOCK_HELD" = 1 ]; then rmdir "$LOCK_DIR" 2>/dev/null; fi
  return 0
}
trap cleanup EXIT

usage() {
  sed -n '2,18p' "$SELF" | sed 's/^# \{0,1\}//'
}

SKILL=""; DRY_RUN=0; NO_WAIT=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --no-wait) NO_WAIT=1 ;;
    --help|-h) usage; exit 0 ;;
    -*) printf '未知参数：%s\n' "$1" >&2; usage >&2; exit 2 ;;
    *)
      if [ -n "$SKILL" ]; then printf '只能指定一个 skill\n' >&2; exit 2; fi
      SKILL="$1" ;;
  esac
  shift
done
if [ -z "$SKILL" ]; then usage >&2; exit 2; fi

# ── 1) 静态校验 ──────────────────────────────────────────────────────────────
if ! [[ "$SKILL" =~ $NAME_RE ]]; then
  printf 'skill 名只能包含字母、数字、下划线、连字符：%s\n' "$SKILL" >&2; exit 2
fi
if [ ! -f "$SKILL.md" ] || [ ! -d "$SKILL" ] || [ ! -f "$SKILL/VERSION" ]; then
  printf 'skill 不存在或缺文件（需要 %s.md、%s/、%s/VERSION）\n' "$SKILL" "$SKILL" "$SKILL" >&2; exit 1
fi
CURRENT="$(tr -d '[:space:]' < "$SKILL/VERSION")"
if ! [[ "$CURRENT" =~ $SEMVER_RE ]]; then
  printf 'VERSION 非法（应为 X.Y.Z，无前导零）：%s\n' "$CURRENT" >&2; exit 1
fi
IFS=. read -r MAJOR MINOR PATCH <<< "$CURRENT"
NEW="${MAJOR}.${MINOR}.$((PATCH + 1))"
TAG="${SKILL}-v${NEW}"

if git rev-parse --verify --quiet "refs/tags/$TAG" >/dev/null; then
  printf 'tag %s 已存在（本地），拒绝发布\n' "$TAG" >&2; exit 1
fi

if [ "$DRY_RUN" = 1 ]; then
  if [ -n "$(git status --porcelain)" ]; then
    printf '[dry-run] 警告：工作区不干净——真实发布前需先提交/清理（否则无法 fast-forward 拉回）\n' >&2
  fi
  if [ "$(git branch --show-current)" != "$BRANCH" ]; then
    printf '[dry-run] 警告：当前不在 %s 分支——真实发布要求在 %s\n' "$BRANCH" "$BRANCH" >&2
  fi
  printf '[dry-run] skill=%s 版本 %s -> %s（tag %s）\n' "$SKILL" "$CURRENT" "$NEW" "$TAG"
  printf '[dry-run] 将执行：\n'
  printf '  gh workflow run %s --ref %s -f skill=%s\n' "$WORKFLOW" "$BRANCH" "$SKILL"
  printf '  # 轮询新 run → 等待成功 → git fetch --tags origin %s && git merge --ff-only origin/%s\n' "$BRANCH" "$BRANCH"
  printf '  # 校验 %s/VERSION == %s 且 skills.json 与真源一致，并输出 tag/Release URL\n' "$SKILL" "$NEW"
  exit 0
fi

# ── 2) 前置检查（真实触发才做）───────────────────────────────────────────────
BRANCH_NOW="$(git branch --show-current)"
if [ "$BRANCH_NOW" != "$BRANCH" ]; then
  printf '需在 %s 分支（当前：%s）\n' "$BRANCH" "$BRANCH_NOW" >&2; exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  printf '工作区不干净：请先提交或清理（发版后要 fast-forward 拉回 bump commit）\n' >&2; exit 1
fi
command -v gh >/dev/null 2>&1 || { printf '未找到 gh CLI\n' >&2; exit 1; }

# 发版前拉一下远端；本地领先/落后 origin 都无法安全 ff 拉回同版本 → 拒绝
if ! git fetch origin "$BRANCH" >/dev/null 2>&1; then
  printf '无法 fetch origin/%s（检查网络/凭据）\n' "$BRANCH" >&2; exit 1
fi
if git rev-parse --verify --quiet "refs/remotes/origin/$BRANCH" >/dev/null; then
  AHEAD="$(git rev-list --count "origin/$BRANCH..HEAD")"
  BEHIND="$(git rev-list --count "HEAD..origin/$BRANCH")"
  if [ "${AHEAD:-0}" -gt 0 ]; then
    printf '本地领先 origin/%s %s 个提交——请先 push 再发布（否则 bump 后无法 fast-forward 拉回）\n' "$BRANCH" "$AHEAD" >&2
    exit 1
  fi
  if [ "${BEHIND:-0}" -gt 0 ]; then
    printf '本地落后 origin/%s %s 个提交——请先 `git pull --ff-only` 再发布（版本推算会错位）\n' "$BRANCH" "$BEHIND" >&2
    exit 1
  fi
fi

# 防并发：同一仓同一时间只允许一个 release.sh
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  printf '已有另一个 release.sh 在执行（锁目录 %s）；请稍后或先确认 gh run list\n' "$LOCK_DIR" >&2
  exit 1
fi
LOCK_HELD=1

# ── 3) 触发并定位新 run ──────────────────────────────────────────────────────
run_ids() {
  gh run list --workflow="$WORKFLOW" --event workflow_dispatch --limit 10 \
     --json databaseId --jq '.[].databaseId'
}
if ! BEFORE_OUT="$(run_ids 2>"$ERR_FILE")"; then
  printf '无法查询现有 run（gh run list 失败）：%s\n' "$(cat "$ERR_FILE" 2>/dev/null)" >&2
  exit 1
fi
BEFORE="${BEFORE_OUT%%$'\n'*}"
BEFORE="${BEFORE:-0}"

printf '触发 %s（skill=%s，预计 %s -> %s，tag %s）...\n' "$WORKFLOW" "$SKILL" "$CURRENT" "$NEW" "$TAG"
if ! TRIGGER_OUT="$(gh workflow run "$WORKFLOW" --ref "$BRANCH" -f "skill=$SKILL" 2>"$ERR_FILE")"; then
  printf 'gh workflow run 失败：%s\n' "$(cat "$ERR_FILE" 2>/dev/null)" >&2; exit 1
fi
# 新版 gh 在 workflow run 成功后直接打印 run URL → 可直接取 run id（省去 run list 轮询，也避开 API 抖动）
RUN_ID="$(printf '%s\n' "$TRIGGER_OUT" | sed -n 's#.*/actions/runs/\([0-9][0-9]*\).*#\1#p' | head -1)"
if [ -z "$RUN_ID" ]; then
  DEADLINE=$(( $(date +%s) + FIND_TIMEOUT ))
  while [ "$(date +%s)" -lt "$DEADLINE" ]; do
    LATESTS_OUT="$(run_ids 2>"$ERR_FILE" || true)"
    for id in $LATESTS_OUT; do
      if [ "$id" -gt "$BEFORE" ] 2>/dev/null; then
        if [ -n "$RUN_ID" ] && [ "$RUN_ID" != "$id" ]; then
          printf '检测到多个新 run（#%s, #%s），可能并发触发；请手动 `gh run list --workflow=%s` 核对\n' "$RUN_ID" "$id" "$WORKFLOW" >&2
          exit 1
        fi
        RUN_ID="$id"
      fi
    done
    [ -n "$RUN_ID" ] && break
    sleep 2
  done
fi
if [ -z "$RUN_ID" ]; then
  printf '未能定位新触发的 run（%s 秒内未出现）；请用 `gh run list --workflow=%s` 手动查看' "$FIND_TIMEOUT" "$WORKFLOW" >&2
  if [ -s "$ERR_FILE" ]; then printf '（最后错误：%s）' "$(cat "$ERR_FILE" 2>/dev/null)" >&2; fi
  printf '\n' >&2
  exit 1
fi
RUN_URL="$(gh run view "$RUN_ID" --json url --jq '.url' 2>/dev/null || true)"
printf '已触发 run #%s %s\n' "$RUN_ID" "${RUN_URL:-}"

if [ "$NO_WAIT" = 1 ]; then
  printf '%s\n' "--no-wait：未等待/未拉回版本文件；run 完成后执行 \`git pull --ff-only\` 同步 ${SKILL}/VERSION 与 skills.json"
  exit 0
fi

# ── 4) 等待 run 完成 ─────────────────────────────────────────────────────────
STATUS=""; CONCLUSION=""; URL=""
DEADLINE=$(( $(date +%s) + WAIT_TIMEOUT ))
while :; do
  LINE="$(gh run view "$RUN_ID" --json status,conclusion,url \
           --jq '.status + "\t" + (.conclusion // "-") + "\t" + (.url // "")' 2>"$ERR_FILE" || true)"
  if [ -n "$LINE" ]; then
    IFS=$'\t' read -r STATUS CONCLUSION URL <<< "$LINE"
    [ "$STATUS" = "completed" ] && break
  fi
  if [ "$(date +%s)" -ge "$DEADLINE" ]; then
    printf '等待超时（run #%s，最后状态 %s）：%s' "$RUN_ID" "${STATUS:-unknown}" "${URL:-$RUN_URL}" >&2
    if [ -s "$ERR_FILE" ]; then printf '（最后错误：%s）' "$(cat "$ERR_FILE" 2>/dev/null)" >&2; fi
    printf '\n' >&2
    exit 1
  fi
  sleep 5
done
printf 'run #%s 完成：status=%s conclusion=%s %s\n' "$RUN_ID" "$STATUS" "$CONCLUSION" "${URL:-$RUN_URL}"
if [ "$CONCLUSION" != "success" ]; then
  printf '发布 run 失败（conclusion=%s）：%s\n' "$CONCLUSION" "${URL:-$RUN_URL}" >&2
  exit 1
fi

# ── 5) 拉回 bump commit 并校验 ───────────────────────────────────────────────
if [ -n "$(git status --porcelain)" ]; then
  printf '等待期间工作区变脏，拒绝 merge；请清理后手动 `git pull --ff-only` 并核对版本\n' >&2; exit 1
fi
printf '拉回 bump commit（git fetch + merge --ff-only）...\n'
if ! git fetch --tags origin "$BRANCH" 2>"$ERR_FILE"; then
  printf 'fetch 失败，请手动 `git pull --ff-only` 同步版本文件：%s\n' "$(cat "$ERR_FILE" 2>/dev/null)" >&2; exit 1
fi
if ! git merge --ff-only "origin/$BRANCH" >/dev/null 2>&1; then
  printf '无法 fast-forward 拉回（本地与远端分叉）：请手动处理后核对 %s/VERSION\n' "$SKILL" >&2
  exit 1
fi
LOCAL_VER="$(git show "HEAD:${SKILL}/VERSION" | tr -d '[:space:]')"
if [ "$LOCAL_VER" != "$NEW" ]; then
  printf '同步校验失败：HEAD:%s/VERSION=%s，预期 %s\n' "$SKILL" "${LOCAL_VER:-<空>}" "$NEW" >&2
  exit 1
fi
if ! python3 scripts/gen_skills_json.py --check >/dev/null 2>"$ERR_FILE"; then
  printf '同步校验失败：skills.json 与真源不一致（workflow 可能未包含 skills.json 同步修复）\n' >&2
  exit 1
fi
if [ -z "$(git tag -l "$TAG")" ]; then
  printf '警告：本地未找到 tag %s（远端 tag 可能已建；可 `git fetch --tags`）\n' "$TAG" >&2
fi
printf '✓ 发布完成：%s %s -> %s（tag %s）\n' "$SKILL" "$CURRENT" "$NEW" "$TAG"
printf '  本地已同步：%s/VERSION=%s，skills.json 与真源一致\n' "$SKILL" "$LOCAL_VER"
if RELEASE_URL="$(gh release view "$TAG" --json url --jq '.url' 2>/dev/null)" && [ -n "$RELEASE_URL" ]; then
  printf '  Release: %s\n' "$RELEASE_URL"
fi
exit 0

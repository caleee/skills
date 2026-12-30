#!/usr/bin/env python3
"""scripts/release.sh 的离线回归测试（不触网；用临时 git 仓 + 假 gh）。

- 语法（`bash -n`）、可执行位、用法面（`--help` / 无参 / 未知参数 / 未知 skill / 非法名）
- `--dry-run`：本地静态校验 + 计划命令，**绝不调用 gh**（PATH 假 gh 标记验证）
- 临时仓端到端（假 `gh` 驱动）：
  - `--no-wait` 成功路径（run 定位 + 提示，bash 3.2 下 `printf` 前导 `-` 不报错）
  - 初始 `gh run list` 失败 → fail-fast，不触发 workflow
  - 本地落后 `origin/main` → 拒绝触发
  - run `conclusion=failure` → 非零退出并给出 URL
  - 成功路径：远端模拟 bump commit（VERSION + skills.json）→ 脚本 ff 拉回并校验

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "release.sh"
GEN = ROOT / "scripts" / "gen_skills_json.py"
SKILL = "office-docs"

FAKE_GH = r'''#!/usr/bin/env bash
STATE="${FAKE_GH_STATE:?}"
echo "$*" >> "$STATE/calls.log"
case "$1 $2" in
  "run list")
    if [ -n "${FAKE_LIST_FAIL:-}" ]; then echo "api down" >&2; exit 1; fi
    if [ -f "$STATE/triggered" ] && [ -n "${FAKE_LIST_FAIL_AFTER:-}" ]; then echo "connection reset" >&2; exit 1; fi
    if [ -f "$STATE/triggered" ]; then printf '200\n100\n'; else printf '100\n'; fi
    exit 0 ;;
  "workflow run")
    touch "$STATE/triggered"
    if [ -n "${FAKE_PRINT_URL:-}" ]; then printf 'https://github.com/example/skills/actions/runs/200\n'; fi
    if [ -n "${FAKE_REMOTE_CLONE:-}" ]; then
      (
        cd "$FAKE_REMOTE_CLONE" || exit 1
        cur="$(tr -d '[:space:]' < demo/VERSION)"
        new="$(python3 -c 'import sys; a=sys.argv[1].split("."); a[-1]=str(int(a[-1])+1); print(".".join(a))' "$cur")"
        echo "$new" > demo/VERSION
        python3 scripts/gen_skills_json.py
        git add demo/VERSION skills.json
        git -c user.name=bot -c user.email=bot@example commit -q -m "chore(demo): release v$new [skip ci]"
        git tag "demo-v$new"
        git push -q origin main
        git push -q origin "demo-v$new"
      ) >> "$STATE/sim.log" 2>&1 || exit 1
    fi
    exit 0 ;;
  "run view")
    case "$*" in
      *--json\ url*) printf 'https://example.test/run/%s\n' "$3"; exit 0 ;;
      *status,conclusion,url*)
        printf 'completed\t%s\thttps://example.test/run/%s\n' "${FAKE_CONCLUSION:-success}" "$3"; exit 0 ;;
    esac
    exit 1 ;;
  "release view")
    printf 'https://example.test/release/demo\n'; exit 0 ;;
esac
exit 1
'''


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ,
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    r = subprocess.run(["git", "-C", str(cwd), *args],
                       capture_output=True, text=True, encoding="utf-8", env=env)
    if r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {r.stderr}")
    return r


def _make_repo(base: Path, with_remote: bool = True) -> tuple[Path, Path | None]:
    repo = base / "repo"
    (repo / "scripts").mkdir(parents=True)
    shutil.copy2(SCRIPT, repo / "scripts" / "release.sh")
    shutil.copy2(GEN, repo / "scripts" / "gen_skills_json.py")
    (repo / "demo.md").write_text("---\nname: demo\ndescription: demo skill\n---\n\n# demo\n", encoding="utf-8")
    d = repo / "demo"
    d.mkdir()
    (d / "SKILL.md").write_text("---\nname: demo\ndescription: demo skill\n---\n", encoding="utf-8")
    (d / "AGENT.md").write_text("# agent\n", encoding="utf-8")
    (d / "VERSION").write_text("1.2.3\n", encoding="utf-8")
    r = subprocess.run(["python3", "scripts/gen_skills_json.py"], cwd=repo, capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    origin = None
    if with_remote:
        origin = base / "origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
        _git(repo, "remote", "add", "origin", str(origin))
        _git(repo, "push", "-q", "-u", "origin", "main")
    return repo, origin


def _make_fake_gh(base: Path) -> tuple[Path, Path]:
    bindir = base / "bin"
    bindir.mkdir()
    state = base / "state"
    state.mkdir()
    gh = bindir / "gh"
    gh.write_text(FAKE_GH, encoding="utf-8")
    gh.chmod(0o755)
    return bindir, state


def _env(bindir: Path, state: Path, **extra: str) -> dict[str, str]:
    env = dict(os.environ)
    env["PATH"] = f"{bindir}:{env.get('PATH', '')}"
    env["FAKE_GH_STATE"] = str(state)
    for k, v in extra.items():
        env[k] = str(v)
    return env


class TestReleaseScriptBasics(unittest.TestCase):
    def _run(self, *args: str, env: dict | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(SCRIPT), *args],
                              capture_output=True, text=True, encoding="utf-8", env=env, cwd=cwd)

    def test_syntax(self):
        r = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_executable(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK), "scripts/release.sh 应可执行（chmod +x）")

    def test_help(self):
        r = self._run("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("用法", r.stdout)

    def test_no_args_is_usage_error(self):
        self.assertEqual(self._run().returncode, 2)

    def test_unknown_flag_is_usage_error(self):
        self.assertEqual(self._run("--no-such-flag").returncode, 2)

    def test_unknown_skill_rejected(self):
        r = self._run("no-such-skill-xyz", "--dry-run")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("不存在", r.stderr)

    def test_invalid_skill_name_rejected(self):
        r = self._run("../etc", "--dry-run")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_dry_run_prints_next_version_and_never_calls_gh(self):
        cur = (ROOT / SKILL / "VERSION").read_text(encoding="utf-8").strip()
        major, minor, patch = (int(x) for x in cur.split("."))
        expected_new = f"{major}.{minor}.{patch + 1}"

        with tempfile.TemporaryDirectory() as t:
            bindir, state = _make_fake_gh(Path(t))
            r = self._run(SKILL, "--dry-run", env=_env(bindir, state))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(f"{cur} -> {expected_new}", r.stdout)
            self.assertRegex(r.stdout, rf"gh workflow run release-skill\.yml --ref main -f skill={SKILL}")
            self.assertFalse((state / "calls.log").exists(), "dry-run 不应调用 gh")


class TestReleaseScriptRepo(unittest.TestCase):
    """临时 git 仓 + 假 gh 的端到端分支测试。"""

    def _run(self, repo: Path, *args: str, env: dict) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(repo / "scripts" / "release.sh"), *args],
                              capture_output=True, text=True, encoding="utf-8", env=env)

    def test_no_wait_path(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, _ = _make_repo(base)
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", "--no-wait", env=_env(bindir, state))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("已触发 run #200", r.stdout)
            self.assertIn("--no-wait", r.stdout)
            self.assertNotIn("invalid option", r.stderr)
            self.assertEqual((repo / "demo" / "VERSION").read_text(encoding="utf-8").strip(), "1.2.3")

    def test_trigger_url_avoids_run_list_polling(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, _ = _make_repo(base)
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", "--no-wait",
                          env=_env(bindir, state, FAKE_PRINT_URL="1", FAKE_LIST_FAIL_AFTER="1"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("已触发 run #200", r.stdout)

    def test_run_list_failure_fails_fast(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, _ = _make_repo(base)
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", "--no-wait", env=_env(bindir, state, FAKE_LIST_FAIL="1"))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("无法查询", r.stderr)
            calls = (state / "calls.log").read_text(encoding="utf-8")
            self.assertNotIn("workflow run", calls, "run list 失败后不应触发 workflow")

    def test_behind_origin_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, origin = _make_repo(base)
            clone = base / "clone"
            subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(clone)], check=True)
            (clone / "demo" / "VERSION").write_text("1.2.4\n", encoding="utf-8")
            _git(clone, "commit", "-q", "-am", "bump")
            _git(clone, "push", "-q", "origin", "main")
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", "--no-wait", env=_env(bindir, state))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("落后", r.stderr)
            calls = (state / "calls.log").read_text(encoding="utf-8") if (state / "calls.log").exists() else ""
            self.assertNotIn("workflow run", calls, "落后 origin 时不应触发 workflow")

    def test_failed_run_exits_nonzero(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, _ = _make_repo(base)
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", env=_env(bindir, state, FAKE_CONCLUSION="failure"))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("failure", r.stdout + r.stderr)
            self.assertIn("https://example.test/run/200", r.stdout + r.stderr)
            self.assertEqual((repo / "demo" / "VERSION").read_text(encoding="utf-8").strip(), "1.2.3")

    def test_success_pulls_bump_commit(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, origin = _make_repo(base)
            clone = base / "clone"
            subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(clone)], check=True)
            bindir, state = _make_fake_gh(base)
            r = self._run(repo, "demo", env=_env(bindir, state, FAKE_REMOTE_CLONE=str(clone)))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("发布完成", r.stdout)
            self.assertEqual((repo / "demo" / "VERSION").read_text(encoding="utf-8").strip(), "1.2.4")
            self.assertIn("1.2.4", (repo / "skills.json").read_text(encoding="utf-8"))
            self.assertIn("Release:", r.stdout)

    def test_help_from_subdir_relative_path(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            repo, _ = _make_repo(base, with_remote=False)
            r = subprocess.run(["bash", "../scripts/release.sh", "--help"],
                               cwd=repo / "demo", capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("用法", r.stdout)


if __name__ == "__main__":
    unittest.main()

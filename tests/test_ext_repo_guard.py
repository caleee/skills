#!/usr/bin/env python3
"""ext-repo-guard CLI 单测 —— stdlib `unittest`，零第三方依赖。

CLI 本体是没有 `.py` 后缀的单文件（`ext-repo-guard/cli/ext-repo-guard`），用 `SourceFileLoader` 载入。
覆盖：配置发现与分支映射、仓发现、按名选仓、锁/解锁可逆性与例外清单、剪枝预检、大小写守护、
`--dry-run`/缺省不落地、`--help` 不触发真操作、未知选项拒绝、`--root` 整链路。

只碰临时目录，不读真实外部仓。运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

CLI = Path(__file__).resolve().parents[1] / "ext-repo-guard" / "cli" / "ext-repo-guard"


def _load_cli():
    loader = importlib.machinery.SourceFileLoader("ext_repo_guard_mod", str(CLI))
    spec = importlib.util.spec_from_loader("ext_repo_guard_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ext = _load_cli()


def _mode(path) -> int:
    return stat.S_IMODE(os.stat(path).st_mode)


def _git(*args, cwd):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True,
                          text=True, check=True)


def _refs(repo, ref):
    return subprocess.run(["git", "-C", str(repo), "for-each-ref",
                           "--format=%(refname:short)", ref],
                          capture_output=True, text=True, check=True).stdout.split()


class _Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)

    def tearDown(self):
        # 锁过的目录先解锁再清理
        for p in self.tmp.rglob("*"):
            try:
                if not p.is_symlink():
                    os.chmod(p, _mode(p) | 0o700)
            except OSError:
                pass
        self._td.cleanup()


class TestConfig(_Tmp):
    def test_load_config_defaults_and_overrides(self):
        root = self.tmp / "ext"
        for name in ("a", "b", "c"):
            (root / name / ".git").mkdir(parents=True)
        cfg_file = self.tmp / ".ext-repo-guard.toml"
        cfg_file.write_text(
            '[root]\ndir = "ext"\n\n'
            '[defaults]\nbranch = "prd"\n\n'
            '[repo."ext/b"]\nbranch = "tb_prd"\n',
            encoding="utf-8")

        cfg = ext.load_config(cfg_file, base=self.tmp)

        branches = {r["rel"]: r["branch"] for r in cfg["repos"]}
        self.assertEqual(branches, {"ext/a": "prd", "ext/b": "tb_prd", "ext/c": "prd"})
        self.assertEqual(cfg["root_rel"], "ext")
        self.assertEqual(cfg["default_branch"], "prd")
        self.assertEqual(cfg["manifest"], self.tmp / ".ext-repo-guard" / "modes.json")

    def test_discover_skips_inside_dot_git(self):
        root = self.tmp / "ext"
        (root / "r1" / ".git").mkdir(parents=True)
        (root / "r1" / ".git" / "objects").mkdir()
        self.assertEqual(ext._discover(root), [root / "r1"])

    def test_select_by_relative_name_and_basename(self):
        root = self.tmp / "ext"
        repos = [{"path": root / "pm-x", "rel": "ext/pm-x", "branch": "prd"},
                 {"path": root / "tb-y", "rel": "ext/tb-y", "branch": "uat"}]
        self.assertEqual([r["rel"] for r in ext._select(repos, ["pm-x"])], ["ext/pm-x"])
        self.assertEqual([r["rel"] for r in ext._select(repos, ["ext/tb-y"])], ["ext/tb-y"])
        self.assertEqual(ext._select(repos, []), repos)
        with self.assertRaises(RuntimeError):
            ext._select(repos, ["nope"])


class TestLock(_Tmp):
    def test_lock_unlock_restores_exact_modes(self):
        root = self.tmp / "ext"
        (root / "d").mkdir(parents=True)
        files = {
            "normal.txt": 0o644,
            "ro.txt": 0o444,
            "group.txt": 0o664,
            "d/inner.txt": 0o640,
        }
        for rel, mode in files.items():
            p = root / rel
            p.write_text("x", encoding="utf-8")
            os.chmod(p, mode)
        os.chmod(root / "d", 0o750)
        os.chmod(root, 0o755)
        manifest = self.tmp / "modes.json"

        changed, exceptions = ext.lock_tree(root, manifest)
        self.assertGreater(changed, 0)
        self.assertGreaterEqual(exceptions, 2)
        for path in [root, root / "d", *[root / rel for rel in files]]:
            self.assertEqual(_mode(path) & 0o222, 0, f"{path} 仍可写")

        self.assertEqual(ext.lock_tree(root, manifest)[0], 0)

        ext.unlock_tree(root, manifest)
        for rel, mode in files.items():
            self.assertEqual(_mode(root / rel), mode, rel)
        self.assertEqual(_mode(root / "d"), 0o750)
        self.assertEqual(_mode(root), 0o755)
        self.assertFalse(manifest.exists())

    def test_unlock_subset_keeps_others_locked(self):
        root = self.tmp / "ext"
        for name in ("a", "b"):
            (root / name).mkdir(parents=True)
            (root / name / "f.txt").write_text("x", encoding="utf-8")
        manifest = self.tmp / "modes.json"
        ext.lock_tree(root, manifest)

        ext.unlock_tree(root, manifest, targets=[root / "a"])

        self.assertTrue(_mode(root / "a" / "f.txt") & 0o200)
        self.assertFalse(_mode(root / "b" / "f.txt") & 0o200)
        self.assertTrue(manifest.exists())

        ext.lock_tree(root, manifest)
        self.assertFalse(_mode(root / "a" / "f.txt") & 0o200)
        self.assertFalse(_mode(root / "b" / "f.txt") & 0o200)

        ext.unlock_tree(root, manifest)
        self.assertTrue(_mode(root / "b" / "f.txt") & 0o200)
        self.assertFalse(manifest.exists())

    def test_unlock_without_manifest_falls_back_to_user_write(self):
        root = self.tmp / "ext"
        root.mkdir()
        (root / "f.txt").write_text("x", encoding="utf-8")
        os.chmod(root / "f.txt", 0o644)
        os.chmod(root, 0o755)
        ext.lock_tree(root, self.tmp / "missing.json")
        (self.tmp / "missing.json").unlink()

        ext.unlock_tree(root, self.tmp / "missing.json")
        self.assertTrue(_mode(root / "f.txt") & 0o200)
        self.assertTrue(_mode(root) & 0o200)

    def test_copy_makes_tree_writable(self):
        root = self.tmp / "ext"
        (root / "r").mkdir(parents=True)
        (root / "r" / ".git").mkdir()
        (root / "r" / "f.txt").write_text("x", encoding="utf-8")
        ext.lock_tree(root, self.tmp / "modes.json")

        cfg = {"repos": [{"path": root / "r", "rel": "ext/r", "branch": "prd"}],
               "root": root}
        dest = self.tmp / "copy"
        ctx = SimpleNamespace(json=False, dry_run=False)
        self.assertEqual(ext._copy(cfg, ["ext/r", str(dest)], ctx, {}), 0)
        self.assertTrue(_mode(dest / "f.txt") & 0o200)
        self.assertTrue((dest / ".git").is_dir())


class TestGitOps(_Tmp):
    def test_prune_keeps_only_expected_branch(self):
        repo = self.tmp / "r"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        _git("config", "user.email", "t@t", cwd=repo)
        _git("config", "user.name", "t", cwd=repo)
        (repo / "a.txt").write_text("x", encoding="utf-8")
        _git("add", ".", cwd=repo)
        _git("commit", "-qm", "init", cwd=repo)
        _git("branch", "uat", cwd=repo)
        head = _git("rev-parse", "HEAD", cwd=repo).stdout.strip()
        for ref in ("refs/remotes/origin/prd", "refs/remotes/origin/uat",
                    "refs/remotes/origin/HEAD"):
            _git("update-ref", ref, head, cwd=repo)
        _git("branch", "-m", "prd", cwd=repo)

        local, remote, errors = ext._prune_one(repo, "prd")

        self.assertEqual(errors, [])
        self.assertIn("uat", local)
        self.assertIn("origin/uat", remote)
        self.assertEqual(_refs(repo, "refs/heads"), ["prd"])
        self.assertEqual(_refs(repo, "refs/remotes/origin"), ["origin/prd"])

    def test_prune_refuses_without_expected_branch(self):
        repo = self.tmp / "r"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        _git("config", "user.email", "t@t", cwd=repo)
        _git("config", "user.name", "t", cwd=repo)
        (repo / "a.txt").write_text("x", encoding="utf-8")
        _git("add", ".", cwd=repo)
        _git("commit", "-qm", "init", cwd=repo)
        _git("branch", "uat", cwd=repo)
        head = _git("rev-parse", "HEAD", cwd=repo).stdout.strip()
        _git("update-ref", "refs/remotes/origin/uat", head, cwd=repo)

        local, remote, errors = ext._prune_one(repo, "prd")

        self.assertTrue(errors and "不存在" in errors[0])
        self.assertEqual(local, [])
        self.assertEqual(remote, [])
        self.assertIn("uat", _refs(repo, "refs/heads"))
        self.assertIn("origin/uat", _refs(repo, "refs/remotes/origin"))

    def test_case_guard_only_marks_samefile_collision(self):
        repo = self.tmp / "r"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        _git("config", "user.email", "t@t", cwd=repo)
        _git("config", "user.name", "t", cwd=repo)
        (repo / "BaseInfo.vue").write_text("upper", encoding="utf-8")
        _git("add", ".", cwd=repo)
        _git("commit", "-qm", "init", cwd=repo)
        tmp = repo / "lower.tmp"
        tmp.write_text("lower", encoding="utf-8")
        sha = _git("hash-object", "-w", str(tmp), cwd=repo).stdout.strip()
        tmp.unlink()
        _git("update-index", "--add", "--cacheinfo", f"100644,{sha},baseInfo.vue",
             cwd=repo)

        marked = ext._apply_case_guard(repo)

        if os.path.exists(repo / "baseInfo.vue"):
            self.assertEqual(marked, ["baseInfo.vue"])
        else:
            self.assertEqual(marked, [])


class TestCli(_Tmp):
    def test_help_does_not_trigger_action(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(ext.main(["unlock", "--help"]), 0)
        self.assertIn("用法", buf.getvalue())

    def test_rejects_unknown_option(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(ext.main(["status", "--bogus"]), 2)
        self.assertIn("不认识选项", err.getvalue())

    def test_root_option_dispatch_lock_unlock(self):
        root = self.tmp / "proj"
        (root / "ext" / "r" / ".git").mkdir(parents=True)
        (root / ".ext-repo-guard.toml").write_text(
            '[root]\ndir = "ext"\nassets = ["nacos", "db"]\n\n'
            '[defaults]\nbranch = "prd"\n', encoding="utf-8")

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ext.main(["--root", str(root), "status"]), 0)
        self.assertIn("ext/r", out.getvalue())
        self.assertIn("nacos/db", out.getvalue())

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ext.main(["--root", str(root), "lock"]), 0)
        self.assertFalse((root / "ext" / "r").is_dir() and os.access(root / "ext" / "r", os.W_OK))

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ext.main(["--root", str(root), "unlock"]), 0)
        self.assertTrue(os.access(root / "ext" / "r", os.W_OK))

    def test_dry_run_option_blocks_sync(self):
        root = self.tmp / "ext"
        (root / "r").mkdir(parents=True)
        (root / "r" / "f.txt").write_text("x", encoding="utf-8")
        os.chmod(root / "r" / "f.txt", 0o644)
        cfg = {"repos": [{"path": root / "r", "rel": "ext/r", "branch": "prd"}],
               "root": root}
        ctx = SimpleNamespace(json=False, dry_run=False)

        self.assertEqual(ext._run_sync(cfg, [], ctx, {"apply": True, "dry-run": True}, "切换"), 0)
        self.assertEqual(_mode(root / "r" / "f.txt"), 0o644)
        self.assertFalse((self.tmp / "modes.json").exists())

    def test_sync_without_apply_changes_nothing(self):
        root = self.tmp / "ext"
        (root / "r" / ".git").mkdir(parents=True)
        (root / "r" / "f.txt").write_text("x", encoding="utf-8")
        os.chmod(root / "r" / "f.txt", 0o644)
        cfg = {"repos": [{"path": root / "r", "rel": "ext/r", "branch": "prd"}],
               "root": root}
        ctx = SimpleNamespace(json=False, dry_run=False)

        self.assertEqual(ext._run_sync(cfg, [], ctx, {}, "切换"), 0)
        self.assertEqual(_mode(root / "r" / "f.txt"), 0o644)


if __name__ == "__main__":
    unittest.main()

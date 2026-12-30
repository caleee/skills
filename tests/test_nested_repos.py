#!/usr/bin/env python3
"""nested-repos CLI（snapshot）单测 —— stdlib `unittest`，零第三方依赖。

CLI 本体是 `nested-repos/cli/nested-repos`，用 `SourceFileLoader` 载入。
覆盖：大仓/小仓快照检查与补提交、过程态跳过、`--apply` 须 `--msg`、`--check/--apply` 互斥、
`--json` 输出、`.nested-repos.toml` 配置定位。只碰临时目录。

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "nested-repos" / "cli" / "nested-repos"


def _load_cli():
    loader = importlib.machinery.SourceFileLoader("nested_repos_mod", str(CLI))
    spec = importlib.util.spec_from_loader("nested_repos_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


nr = _load_cli()

REL = "multi-tenant/mt-platform-service"


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def _init_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    _git(path, "config", "user.email", "t@example.com")
    _git(path, "config", "user.name", "t")


class _Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()


class TestSnapshot(_Tmp):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "big"
        _init_repo(self.root)
        nested = self.root / REL
        nested.mkdir(parents=True)
        (nested / "a.txt").write_text("v1\n", encoding="utf-8")
        _git(self.root, "add", f"{REL}/a.txt")
        _git(self.root, "commit", "-q", "-m", "baseline")

        _init_repo(nested)
        _git(nested, "add", "a.txt")
        _git(nested, "commit", "-q", "-m", "init")

        (self.root / ".nested-repos.toml").write_text(
            f'[snapshot]\nrepos = ["{REL}"]\n', encoding="utf-8")
        _git(self.root, "add", ".nested-repos.toml")
        _git(self.root, "commit", "-q", "-m", "config")
        self.nested = nested

    def _main(self, *args: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return nr.main(["--root", str(self.root), *args])

    def test_clean_both_sides(self):
        self.assertEqual(self._main("snapshot"), 0)
        self.assertEqual(_git(self.root, "status", "--porcelain"), "")

    def test_nested_committed_but_big_repo_not_synced(self):
        (self.nested / "a.txt").write_text("v2\n", encoding="utf-8")
        _git(self.nested, "commit", "-q", "-am", "change")

        rows, pending = nr.survey(self.root, [REL])
        self.assertEqual(pending, [REL])
        self.assertEqual(rows[0][1], "待同步")
        self.assertEqual(self._main("snapshot"), 1)
        self.assertTrue(_git(self.root, "status", "--porcelain"))

    def test_apply_syncs_snapshot(self):
        (self.nested / "a.txt").write_text("v2\n", encoding="utf-8")
        _git(self.nested, "commit", "-q", "-am", "change")

        self.assertEqual(self._main("snapshot", "--apply", "--msg", "sync 小仓"), 0)
        self.assertEqual(_git(self.root, "status", "--porcelain"), "")
        self.assertIn("sync 小仓", _git(self.root, "log", "-1", "--format=%s"))
        self.assertEqual(self._main("snapshot"), 0)

    def test_dirty_nested_repo_is_skipped(self):
        (self.nested / "a.txt").write_text("v2\n", encoding="utf-8")  # 未提交，过程态

        rows, pending = nr.survey(self.root, [REL])
        self.assertEqual(pending, [])
        self.assertEqual(rows[0][1], "小仓有未提交改动")
        self.assertEqual(self._main("snapshot"), 0)

    def test_apply_requires_message(self):
        (self.nested / "a.txt").write_text("v2\n", encoding="utf-8")
        _git(self.nested, "commit", "-q", "-am", "change")

        self.assertEqual(self._main("snapshot", "--apply"), 1)

    def test_check_and_apply_are_mutually_exclusive(self):
        self.assertEqual(self._main("snapshot", "--check", "--apply", "--msg", "x"), 1)

    def test_json_output(self):
        (self.nested / "a.txt").write_text("v2\n", encoding="utf-8")
        _git(self.nested, "commit", "-q", "-am", "change")

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = nr.main(["--json", "--root", str(self.root), "snapshot"])
        self.assertEqual(rc, 1)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["pending"], [REL])
        self.assertFalse(payload["ok"])

    def test_missing_config_is_error(self):
        (self.root / ".nested-repos.toml").unlink()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = nr.main(["--root", str(self.root), "snapshot"])
        self.assertEqual(rc, 1)
        self.assertIn("缺少配置", err.getvalue())

    def test_unknown_option_rejected(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = nr.main(["--root", str(self.root), "snapshot", "--bogus"])
        self.assertEqual(rc, 2)

    def test_help_does_not_trigger(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(nr.main(["snapshot", "--apply", "--help"]), 0)
        self.assertIn("用法", buf.getvalue())


if __name__ == "__main__":
    unittest.main()

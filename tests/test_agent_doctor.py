#!/usr/bin/env python3
"""agent-doctor 脚本（`scripts/doctor.sh`）的冒烟测试。

只是命令面/语法回归网（不跑全量自检：全量检查依赖本机环境与 `$HOME` 配置）。
- 语法可解析（`bash -n`）
- `--help` 返回 0 且打印用法
- 未知参数返回 2（用法错误约定的退出码）

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCTOR = ROOT / "agent-doctor" / "scripts" / "doctor.sh"


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", *args], capture_output=True, text=True, encoding="utf-8")


class TestAgentDoctor(unittest.TestCase):
    def test_syntax(self):
        r = _run("-n", str(DOCTOR))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_help(self):
        r = _run(str(DOCTOR), "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("用法", r.stdout)

    def test_unknown_arg_returns_2(self):
        r = _run(str(DOCTOR), "--no-such-flag")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""architecture-guide 可选检测器（scripts/arch_check.py）与声明 schema 的回归测试。"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "architecture-guide"
SCRIPT = PKG / "scripts" / "arch_check.py"
TEMPLATE = PKG / "TEMPLATE.md"
SCHEMA = PKG / "references" / "architecture-guide.schema.json"


def _load_mod():
    loader = importlib.machinery.SourceFileLoader("arch_check", str(SCRIPT))
    spec = importlib.util.spec_from_loader("arch_check", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


mod = _load_mod()


def _write(root: Path, rel: str, text: str = "") -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _base_config(extra: str = "") -> str:
    return (
        '[project]\nname = "demo"\nstyle = "layered"\n\n'
        '[layers]\ndomain = ["src/domain/**"]\napplication = ["src/application/**"]\n'
        'infra = ["src/infra/**"]\n\n'
        '[dependencies]\ndomain = []\napplication = ["domain"]\ninfra = ["application", "domain"]\n\n'
        '[forbidden]\ndomain = ["fastapi", "sqlalchemy"]\n\n'
        '[checks]\nlayer_violations = "error"\ncycles = "error"\nframework_leaks = "error"\n'
        + extra
    )


class TestConfigValidation(unittest.TestCase):
    def test_template_toml_block_is_valid(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        blocks = re.findall(r"```toml\n(.*?)```", text, re.S)
        self.assertTrue(blocks, "TEMPLATE.md 应有 toml 代码块")
        import tomllib
        for b in blocks:
            cfg = tomllib.loads(b)
            self.assertEqual(mod.validate_config(cfg), [], "TEMPLATE toml 块应通过 validate_config")

    def test_template_and_schema_are_valid(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(schema.get("type"), "object")
        self.assertIn("layers", schema.get("properties", {}))
        self.assertIn("project", schema.get("required", []), "schema 应要求 [project]")
        self.assertTrue(mod.validate_config({}), "缺 [project] 应被 validate_config 拒绝")

    def test_validate_catches_bad_config(self):
        import tomllib
        cfg = tomllib.loads('[project]\nname="x"\nstyle="nope"\n[layers]\na=["src/a/**"]\n[dependencies]\na=["missing"]\n[checks]\ncycles="fatal"\n')
        errs = "\n".join(mod.validate_config(cfg))
        self.assertIn("style", errs)
        self.assertIn("missing", errs)
        self.assertIn("cycles", errs)

    def test_validate_non_string_values_do_not_crash(self):
        cases = (
            {"project": {"name": "x", "style": ["a"]}},
            {"project": {"name": "x"}, "checks": {"cycles": ["error"]}},
            {"project": {"name": "x"}, "adr": {"dir": 123}},
        )
        for bad in cases:
            errs = mod.validate_config(bad)
            self.assertTrue(errs, f"应返回配置错误而非抛异常: {bad}")


class TestArchCheck(unittest.TestCase):
    def _run(self, cwd: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd,
                              capture_output=True, text=True, timeout=30)

    def test_clean_project_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, ".architecture-guide.toml", _base_config())
            _write(root, "src/domain/model.py", "X = 1\n")
            _write(root, "src/application/svc.py", "from domain import model\n\ndef run():\n    return model.X\n")
            _write(root, "src/infra/db.py", "from application import svc\n")
            r = self._run(root, "check", "--root", str(root))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_layer_violation_found(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, ".architecture-guide.toml", _base_config())
            _write(root, "src/domain/model.py", "X = 1\n")
            _write(root, "src/application/bad.py", "from infra import db\n")
            _write(root, "src/infra/db.py", "Y = 2\n")
            r = self._run(root, "check", "--root", str(root), "--json")
            self.assertEqual(r.returncode, 1)
            data = json.loads(r.stdout)
            rules = [f["rule"] for f in data["findings"]]
            self.assertIn("layer_violations", rules)
            lv = [f for f in data["findings"] if f["rule"] == "layer_violations"][0]
            self.assertEqual(lv["severity"], "error")
            self.assertEqual(lv["ag"], "AG-02-01")

    def test_framework_leak_found(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, ".architecture-guide.toml", _base_config())
            _write(root, "src/domain/bad.py", "import fastapi\n")
            r = self._run(root, "check", "--root", str(root))
            self.assertEqual(r.returncode, 1)
            self.assertIn("framework_leaks", r.stdout)

    def test_cycles_found(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = ('[project]\nname="m"\nstyle="modular-monolith"\n'
                   '[modules.a]\npaths=["src/a/**"]\n[modules.b]\npaths=["src/b/**"]\n'
                   '[checks]\ncycles="error"\nlayer_violations="off"\nframework_leaks="off"\n')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/a/__init__.py", "")
            _write(root, "src/b/__init__.py", "")
            _write(root, "src/a/x.py", "from b import y\n")
            _write(root, "src/b/y.py", "from a import x\n")
            r = self._run(root, "check", "--root", str(root))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("cycles", r.stdout)

    def test_file_level_cycle_without_modules(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = ('[project]\nname="x"\nstyle="layered"\n'
                   '[layers]\ncore=["src/core/**"]\ncommands=["src/commands/**"]\n'
                   '[dependencies]\ncore=[]\ncommands=["core"]\n'
                   '[checks]\ncycles="error"\nlayer_violations="off"\nframework_leaks="off"\n')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/commands/a.py", "from commands import b\n")
            _write(root, "src/commands/b.py", "from commands import a\n")
            r = self._run(root, "check", "--root", str(root))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("cycles", r.stdout)

    def test_relative_import_without_init(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = ('[project]\nname="x"\nstyle="layered"\n'
                   '[layers]\ndomain=["src/domain/**"]\napplication=["src/application/**"]\ninfra=["src/infra/**"]\n'
                   '[dependencies]\ndomain=[]\napplication=["domain"]\ninfra=["application"]\n'
                   '[checks]\nlayer_violations="error"\ncycles="off"\nframework_leaks="off"\n')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/application/a.py", "from ..infra import db\n")
            _write(root, "src/infra/db.py", "Y = 2\n")
            r = self._run(root, "check", "--root", str(root), "--json")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertTrue(any(f["rule"] == "layer_violations" for f in data["findings"]),
                            data["findings"])

    def test_duplicate_findings_deduped(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = _base_config().replace('[forbidden]\ndomain = ["fastapi", "sqlalchemy"]',
                                         '[forbidden]\ndomain = ["infra"]')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/domain/bad.py", "from infra import db\n")
            _write(root, "src/infra/__init__.py", "")
            _write(root, "src/infra/db.py", "Y = 2\n")
            r = self._run(root, "check", "--root", str(root), "--json")
            data = json.loads(r.stdout)
            lv = [f for f in data["findings"] if f["rule"] == "layer_violations"]
            fl = [f for f in data["findings"] if f["rule"] == "framework_leaks"]
            self.assertEqual(len(lv), 1, lv)
            self.assertEqual(len(fl), 1, fl)

    def test_modules_allowed_enforced(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = ('[project]\nname="m"\nstyle="modular-monolith"\n'
                   '[modules.a]\npaths=["src/a/**"]\nallowed=["common"]\n'
                   '[modules.b]\npaths=["src/b/**"]\n'
                   '[modules.common]\npaths=["src/common/**"]\nallowed=[]\n'
                   '[checks]\nlayer_violations="error"\ncycles="off"\nframework_leaks="off"\n')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/a/__init__.py", "")
            _write(root, "src/b/__init__.py", "")
            _write(root, "src/common/__init__.py", "")
            _write(root, "src/common/z.py", "Z = 1\n")
            _write(root, "src/b/y.py", "Y = 2\n")
            _write(root, "src/a/ok.py", "from common import z\n")
            _write(root, "src/a/bad.py", "from b import y\n")
            r = self._run(root, "check", "--root", str(root), "--json")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            lv = [f for f in data["findings"] if f["rule"] == "layer_violations"]
            self.assertEqual(len(lv), 1, lv)
            self.assertIn("模块 a → b", lv[0]["message"])

    def test_layers_without_dependencies_is_strict(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = ('[project]\nname="x"\nstyle="layered"\n'
                   '[layers]\ndomain=["src/domain/**"]\napplication=["src/application/**"]\n'
                   '[checks]\nlayer_violations="error"\ncycles="off"\nframework_leaks="off"\n')
            _write(root, ".architecture-guide.toml", cfg)
            _write(root, "src/application/bad.py", "from domain import model\n")
            _write(root, "src/domain/model.py", "X = 1\n")
            r = self._run(root, "check", "--root", str(root), "--json")
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            data = json.loads(r.stdout)
            self.assertTrue(any(f["rule"] == "layer_violations" for f in data["findings"]))

    def test_warn_and_off_exit_semantics(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = ('[project]\nname="x"\nstyle="layered"\n'
                    '[layers]\ndomain=["src/domain/**"]\napplication=["src/application/**"]\n'
                    '[dependencies]\ndomain=[]\napplication=[]\n'
                    '[checks]\nlayer_violations="{lv}"\ncycles="off"\nframework_leaks="off"\n')
            _write(root, "src/application/bad.py", "from domain import model\n")
            _write(root, "src/domain/model.py", "X = 1\n")
            _write(root, "warn.toml", base.format(lv="warn"))
            rw = self._run(root, "check", "--root", str(root), "--config", str(root / "warn.toml"), "--json")
            self.assertEqual(rw.returncode, 0, rw.stdout + rw.stderr)
            self.assertEqual(json.loads(rw.stdout)["findings"][0]["severity"], "warn")
            _write(root, "off.toml", base.format(lv="off"))
            ro = self._run(root, "check", "--root", str(root), "--config", str(root / "off.toml"), "--json")
            self.assertEqual(ro.returncode, 0, ro.stdout + ro.stderr)
            self.assertEqual(json.loads(ro.stdout)["findings"], [])

    def test_validate_config_cli(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write(root, "ok.toml", _base_config())
            _write(root, "bad.toml", "[project]\nstyle = \"nope\"\n")
            r1 = self._run(root, "validate-config", "--config", str(root / "ok.toml"))
            r2 = self._run(root, "validate-config", "--config", str(root / "bad.toml"))
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 2)
            r3 = self._run(root, "validate-config", "--config", str(root / "ok.toml"), "--json")
            self.assertEqual(r3.returncode, 0)
            self.assertTrue(json.loads(r3.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()

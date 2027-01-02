#!/usr/bin/env python3
"""llm-wiki CLI 冒烟测试 —— stdlib `unittest`，零第三方依赖。

CLI 本体是没有 `.py` 后缀的单文件（`llm-wiki/cli/llmwiki`），用 `SourceFileLoader` 载入。
仅覆盖知识治理命令（lint / drift / export / pdf / move / clean）；站点工具链
（build / serve / deploy / nav / check-deps）由 brain CLI 的站点测试单独覆盖。

运行：`python3 -m unittest discover -s tests -v`（需 Python 3.11+，`tomllib`）
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.machinery
import importlib.metadata
import importlib.util
import io
import os
import re
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

CLI = Path(__file__).resolve().parents[1] / "llm-wiki" / "cli" / "llmwiki"
SKILL_MD = CLI.parents[1] / "SKILL.md"
AGENT_MD = CLI.parents[1] / "AGENT.md"
TEMPLATE_MD = CLI.parents[1] / "TEMPLATE.md"
ROOT_MD = CLI.parents[2] / "llm-wiki.md"


def _load_cli():
    loader = importlib.machinery.SourceFileLoader("llmwiki_cli", str(CLI))
    spec = importlib.util.spec_from_loader("llmwiki_cli", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


wiki = _load_cli()

class Fixture(unittest.TestCase):
    """最小项目：`docs/` + 由 DEFAULTS 生成的配置。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        (self.root / "docs").mkdir()
        self.cfg = wiki.load_cfg(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def md(self, rel: str, text: str = "x\n") -> Path:
        p = self.root / "docs" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def run_cli(self, fn, ns) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = fn(self.cfg, ns) or 0
        return code, buf.getvalue()


# ─────────────────────── lint（知识侧：预算/断链/语义） ───────────────────────
class TestLint(Fixture):
    def test_clean_tree_passes(self):
        self.md("index.md", "# 首页\n")
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, max=None))
        self.assertEqual(code, 0, out)
        self.assertIn("问题 0", out)

    def test_budget_and_broken_link(self):
        self.md("index.md", "[broken](missing.md)\n")
        for i in range(25):
            self.md(f"children/c{i:02d}.md", "# c\n")
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, max=None))
        self.assertEqual(code, 1, out)
        self.assertIn("[P1]", out)
        self.assertIn("[断链]", out)

    def test_semantic_is_opt_in(self):
        self.md("index.md", "# x\n待确认 TODO FIXME\n")
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, max=None))
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=True, max=None))
        self.assertEqual(code, 1, out)
        self.assertIn("[过时]", out)

    def test_orphans_is_opt_in_and_link_graph_only(self):
        self.md("index.md", "# 首页\n")
        self.md("orphan.md", "# 孤立页\n")
        self.md("linked.md", "# 被链接\n")
        self.md("index.md", "# 首页\n见 [linked](linked.md)\n")
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, max=None))
        self.assertEqual(code, 0, out)
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, orphans=True, max=None))
        self.assertEqual(code, 1, out)
        self.assertIn("[孤儿] orphan.md", out)
        self.assertNotIn("[孤儿] linked.md", out)

    def test_vitepress_dir_is_auto_ignored(self):
        self.md("index.md", "# 首页\n")
        self.md(".vitepress/cache/sidebar.md", "# generated\n")
        self.assertTrue(wiki.skip(Path(".vitepress/cache/sidebar.md"), self.cfg))
        code, out = self.run_cli(wiki.cmd_lint, Namespace(semantic=False, max=None))
        self.assertEqual(code, 0, out)
        self.assertIn("扫描 1 个 md", out)

    def test_site_commands_are_removed(self):
        ap = wiki.build_parser()
        sub = next(a for a in ap._actions if isinstance(a, argparse._SubParsersAction))
        self.assertEqual(set(sub.choices),
                         {"lint", "drift", "export", "pdf", "clean", "move"})
        for cmd in ("build", "deploy", "serve", "nav", "check-deps"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                ap.parse_args([cmd])

    def test_defaults_drop_site_backend_and_nav_flags(self):
        self.assertNotIn("site.backend", wiki.DEFAULTS)
        self.assertNotIn("site.nav_mode", wiki.DEFAULTS)
        self.assertIs(wiki.DEFAULTS["lint.orphans"], False)
        self.assertNotIn("lint.nav_coverage", wiki.DEFAULTS)
        self.assertEqual(wiki.DEFAULTS["site.root"], "docs")


# ─────────────────────── lint.ignore 的两类语义 ───────────────────────
class TestSkip(Fixture):
    def test_segment_name_matches_any_depth(self):
        for rel in ("archive/b.md", "a/archive/b.md", "a/b/archive/c.md"):
            self.assertTrue(wiki.skip(Path(rel), self.cfg), rel)
        self.assertFalse(wiki.skip(Path("archived/b.md"), self.cfg))

    def test_subpath_prefix_matches_prefix_and_below(self):
        self.cfg["lint.ignore"] = [".tmp", "raw/asset"]
        for rel in ("raw/asset/x.md", "raw/asset/deep/x.md"):
            self.assertTrue(wiki.skip(Path(rel), self.cfg), rel)
        for rel in ("raw/assetx.md", "raw/other/x.md", "raw/x.md"):
            self.assertFalse(wiki.skip(Path(rel), self.cfg), rel)


# ─────────────── M9 · find_root 分轮定位 ───────────────
class TestFindRoot(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        (self.root / ".llm-wiki.toml").write_text("[site]\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_embedded_repo_with_git_does_not_win(self):
        embedded = self.root / "vendor" / "sub"
        (embedded / ".git").mkdir(parents=True)
        self.assertEqual(wiki.find_root(embedded), self.root,
                         "monorepo 内嵌小仓（有 .git 无配置）不得盖过外层知识库配置")

    def test_config_above_beats_nearer_git(self):
        near = self.root / "a" / "b"
        (near / ".git").mkdir(parents=True)
        self.assertEqual(wiki.find_root(near), self.root)

    def test_nearer_config_wins(self):
        near = self.root / "a"
        near.mkdir()
        (near / ".llm-wiki.toml").write_text("[site]\n", encoding="utf-8")
        self.assertEqual(wiki.find_root(near), near)

    def test_env_var(self):
        (self.root / "docs").mkdir()
        with mock.patch.dict(os.environ, {"LLMWIKI_ROOT": str(self.root / "docs")}):
            self.assertEqual(wiki._root_from_env(), (self.root / "docs").resolve())

    def test_env_var_missing_dir_dies(self):
        with mock.patch.dict(os.environ, {"LLMWIKI_ROOT": str(self.root / "nope")}):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                wiki._root_from_env()

    def test_env_var_makes_main_skip_search(self):
        (self.root / "docs").mkdir()
        (self.root / "docs" / "a.md").write_text("# A\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"LLMWIKI_ROOT": str(self.root)}), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(wiki.main(["lint"]), 0)


# ─────────────── M8 · 两个假配置接线 ───────────────
class TestConfigWiring(Fixture):
    def test_theme_map_defaults(self):
        self.assertEqual(wiki._pdf_theme_map({}),
                         {"monokai-warm": "dark", "dracula-soft": "dark"})

    def test_theme_map_override(self):
        merged = wiki._pdf_theme_map({"pdf.theme_map.monokai-warm": "light"})
        self.assertEqual(merged["monokai-warm"], "light")
        self.assertEqual(merged["dracula-soft"], "dark", "未覆盖的键保留内置默认")

    def test_theme_map_survives_flatten(self):
        (self.root / ".llm-wiki.toml").write_text(
            '[pdf.theme_map]\n"monokai-warm" = "light"\n', encoding="utf-8")
        cfg = wiki.load_cfg(self.root)
        self.assertIn("pdf.theme_map.monokai-warm", cfg, "flatten 会把 pdf.theme_map 摊成前缀键")
        self.assertEqual(wiki._pdf_theme_map(cfg)["monokai-warm"], "light")

    def test_export_default_from_config(self):
        self.md("a.md", "# A\n")
        self.cfg["export.llms_txt"] = True
        code, _ = self.run_cli(wiki.cmd_export, Namespace(llms_txt=False, summary=False, out=None))
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "docs" / "llms.txt").exists())

    def test_export_off_by_default_is_noop(self):
        self.md("a.md", "# A\n")
        code, _ = self.run_cli(wiki.cmd_export, Namespace(llms_txt=False, summary=False, out=None))
        self.assertEqual(code, 0)
        self.assertFalse((self.root / "docs" / "llms.txt").exists())

    def test_export_without_summary_is_unchanged(self):
        self.md("a.md", "# A\n\nfrontmatter 描述应该被忽略\n")
        self.cfg["export.llms_txt"] = True
        self.run_cli(wiki.cmd_export, Namespace(llms_txt=False, summary=False, out=None))
        self.assertEqual((self.root / "docs" / "llms.txt").read_text(encoding="utf-8"),
                         f"# {self.root.name}\n\n- [A](a.md)\n")

    def test_export_summary_prefers_frontmatter_then_first_paragraph(self):
        self.md("a.md", '---\ndescription: 来自 frontmatter\n---\n\n# A\n\n正文首段\n')
        self.md("b.md", "# B\n\n正文首段。\n\n其他\n")
        self.md("c.md", "# C\n")
        self.cfg["export.llms_txt"] = True
        self.run_cli(wiki.cmd_export, Namespace(llms_txt=False, summary=True, out=None))
        text = (self.root / "docs" / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("- [A](a.md) — 来自 frontmatter", text)
        self.assertIn("- [B](b.md) — 正文首段。", text)
        self.assertIn("- [C](c.md)\n", text)


# ─────────────── M5 / M7 · 文档 ↔ 实现契约 ───────────────
class TestDocContract(unittest.TestCase):
    FORBIDDEN = ("跨页矛盾", "过时断言", "CLI 读配置的顺序", "只认这些声明值", "(级别, 说明)")

    def _subparsers(self) -> dict:
        ap = wiki.build_parser()
        sub = next(a for a in ap._actions if isinstance(a, argparse._SubParsersAction))
        return sub.choices

    def test_command_table_matches_parser(self):
        table = re.findall(r"^\|\s*`llmwiki\s+([a-z][a-z-]*)",
                           SKILL_MD.read_text(encoding="utf-8"), re.M)
        self.assertTrue(table, "SKILL.md §6 命令表解析失败")
        self.assertEqual(set(self._subparsers()), set(table))

    def test_command_table_lists_no_flags(self):
        """P1-5：命令表不复述旗标——逐条罗列必与实现漂移。"""
        rows = [ln for ln in SKILL_MD.read_text(encoding="utf-8").splitlines()
                if re.match(r"^\|\s*`llmwiki ", ln)]
        self.assertTrue(rows)
        for ln in rows:
            self.assertNotIn("--", ln, f"命令表不应出现旗标：{ln}")

    def test_unsafe_semantics_flags_exist(self):
        """表里不复述旗标，但有写入/删除语义的命令必须真有预演或确认旗标。"""
        sub = self._subparsers()
        self.assertIn("--apply", {o for a in sub["clean"]._actions for o in a.option_strings})
        self.assertIn("--dry-run", {o for a in sub["move"]._actions for o in a.option_strings})

    def test_template_lint_keys_agree_with_defaults(self):
        block = TEMPLATE_MD.read_text(encoding="utf-8").split("[lint]", 1)[1].split("\n[", 1)[0]
        template = set(re.findall(r"(?m)^([a-z_]+)\s*=", block))
        defaults = {k.split(".", 1)[1] for k in wiki.DEFAULTS if k.startswith("lint.")}
        self.assertEqual(defaults, template,
                         "TEMPLATE.md 的 [lint] 段与 DEFAULTS 的 lint.* 键必须双向一致")

    def test_template_drops_site_nav_flags(self):
        text = TEMPLATE_MD.read_text(encoding="utf-8")
        for key in ("nav_mode", "nav_coverage"):
            self.assertNotIn(key, text, f"TEMPLATE.md 不应再声明站点/导航字段 {key}")

    def test_template_pdf_theme_keys_match_builtin_map(self):
        block = (TEMPLATE_MD.read_text(encoding="utf-8")
                 .split("[pdf.theme_map]", 1)[1].split("```", 1)[0])
        template = set(re.findall(r'(?m)^"([^"]+)"\s*=', block))
        self.assertEqual(template, set(wiki.PDF_THEME_MAP))

    def test_no_stale_promises(self):
        blob = "\n".join(p.read_text(encoding="utf-8")
                         for p in (SKILL_MD, AGENT_MD, TEMPLATE_MD, ROOT_MD))
        for phrase in self.FORBIDDEN:
            self.assertNotIn(phrase, blob, f"文档残留已失真的表述：{phrase}")

    def test_root_doc_description_matches_skill_frontmatter(self):
        def desc(path: Path) -> str:
            m = re.search(r"(?m)^description:\s*(.+)$", path.read_text(encoding="utf-8"))
            assert m is not None
            return m.group(1).strip()
        self.assertEqual(desc(ROOT_MD), desc(SKILL_MD))


# ─────────────── M13 · drift 限定上游子路径 ───────────────
class TestDrift(Fixture):
    GIT_ENV = {
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
    }

    def _commit(self, repo: Path, when: str, path: str):
        f = repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x\n", encoding="utf-8")
        env = dict(os.environ, **self.GIT_ENV,
                   GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True, env=env)
        subprocess.run(["git", "commit", "-qm", when], cwd=repo, check=True, env=env)

    def _repo(self, rel: str) -> Path:
        d = self.root / rel
        d.mkdir(parents=True)
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        return d

    def setUp(self):
        super().setUp()
        self.up, self.an = self._repo("up"), self._repo("an")
        self._commit(self.up, "2020-01-01T00:00:00", "src/a.md")
        self._commit(self.an, "2020-06-01T00:00:00", "index.md")
        self._commit(self.up, "2021-01-01T00:00:00", "noise/b.md")   # 与 src 无关的后续提交

    def test_subpath_scoping(self):
        src = wiki._git_last_commit(self.up, "src")
        whole = wiki._git_last_commit(self.up)
        analysis = wiki._git_last_commit(self.an)
        self.assertIsNotNone(src)
        self.assertIsNotNone(whole)
        self.assertIsNotNone(analysis)
        assert src and whole and analysis           # 仅用于类型收窄
        self.assertLess(src, whole, "限定子路径后不应看到 noise/ 的后续提交")
        self.assertLess(src, analysis, "src 在分析篇之前落笔")
        self.assertIsNone(wiki._git_last_commit(self.up, "nope"))

    def test_whole_repo_reports_drift_but_paths_does_not(self):
        (self.root / ".llm-wiki.toml").write_text(
            '[[drift.watch]]\nupstream = "up"\nanalysis = "an"\n', encoding="utf-8")
        self.cfg = wiki.load_cfg(self.root)
        code, out = self.run_cli(wiki.cmd_drift, Namespace())
        self.assertEqual(code, 1, out)
        self.assertIn("[漂移]", out)

        (self.root / ".llm-wiki.toml").write_text(
            '[[drift.watch]]\nupstream = "up"\nanalysis = "an"\npaths = ["src"]\n',
            encoding="utf-8")
        self.cfg = wiki.load_cfg(self.root)
        code, out = self.run_cli(wiki.cmd_drift, Namespace())
        self.assertEqual(code, 0, out)
        self.assertIn("与上游同步", out)

    def test_no_watch_configured(self):
        code, out = self.run_cli(wiki.cmd_drift, Namespace())
        self.assertEqual(code, 0)
        self.assertIn("未配置 drift.watch", out)

class MoveTests(unittest.TestCase):
    """`llmwiki move`：移动稿件并重算站内相对链接。

    关键判据：链接语义相对**移动前**位置书写；目录链接尾斜杠必须保留。
    """

    def setUp(self):
        self.wiki = _load_cli()

    def _write(self, root: Path, rel: str, text: str) -> Path:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def _cfg(self, root: Path) -> dict:
        return {"_root": root, "site.root": "docs", "site.backend": "vitepress",
                "lint.ignore": []}

    def test_move_rewrites_inbound_outbound_and_keeps_trailing_slash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._write(root, "docs/a.md", "# A\n\n[b](b.md)\n")
            self._write(root, "docs/b.md", "# B\n\n[a](a.md)\n")
            self._write(root, "docs/dir/index.md", "# D\n")
            self._write(root, "docs/sub/c.md", "# C\n\n[a](../a.md) · [d](../dir/)\n")

            args = Namespace(src="docs/a.md", dst="docs/sub/a.md",
                             dry_run=False, no_git=True)
            self.assertEqual(self.wiki.cmd_move(self._cfg(root), args), 0)

            # 被移动文件内部链接：基准变深一层
            self.assertIn("[b](../b.md)",
                          (root / "docs/sub/a.md").read_text(encoding="utf-8"))
            # 入站链接：指向新位置
            self.assertIn("[a](sub/a.md)",
                          (root / "docs/b.md").read_text(encoding="utf-8"))
            c = (root / "docs/sub/c.md").read_text(encoding="utf-8")
            self.assertIn("[a](a.md)", c)
            # 目录链接尾斜杠保留（vitepress 靠它解析 index.md）
            self.assertIn("[d](../dir/)", c)

    def test_move_dry_run_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            a = self._write(root, "docs/a.md", "# A\n")
            b = self._write(root, "docs/b.md", "# B\n\n[a](a.md)\n")
            args = Namespace(src="docs/a.md", dst="docs/sub/a.md",
                             dry_run=True, no_git=True)
            self.assertEqual(self.wiki.cmd_move(self._cfg(root), args), 0)
            self.assertTrue(a.exists())
            self.assertFalse((root / "docs/sub/a.md").exists())
            self.assertEqual(b.read_text(encoding="utf-8"), "# B\n\n[a](a.md)\n")

    def test_move_refuses_existing_dst(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._write(root, "docs/a.md", "# A\n")
            self._write(root, "docs/b.md", "# B\n")
            args = Namespace(src="docs/a.md", dst="docs/b.md",
                             dry_run=False, no_git=True)
            self.assertEqual(self.wiki.cmd_move(self._cfg(root), args), 1)


class CleanTests(unittest.TestCase):
    """`llmwiki clean`：出口层清洗（`MT-217`）。

    核心判据：**默认不落盘**；`replace` 只做「替换后句子仍通顺」的条目，
    `report` 永不自动改写；`--profile internal` 不跑 external 段（脱敏/范围）。
    """

    RULES = {
        "common": {
            "replace": [{"pattern": "(?<![A-Za-z])PM 系统(?![A-Za-z])",
                         "repl": "项目管理系统", "why": "沟通简称"}],
            "report": [{"pattern": "(?<![A-Za-z0-9])MT-[0-9]{3,}", "why": "内部编号"}],
        },
        "external": {"report": [{"pattern": "10\\.16\\.", "why": "内网地址"}]},
    }

    def setUp(self):
        self.wiki = _load_cli()

    def _fixture(self, root: Path, text: str) -> Path:
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "rules.json").write_text(__import__("json").dumps(self.RULES, ensure_ascii=False),
                                         encoding="utf-8")
        p = root / "docs/a.md"
        p.write_text(text, encoding="utf-8")
        return p

    def _args(self, root: Path, **kw) -> Namespace:
        base = dict(dir="docs", rules=str(root / "rules.json"),
                    profile="external", apply=False)
        base.update(kw)
        return Namespace(**base)

    def _cfg(self, root: Path) -> dict:
        return {"_root": root, "site.root": "docs", "lint.ignore": []}

    def test_dry_run_reports_but_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = self._fixture(root, "# 标题\n\n由 PM 系统推送\n见 MT-211\n")
            self.assertEqual(self.wiki.cmd_clean(self._cfg(root), self._args(root)), 1)
            self.assertIn("PM 系统", p.read_text(encoding="utf-8"))

    def test_apply_replaces_but_never_rewrites_ids(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = self._fixture(root, "# 标题\n\n由 PM 系统推送\n见 MT-211 的裁决\n")
            self.assertEqual(
                self.wiki.cmd_clean(self._cfg(root), self._args(root, apply=True)), 1)
            text = p.read_text(encoding="utf-8")
            self.assertIn("项目管理系统推送", text)        # replace 生效
            self.assertNotIn("PM", text)
            self.assertIn("MT-211", text)                  # report 不动（需人工重写）

    def test_profile_internal_skips_external_rules(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._fixture(root, "# 标题\n\n入口 http://10.16.0.13/x\n")
            # external 命中内网地址 → 1
            self.assertEqual(self.wiki.cmd_clean(self._cfg(root), self._args(root)), 1)
            # internal 不跑 external 段 → 0
            self.assertEqual(
                self.wiki.cmd_clean(self._cfg(root), self._args(root, profile="internal")), 0)

    def test_clean_tree_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._fixture(root, "# 标题\n\n正文不含任何禁用内容。\n")
            self.assertEqual(self.wiki.cmd_clean(self._cfg(root), self._args(root)), 0)

    def test_missing_rules_file_exits(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._fixture(root, "# 标题\n")
            with self.assertRaises(SystemExit):
                self.wiki.cmd_clean(self._cfg(root),
                                    self._args(root, rules=str(root / "nope.json")))

    def test_parser_exposes_clean(self):
        ap = self.wiki.build_parser()
        a = ap.parse_args(["clean", "docs"])
        self.assertEqual((a.profile, a.apply), ("external", False))


if __name__ == "__main__":
    unittest.main(verbosity=2)

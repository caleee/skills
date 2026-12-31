#!/usr/bin/env python3
"""office-docs `docx` 域单测 —— stdlib `unittest`，零第三方依赖。

CLI 本体是 `office-docs/cli/office-docs`（`docx` 第三域，自 tenant `tzkit.docxcmd` 外置），
用 `SourceFileLoader` 载入。覆盖：
- 纯函数：YAML 头／标题／静态目录／表格列宽／markdown 与图片校验；
- `check` 出口自检：内部编号、AI 字样、IP、外链（含 rels）、内部路径、XML 良构、重复 styleId、
  核心属性时间、白名单 IP；规则集缺失时 fail-closed；
- `render`/`build`/`verify`/`tree`（需 pandoc）：模板幂等、页眉转义、目录样式、图片、批量构建校验、
  目录树 build/check／附件子目录白名单；
- CLI 安全：`--help` 不触发真操作、缺值选项/空 `--only` 拒绝、JSON 输出。
配置取值走 `.office-docs.toml` 的 `[docx]` 段（本测试在临时项目根写配置）。

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import base64
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "office-docs" / "cli" / "office-docs"


def _load_cli():
    loader = importlib.machinery.SourceFileLoader("office_docs_cli", str(CLI))
    spec = importlib.util.spec_from_loader("office_docs_cli", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


od = _load_cli()
PANDOC = shutil.which("pandoc") is not None
needs_pandoc = unittest.skipUnless(PANDOC, "需要 pandoc")

_DELIVERY = "delivery"
_SOURCE = "delivery-md"

_DOC = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
        'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>{}</w:t></w:r></w:p>'
        '</w:body></w:document>')
_RELS = ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/'
         'package/2006/relationships">{}</Relationships>')

_RULES = {
    "common": {
        "report": [
            {"pattern": r"(?<![A-Za-z0-9])(?:MT|FP|D)-[0-9]{3,}", "why": "内部计划/决策编号"},
            {"pattern": r"(?<![A-Za-z0-9])OI-[0-9]+", "why": "内部开放项编号"},
            {"pattern": r"(?<![A-Za-z])(?:AI|LLM|Claude|GPT|agent|Agent|智能体|大模型)(?![A-Za-z])",
             "why": "AI 相关表述"},
            {"pattern": r"docs/raw|\.agents/|decisions\.md|agent-task-log\.md", "why": "仓内过程区路径"},
        ],
        "replace": [
            {"pattern": r"(?<!!)\[([^\]]+)\]\(\s*https?://[^)\s]*\s*\)", "why": "外链转纯文本"},
            {"pattern": r"MT-C", "why": "沟通简称"},
            {"pattern": r"(?<![A-Za-z])PM(?![A-Za-z])", "why": "沟通简称"},
        ],
    }
}

_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
)

_GOOD_MD = "---\ntitle: {title}\n---\n\n<!-- TOC -->\n\n# 1 概述\n\n正文内容。\n"

_TREE = {
    "00项目立项": {"01-立项材料": ("项目立项报告", "启动会纪要")},
    "01系统需求": {"01-产品需求文档（PRD）": ("产品需求文档",)},
}


def _write_cfg(root: Path, *, tree: dict | None = None, clean_rules: str | None = None,
               allowed_ips: list[str] | None = None, attach: list[list[str]] | None = None,
               template: str | None = None,
               internal_path_dirs: list[str] | None = None) -> None:
    """在临时项目根写 `.office-docs.toml` 的 `[docx]` 段并载入 CFG。"""
    lines = ["[docx]",
             f'delivery_root = "{_DELIVERY}"',
             f'source_root = "{_SOURCE}"']
    if template is not None:
        lines.append(f'template = "{template}"')
    if clean_rules is not None:
        lines.append(f'clean_rules = "{clean_rules}"')
    if allowed_ips:
        lines.append("allowed_ips = [" + ", ".join(f'"{x}"' for x in allowed_ips) + "]")
    if internal_path_dirs:
        lines.append("internal_path_dirs = [" + ", ".join(f'"{x}"' for x in internal_path_dirs) + "]")
    if attach:
        lines.append("attachment_dirs = [" + ", ".join(
            f'["{a}", "{b}"]' for a, b in attach) + "]")
    lines.append("")
    for l2, l3s in (tree or {}).items():
        lines.append(f'[docx.tree."{l2}"]')
        for l3, docs in l3s.items():
            lines.append(f'"{l3}" = [' + ", ".join(f'"{d}"' for d in docs) + "]")
        lines.append("")
    (root / ".office-docs.toml").write_text("\n".join(lines), encoding="utf-8")
    od.CFG["root"] = root
    od.CFG["docx"] = od._load_docx_config(root)


def _rules_file(root: Path) -> str:
    (root / "rules.json").write_text(json.dumps(_RULES, ensure_ascii=False), encoding="utf-8")
    return "rules.json"


def _mkdocx(path: Path, text: str, links: tuple[str, ...] = (), core_xml: str | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rels = "".join(f'<Relationship Id="rId{i}" Target="{u}" />' for i, u in enumerate(links))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml",
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types" />')
        z.writestr("word/document.xml", _DOC.format(text))
        z.writestr("word/_rels/document.xml.rels", _RELS.format(rels))
        if core_xml is not None:
            z.writestr("docProps/core.xml", core_xml)
    return path


def _run(fn, *args, **kwargs) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fn(*args, **kwargs)
    return rc, out.getvalue(), err.getvalue()


class _Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        _write_cfg(self.tmp)
        self._rules = _rules_file(self.tmp)

    def tearDown(self):
        self._td.cleanup()


class TestPureFunctions(_Tmp):
    def test_front_matter_parses_title_and_subtitle(self):
        meta = od._front_matter("---\ntitle: 接口文档\nsubtitle: 甲 → 乙\n---\n正文\n")
        self.assertEqual(meta, {"title": "接口文档", "subtitle": "甲 → 乙"})

    def test_front_matter_ignores_horizontal_rule(self):
        self.assertEqual(od._front_matter("----\ntitle: 假\n---\n正文\n"), {})

    def test_front_matter_requires_closing_rule(self):
        self.assertEqual(od._front_matter("---\ntitle: 未闭合\n正文\n"), {})

    def test_headings_skip_fences_and_strip_closing_hashes(self):
        md = "# 章\n```\n# 代码里的\n```\n~~~\n# 也是代码\n~~~\n## 节 ##\n"
        self.assertEqual(od._headings(md), [(1, "章"), (2, "节")])

    def test_static_toc_uses_toc_styles_by_level(self):
        body = "\n# 1 概述\n## 1.1 小节\n"
        self.assertEqual(od._static_toc(body), (
            '::: {custom-style="toc 1"}\n1 概述\n:::\n\n'
            '::: {custom-style="toc 2"}\n1\\.1 小节\n:::'))

    def test_static_toc_only_covers_text_after_marker(self):
        md = "# 1 概述\n\n<!-- TOC -->\n\n## 2 通用约定\n"
        _, _, after = md.partition(od.TOC_MARKER)
        toc = od._static_toc(after)
        self.assertIn('custom-style="toc 2"', toc)
        self.assertIn("2 通用约定", toc)
        self.assertNotIn("1 概述", toc)

    def test_static_toc_caps_at_depth_three(self):
        body = "\n# 1 章\n## 1.1 节\n### 1.1.1 小节\n#### 请求主表\n"
        toc = od._static_toc(body)
        self.assertIn('custom-style="toc 1"', toc)
        self.assertIn('custom-style="toc 2"', toc)
        self.assertIn('custom-style="toc 3"', toc)
        self.assertNotIn("请求主表", toc)

    def test_opt_treats_following_flag_as_missing_value(self):
        self.assertIsNone(od._opt_val(["--out", "--template", "x"], "--out"))
        self.assertEqual(od._opt_val(["--out=ok.docx"], "--out"), "ok.docx")
        self.assertEqual(od._opt_val(["--out", "ok.docx"], "--out"), "ok.docx")

    def test_positionals_skips_option_values(self):
        rest = ["a.md", "--out", "x.docx", "--title", "标题", "b.md"]
        self.assertEqual(od._positionals(rest, ("--out", "--template", "--title")),
                         ["a.md", "b.md"])

    def test_doc_title_ignores_numbered_heading(self):
        self.assertEqual(od._doc_title("# 1 概述\n# 接入说明\n", "fallback"), "接入说明")
        self.assertEqual(od._doc_title("# 1 概述\n", "fallback"), "fallback")

    def test_split_globals_only_steals_root_before_domain(self):
        root, base, js, dr, rest = od._split_globals(
            ["--root", "A", "--json", "docx", "build", "--root", "B", "--dry-run"])
        self.assertEqual(root, "A")
        self.assertIsNone(base)
        self.assertTrue(js)
        self.assertTrue(dr)
        self.assertEqual(rest, ["docx", "build", "--root", "B"])
        root2, _, _, _, rest2 = od._split_globals(
            ["--root", "/x", "pptx", "dump", "f", "--json"])
        self.assertEqual(root2, "/x")
        self.assertEqual(rest2, ["pptx", "dump", "f"])

    def test_validate_markdown_requires_blank_line_before_heading(self):
        with self.assertRaises(RuntimeError) as cm:
            od.validate_markdown("正文段落\n## 1 标题\n")
        self.assertIn("标题前缺少空行", str(cm.exception))
        od.validate_markdown("正文段落\n\n## 1 标题\n")

    def test_autofit_preserves_total_and_single_column(self):
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        xml = (f'<w:tbl {ns}><w:tblGrid><w:gridCol w:w="2640" /><w:gridCol w:w="2640" /></w:tblGrid>'
               '<w:tr><w:tc><w:tcPr /><w:p><w:r><w:t>甲</w:t></w:r></w:p></w:tc>'
               '<w:tc><w:tcPr /><w:p><w:r><w:t>很长很长的内容</w:t></w:r></w:p></w:tc></w:tr></w:tbl>')
        out = od._autofit_tables(xml)
        cols = [int(x) for x in re.findall(r'<w:gridCol w:w="(\d+)"', out)]
        self.assertEqual(sum(cols), 5280)
        self.assertGreater(cols[1], cols[0])
        one = f'<w:tbl {ns}><w:tblGrid><w:gridCol w:w="5000" /></w:tblGrid></w:tbl>'
        self.assertEqual(od._autofit_tables(one), one)

    def test_autofit_skips_merged_cells_and_keeps_nested_tables(self):
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
        merged = (f'<w:tbl {ns}><w:tblGrid><w:gridCol w:w="2000" /><w:gridCol w:w="2000" /></w:tblGrid>'
                  '<w:tr><w:tc><w:tcPr><w:gridSpan w:val="2" /></w:tcPr>'
                  '<w:p><w:r><w:t>合并单元格</w:t></w:r></w:p></w:tc></w:tr></w:tbl>')
        out = od._autofit_tables(merged)
        self.assertEqual(re.findall(r'<w:gridCol w:w="(\d+)"', out), ["2000", "2000"])
        self.assertNotIn("<w:tcW ", out)

        inner = ('<w:tbl><w:tblGrid><w:gridCol w:w="1000" /><w:gridCol w:w="1000" /></w:tblGrid>'
                 '<w:tr><w:tc><w:tcPr /><w:p><w:r><w:t>内表</w:t></w:r></w:p></w:tc>'
                 '<w:tc><w:tcPr /><w:p><w:r><w:t>很长很长的内表内容</w:t></w:r></w:p></w:tc></w:tr></w:tbl>')
        outer = (f'<w:tbl {ns}><w:tblGrid><w:gridCol w:w="3000" /><w:gridCol w:w="3000" /></w:tblGrid>'
                 f'<w:tr><w:tc><w:tcPr />{inner}</w:tc><w:tc><w:tcPr />'
                 '<w:p><w:r><w:t>外表</w:t></w:r></w:p></w:tc></w:tr></w:tbl>')
        out = od._autofit_tables(outer)
        self.assertEqual(len(re.findall(r"<w:gridCol ", out)), 4)

    def test_validate_images_accepts_relative_and_skips_code(self):
        (self.tmp / "images").mkdir()
        (self.tmp / "images" / "a.png").write_bytes(_PNG)
        (self.tmp / "images" / "foo(1).png").write_bytes(_PNG)
        (self.tmp / "images" / "my shot.png").write_bytes(_PNG)
        md = ("![图 1 示例](images/a.png){width=10cm}\n\n"
              "![图 2 括号](images/foo(1).png)\n\n"
              "![图 3 空格](images/my%20shot.png)\n\n"
              "```\n![代码里的](images/nope.png)\n```\n\n"
              "行内 `![也是代码](images/nope.png)`。\n\n"
              "双反引号 ``![还是代码](images/nope.png)``\n\n"
              "转义写法 \\![不是图片](images/nope.png)\n")
        od.validate_images(md, self.tmp)

    def test_validate_images_rejects_missing_external_absolute_and_outside(self):
        for target in ("images/missing.png", "https://example.com/a.png",
                       "/tmp/abs.png", "../outside.png"):
            with self.subTest(target=target), self.assertRaises(RuntimeError):
                od.validate_images(f"![图 1 示例]({target})\n", self.tmp)

    def test_validate_images_reference_style(self):
        (self.tmp / "images").mkdir()
        (self.tmp / "images" / "a.png").write_bytes(_PNG)
        od.validate_images("![图 1 示例][shot]\n\n[shot]: images/a.png\n", self.tmp)
        for md in ("![图 1 示例][shot]\n\n[shot]: https://example.com/a.png\n",
                   "![图 1 示例][shot]\n\n[shot]: images/nope.png\n",
                   "![图 1 示例][]\n\n[图 1 示例]: images/nope.png\n"):
            with self.subTest(md=md), self.assertRaises(RuntimeError):
                od.validate_images(md, self.tmp)


class TestCheck(_Tmp):
    def setUp(self):
        super().setUp()
        _write_cfg(self.tmp, clean_rules="rules.json",
                   allowed_ips=["10.16.72.111", "10.16.72.112", "10.16.72.113"],
                   internal_path_dirs=["docs", "tools", "multi-tenant", "function-platform",
                                       "ext-repos", ".agents", ".tmp"])

    def test_check_detects_internal_id_next_to_chinese(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx", "见D-325与MT-261起的口径"))
        self.assertGreaterEqual({f["check"] for f in findings}, {"内部计划/决策编号"})

    def test_check_detects_ai_word_next_to_chinese(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx", "无AI字样，AI生成内容"))
        self.assertTrue(any("AI" in str(f["why"]) for f in findings))

    def test_check_detects_ip_and_bare_domain(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx",
                                        "地址 192.168.100.10 与 www.example.org"))
        names = {f["check"] for f in findings}
        self.assertIn("IP 地址", names)
        self.assertIn("外链", names)

    def test_check_allows_whitelist_ips_only(self):
        allowed = od._dx_check(_mkdocx(
            self.tmp / "a.docx", "白名单：10.16.72.111、10.16.72.112、10.16.72.113"))
        self.assertTrue(all(f["check"] != "IP 地址" for f in allowed))
        other = od._dx_check(_mkdocx(self.tmp / "b.docx", "地址 10.16.72.114"))
        self.assertTrue(any(f["check"] == "IP 地址" for f in other))

    def test_check_detects_internal_repo_path(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx",
                                        "见 docs/reference/tz-cli.md 与 tools/tzkit/x.py"))
        self.assertTrue(any(f["check"] == "内部路径" for f in findings))

    def test_check_detects_hyperlink_url_hidden_in_rels(self):
        doc = _mkdocx(self.tmp / "x.docx", "在线说明", links=("https://example.com/spec",))
        hits = [h for f in od._dx_check(doc) if f["check"] == "外链" for h in f["hits"]]
        self.assertIn("https://example.com/spec", hits)

    def test_check_reports_malformed_xml(self):
        path = self.tmp / "bad.docx"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("word/document.xml", "<w:document><unclosed>")
        findings = od._dx_check(path)
        self.assertTrue(any(f["check"] == "文件结构" for f in findings))

    def test_check_passes_clean_document(self):
        self.assertEqual(od._dx_check(_mkdocx(self.tmp / "ok.docx", "用户与租户的全量快照")), [])

    def test_check_rejects_arbitrary_zip_without_required_parts(self):
        path = self.tmp / "fake.docx"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("foo.txt", "not a docx")
        findings = od._dx_check(path)
        self.assertTrue(any(f["check"] == "文件结构" and "必需部件" in str(f["why"])
                            for f in findings))

    def test_check_reports_malformed_any_xml_part(self):
        path = self.tmp / "x.docx"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("[Content_Types].xml",
                       '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types" />')
            z.writestr("word/document.xml", _DOC.format("正常"))
            z.writestr("word/theme/theme1.xml", "<broken>")
            z.writestr("docProps/core.xml", "<broken2>")
        hits = [h for f in od._dx_check(path) if f["check"] == "文件结构" for h in f["hits"]]
        self.assertIn("word/theme/theme1.xml", hits)
        self.assertIn("docProps/core.xml", hits)

    def test_check_reports_duplicate_style_ids(self):
        path = self.tmp / "dup.docx"
        styles = ('<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                  '<w:style w:styleId="TOC2" /><w:style w:styleId="TOC2" /></w:styles>')
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("[Content_Types].xml",
                       '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types" />')
            z.writestr("word/document.xml", _DOC.format("正常"))
            z.writestr("word/styles.xml", styles)
        findings = od._dx_check(path)
        dup = [f for f in findings if f["check"] == "文件结构" and "重复 styleId" in str(f["why"])]
        self.assertTrue(dup and dup[0]["hits"] == ["TOC2"])

    def test_check_flags_core_property_timestamps(self):
        core = ('<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                '<dcterms:created xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:created>'
                '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-01-01T00:00:00Z</dcterms:modified>'
                '</cp:coreProperties>')
        doc = _mkdocx(self.tmp / "dated.docx", "正文", core_xml=core)
        hits = [f for f in od._dx_check(doc) if f["check"] == "文档属性"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["count"], 2)

    def test_check_unescapes_xml_entities(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx", "见 D&#45;325 的约定"))
        self.assertTrue(any(f["check"] == "内部计划/决策编号" for f in findings))

    def test_check_reports_abbreviation(self):
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx", "由 PM 侧确认"))
        self.assertTrue(any("简称" in str(f["why"]) for f in findings))

    def test_check_fails_closed_when_rules_missing(self):
        _write_cfg(self.tmp, clean_rules="nope.json")
        findings = od._dx_check(_mkdocx(self.tmp / "x.docx", "见D-325与AI生成"))
        self.assertTrue(any(f["check"] == "规则集" for f in findings))

    def test_check_without_clean_rules_only_docx_checks(self):
        _write_cfg(self.tmp)  # 未配置 clean_rules
        self.assertEqual(od._dx_check(_mkdocx(self.tmp / "a.docx", "见 D-325")), [])
        findings = od._dx_check(_mkdocx(self.tmp / "b.docx", "地址 10.1.2.3"))
        self.assertTrue(any(f["check"] == "IP 地址" for f in findings))

    def test_check_cli_rejects_all_with_positionals(self):
        rc, _, _ = _run(od.docx_main, ["check", "--all", "a.docx"], None)
        self.assertEqual(rc, 2)

    def test_check_accepts_multiple_files_and_dirs(self):
        a = _mkdocx(self.tmp / "a.docx", "正常")
        b = _mkdocx(self.tmp / "dir" / "nested" / "b.docx", "正常")
        _mkdocx(self.tmp / "dir" / "c.docx", "见 D-325")
        rc, out, _ = _run(od.docx_main, ["check", str(a), str(b)], None)
        self.assertEqual(rc, 0)
        self.assertIn("通过", out)
        rc, out, _ = _run(od.docx_main, ["check", str(self.tmp / "dir")], None)
        self.assertEqual(rc, 1)
        self.assertIn("c.docx", out)

    def test_check_empty_dir_fails_closed(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        self.assertEqual(_run(od.docx_main, ["check", str(empty)], None)[0], 2)
        self.assertEqual(_run(od.docx_main, ["check", str(self.tmp / "nope.docx")], None)[0], 2)

    def test_check_non_zip_reports_finding_not_traceback(self):
        bad = self.tmp / "bad.docx"
        bad.write_text("not a docx", encoding="utf-8")
        self.assertEqual(_run(od.docx_main, ["check", str(bad)], None)[0], 1)

    def test_check_json_single_and_multi(self):
        a = _mkdocx(self.tmp / "a.docx", "正常")
        b = _mkdocx(self.tmp / "b.docx", "见 D-325")
        ctx = type("Ctx", (), {"json": True, "dry_run": False})()
        rc, out, _ = _run(od.docx_main, ["check", str(a)], ctx)
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out), [])
        rc, out, _ = _run(od.docx_main, ["check", str(a), str(b)], ctx)
        self.assertEqual(rc, 1)
        payload = json.loads(out)
        self.assertEqual([item["file"] for item in payload], [str(a), str(b)])
        self.assertEqual(payload[0]["findings"], [])
        self.assertTrue(payload[1]["findings"])


class TestTree(_Tmp):
    def setUp(self):
        super().setUp()
        _write_cfg(self.tmp, tree=_TREE,
                   attach=[("10系统验收", "10.源代码")])

    def test_build_creates_both_trees_and_check_passes(self):
        stats = od.build_tree(self.tmp)
        self.assertEqual(stats, {"dirs": 2 * 2, "gitkeep": 2, "md": 3})
        self.assertEqual(od.check_tree(self.tmp), [])
        for second, thirds in _TREE.items():
            for third, docs in thirds.items():
                self.assertTrue((self.tmp / _DELIVERY / second / third / ".gitkeep").is_file())
                for doc in docs:
                    md = self.tmp / _SOURCE / second / third / f"{doc}.md"
                    self.assertEqual(md.read_text(encoding="utf-8"), f"# {doc}\n")

    def test_build_is_idempotent_and_never_overwrites(self):
        od.build_tree(self.tmp)
        target = self.tmp / _SOURCE / "01系统需求" / "01-产品需求文档（PRD）" / "产品需求文档.md"
        target.write_text("# 产品需求文档\n\n已填内容\n", encoding="utf-8")
        self.assertEqual(od.build_tree(self.tmp), {"dirs": 0, "gitkeep": 0, "md": 0})
        self.assertIn("已填内容", target.read_text(encoding="utf-8"))

    def test_check_reports_missing_dir_keep_md_and_extra_dir(self):
        od.build_tree(self.tmp)
        shutil.rmtree(self.tmp / _DELIVERY / "00项目立项" / "01-立项材料")
        (self.tmp / _DELIVERY / "01系统需求" / "01-产品需求文档（PRD）" / ".gitkeep").unlink()
        (self.tmp / _SOURCE / "00项目立项" / "01-立项材料" / "项目立项报告.md").unlink()
        (self.tmp / _SOURCE / "99临时目录").mkdir()
        findings = {f["check"]: f for f in od.check_tree(self.tmp)}
        self.assertEqual(set(findings), {"目录缺失", "gitkeep 缺失", "空 md 缺失", "多余目录"})
        self.assertEqual(findings["多余目录"]["hits"], [f"{_SOURCE}/99临时目录"])

    def test_tree_cli_exit_codes_and_help(self):
        self.assertEqual(_run(od.docx_main, ["tree", "check", "--root", str(self.tmp)], None)[0], 1)
        self.assertEqual(_run(od.docx_main, ["tree", "build", "--root", str(self.tmp)], None)[0], 0)
        self.assertEqual(_run(od.docx_main, ["tree", "check", "--root", str(self.tmp)], None)[0], 0)
        self.assertEqual(_run(od.docx_main, ["tree"], None)[0], 2)
        self.assertEqual(_run(od.docx_main, ["tree", "nope"], None)[0], 2)
        root = self.tmp / "fresh"
        root.mkdir()
        _write_cfg(root, tree=_TREE)
        self.assertEqual(_run(od.docx_main, ["tree", "build", "--root", str(root), "--help"], None)[0], 0)
        self.assertFalse((root / _DELIVERY).exists())

    def test_attachment_dir_allowed_only_in_formal_tree(self):
        tree = {"10系统验收": {"01-验收方案与申请": ("验收方案与申请",)}}
        _write_cfg(self.tmp, tree=tree, attach=[("10系统验收", "10.源代码")])
        od.build_tree(self.tmp)
        attach = self.tmp / _DELIVERY / "10系统验收" / "10.源代码"
        attach.mkdir(parents=True)
        (attach / "README.md").write_text("results", encoding="utf-8")
        self.assertEqual(od.check_tree(self.tmp), [])
        (self.tmp / _SOURCE / "10系统验收" / "10.源代码").mkdir(parents=True)
        hits = [f for f in od.check_tree(self.tmp) if f["check"] == "多余目录"]
        self.assertTrue(hits)
        self.assertEqual(hits[0]["hits"], [f"{_SOURCE}/10系统验收/10.源代码"])

    def test_invalid_toml_fails_closed(self):
        root = self.tmp / "bad-cfg"
        root.mkdir()
        (root / ".office-docs.toml").write_text("[docx\nbroken", encoding="utf-8")
        rc, _, err = _run(od.main, ["--root", str(root), "docx", "tree", "check"])
        self.assertEqual(rc, 2)
        self.assertIn("配置不可读", err)

    def test_main_per_command_root_override_keeps_project_config(self):
        """`docx build --root <另一目录>`：树建到另一目录，配置仍取全局 `--root` 项目。"""
        od.build_tree(self.tmp)
        other = self.tmp / "other-root"
        other.mkdir()
        rc, _, err = _run(od.main, ["--root", str(self.tmp), "docx", "tree", "build",
                                    "--root", str(other)])
        self.assertEqual(rc, 0, err)
        self.assertTrue((other / _DELIVERY / "00项目立项" / "01-立项材料").is_dir())

    def test_tree_requires_config(self):
        root = self.tmp / "empty-proj"
        root.mkdir()
        (root / ".office-docs.toml").write_text("[docx]\n", encoding="utf-8")
        _write_cfg(root)
        with self.assertRaises(RuntimeError) as cm:
            od.build_tree(root)
        self.assertIn("docx.tree", str(cm.exception))


class TestRenderAndDelivery(_Tmp):
    def setUp(self):
        super().setUp()
        self.tpl = self.tmp / "tpl.docx"
        if PANDOC:
            od.build_template(self.tpl)
        _write_cfg(self.tmp, tree=_TREE, clean_rules="rules.json",
                   allowed_ips=["10.16.72.111", "10.16.72.112", "10.16.72.113"],
                   template="tpl.docx")

    def _tpl(self) -> Path:
        return self.tpl

    def _fill_all(self):
        for second, thirds in _TREE.items():
            for third, docs in thirds.items():
                for doc in docs:
                    p = self.tmp / _SOURCE / second / third / f"{doc}.md"
                    p.write_text(_GOOD_MD.format(title=doc), encoding="utf-8")

    def _src(self, rel: str) -> Path:
        return self.tmp / _SOURCE / rel

    def _out(self, rel: str) -> Path:
        return self.tmp / _DELIVERY / rel

    def test_help_does_not_trigger_init(self):
        rc, out, _ = _run(od.main, ["--root", str(self.tmp), "docx", "init", "--help"])
        self.assertEqual(rc, 0)
        self.assertIn("用法", out)
        self.assertFalse((self.tmp / ".office-docs" / "docx-template.docx").exists())

    def test_render_rejects_missing_out(self):
        src = self.tmp / "a.md"
        src.write_text("# 标题\n", encoding="utf-8")
        self.assertEqual(_run(od.docx_main, ["render", str(src)], None)[0], 2)

    def test_render_errors_reported_without_traceback(self):
        rc, _, err = _run(od.docx_main,
                          ["render", str(self.tmp / "nope.md"), "--out", str(self.tmp / "o.docx")], None)
        self.assertEqual(rc, 2)
        # 无 pandoc 时 setUp 不生成模板，render 先报「模板不存在」；两者都必须是友好报错而非 traceback
        if PANDOC:
            self.assertIn("渲染失败", err)
        else:
            self.assertIn("模板不存在", err)
        self.assertNotIn("Traceback", err)

    def test_figure_cli_argument_errors(self):
        rc, _, err = _run(od.docx_main, ["figure", "--out", str(self.tmp / "a.png")], None)
        self.assertEqual(rc, 2)
        self.assertIn("缺 mermaid 源", err)
        rc, _, err = _run(od.docx_main, ["figure", str(self.tmp / "a.mmd")], None)
        self.assertEqual(rc, 2)
        self.assertIn("缺 --out", err)
        with self.assertRaises(RuntimeError):
            od.render_figure(self.tmp / "nope.mmd", self.tmp / "a.png")

    def test_cli_missing_option_values_and_empty_only(self):
        self.assertEqual(_run(od.docx_main, ["init", "--out"], None)[0], 2)
        rc, _, err = _run(od.docx_main, ["build", "--only="], None)
        self.assertEqual(rc, 2)
        self.assertIn("--only 不能为空", err)
        self.assertEqual(_run(od.docx_main, ["build", "--root"], None)[0], 2)

    @needs_pandoc
    def test_build_template_is_idempotent(self):
        a, b = self.tmp / "a.docx", self.tmp / "b.docx"
        od.build_template(a)
        od.build_template(b)
        self.assertEqual(a.read_bytes(), b.read_bytes())

    @needs_pandoc
    def test_template_carries_styles_and_header_footer(self):
        tpl = od.build_template(self.tmp / "t.docx")
        with zipfile.ZipFile(tpl) as z:
            styles = z.read("word/styles.xml").decode()
            names = z.namelist()
        self.assertIn(od.BODY_FONT, styles)
        self.assertIn(od.HEAD_FONT, styles)
        self.assertIn("word/header1.xml", names)
        self.assertIn("word/footer1.xml", names)

    @needs_pandoc
    def test_render_is_bytewise_idempotent(self):
        src = self.tmp / "a.md"
        src.write_text(_GOOD_MD.format(title="接口文档"), encoding="utf-8")
        a, b = self.tmp / "a.docx", self.tmp / "b.docx"
        od._dx_render(src, a, self._tpl(), None)
        od._dx_render(src, b, self._tpl(), None)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        core = zipfile.ZipFile(a).read("docProps/core.xml").decode()
        self.assertNotIn("dcterms:created", core)
        self.assertNotIn("dcterms:modified", core)

    @needs_pandoc
    def test_render_escapes_header_title(self):
        src = self.tmp / "a.md"
        src.write_text("---\ntitle: A & B <X>\n---\n\n# 1 概述\n", encoding="utf-8")
        out = self.tmp / "a.docx"
        od._dx_render(src, out, self._tpl(), None)
        self.assertEqual(od._bad_parts(out), [])
        header = zipfile.ZipFile(out).read("word/header1.xml").decode()
        self.assertIn("A &amp; B", header)

    @needs_pandoc
    def test_render_expands_toc_and_pagebreak(self):
        src = self.tmp / "a.md"
        src.write_text("---\ntitle: T\n---\n\n<!-- TOC -->\n\n<!-- PAGEBREAK -->\n\n# 1 章\n",
                       encoding="utf-8")
        out = self.tmp / "a.docx"
        od._dx_render(src, out, self._tpl(), None)
        raw = zipfile.ZipFile(out).read("word/document.xml").decode()
        self.assertIn('w:type="page"', raw)
        self.assertIn("1 章", od._docx_text(out))

    @needs_pandoc
    def test_render_toc_uses_toc_styles_without_numbering(self):
        src = self.tmp / "a.md"
        src.write_text("## 目录\n\n<!-- TOC -->\n\n<!-- PAGEBREAK -->\n\n# 1 章\n\n## 1.1 节\n",
                       encoding="utf-8")
        out = self.tmp / "a.docx"
        od._dx_render(src, out, self._tpl(), None)
        with zipfile.ZipFile(out) as z:
            xml = z.read("word/document.xml").decode()
            sx = z.read("word/styles.xml").decode()
        self.assertIn('w:pStyle w:val="TOC1"', xml)
        self.assertIn('w:pStyle w:val="TOC2"', xml)
        for m in re.finditer(r'<w:p>(?:(?!</w:p>).)*w:pStyle w:val="TOC\d".*?</w:p>', xml, re.S):
            self.assertNotIn("<w:numPr", m.group(0))
        ids = re.findall(r'w:styleId="([^"]+)"', sx)
        self.assertEqual(len(ids), len(set(ids)))

    @needs_pandoc
    def test_render_toc_escapes_list_like_heading(self):
        src = self.tmp / "a.md"
        src.write_text("## 目录\n\n<!-- TOC -->\n\n<!-- PAGEBREAK -->\n\n## 1. 总则\n\n### 1.1 细则\n",
                       encoding="utf-8")
        out = self.tmp / "a.docx"
        od._dx_render(src, out, self._tpl(), None)
        xml = zipfile.ZipFile(out).read("word/document.xml").decode()
        toc2 = re.findall(r'<w:p>(?:(?!</w:p>).)*w:pStyle w:val="TOC2".*?</w:p>', xml, re.S)
        self.assertTrue(toc2 and all("<w:numPr" not in p for p in toc2))
        self.assertIn("1. 总则", od._docx_text(out))

    @needs_pandoc
    def test_render_autofits_table_column_widths(self):
        src = self.tmp / "t.md"
        src.write_text(
            "# 表\n\n"
            "| 序号 | 很长的需求描述内容列 | 状态 |\n"
            "|---|---|---|\n"
            "| 1 | 这是一个比较长的需求描述内容示例 | 已完成 |\n",
            encoding="utf-8")
        out = self.tmp / "t.docx"
        od._dx_render(src, out, self._tpl(), None)
        xml = zipfile.ZipFile(out).read("word/document.xml").decode()
        cols = [int(x) for x in re.findall(r'<w:gridCol w:w="(\d+)"', xml)]
        self.assertEqual(len(cols), 3)
        self.assertGreater(cols[1], cols[0])
        self.assertGreater(cols[1], cols[2])

    @needs_pandoc
    def test_render_embeds_image_with_caption_and_width(self):
        (self.tmp / "images").mkdir()
        (self.tmp / "images" / "shot.png").write_bytes(_PNG)
        src = self.tmp / "a.md"
        src.write_text("# 涂鸦\n\n## 1 节\n\n![图 1 示例截图](images/shot.png){width=10cm}\n",
                       encoding="utf-8")
        out = self.tmp / "a.docx"
        od._dx_render(src, out, self._tpl(), None)
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            xml = z.read("word/document.xml").decode()
        self.assertTrue(any(n.startswith("word/media/") for n in names))
        self.assertIn("<w:drawing>", xml)
        self.assertIn('w:pStyle w:val="CaptionedFigure"', xml)
        self.assertIn('w:pStyle w:val="ImageCaption"', xml)
        self.assertIn("图 1 示例截图", od._docx_text(out))

    @needs_pandoc
    def test_render_missing_image_fails_loudly(self):
        src = self.tmp / "a.md"
        src.write_text("# 涂鸦\n\n![图 1 缺失](images/nope.png)\n", encoding="utf-8")
        with self.assertRaises(RuntimeError) as cm:
            od._dx_render(src, self.tmp / "a.docx", self._tpl(), None)
        self.assertIn("图片不存在", str(cm.exception))

    @needs_pandoc
    def test_validate_template_rejects_missing_style_and_placeholder(self):
        base = od.build_template(self.tmp / "base.docx")

        def _rewrite(name_suffix: str, mutate) -> Path:
            dst = self.tmp / f"mut-{name_suffix}.docx"
            with zipfile.ZipFile(base) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename.endswith(name_suffix):
                        data = mutate(data)
                    zout.writestr(item.filename, data)
            return dst

        no_style = _rewrite("styles.xml", lambda d: d.replace(b'w:styleId="TOC2"', b'w:styleId="TOCX"'))
        with self.assertRaises(RuntimeError) as cm:
            od.validate_template(no_style)
        self.assertIn("缺少样式", str(cm.exception))
        no_ph = _rewrite("header1.xml", lambda d: d.replace(od.TITLE_PLACEHOLDER.encode(), b"X"))
        with self.assertRaises(RuntimeError) as cm:
            od.validate_template(no_ph)
        self.assertIn("占位符", str(cm.exception))

    @needs_pandoc
    def test_build_renders_all_delivery_docs(self):
        od.build_tree(self.tmp)
        self._fill_all()
        result = od.build_docs(self.tmp, self._tpl())
        self.assertEqual(result, {"total": 3, "built": 3, "failures": [], "findings": []})
        for second, thirds in _TREE.items():
            for third, docs in thirds.items():
                for doc in docs:
                    out = self._out(f"{second}/{third}/{doc}.docx")
                    self.assertTrue(out.is_file())
                    self.assertEqual(od._dx_check(out), [])

    @needs_pandoc
    def test_build_only_and_rejects_unknown(self):
        od.build_tree(self.tmp)
        self._fill_all()
        rc, _, _ = _run(od.docx_main, ["build", "--root", str(self.tmp),
                                       "--only", "00项目立项/01-立项材料/启动会纪要"], None)
        self.assertEqual(rc, 0)
        self.assertTrue(self._out("00项目立项/01-立项材料/启动会纪要.docx").is_file())
        self.assertFalse(self._out("00项目立项/01-立项材料/项目立项报告.docx").exists())
        rc, _, err = _run(od.docx_main, ["build", "--root", str(self.tmp), "--only", "99不存在"], None)
        self.assertEqual(rc, 2)
        self.assertIn("未匹配", err)

    @needs_pandoc
    def test_build_fails_when_export_check_hits(self):
        od.build_tree(self.tmp)
        self._fill_all()
        bad = self._src("00项目立项/01-立项材料/启动会纪要.md")
        bad.write_text(_GOOD_MD.format(title="启动会纪要") + "\n见 D-325 的约定。\n", encoding="utf-8")
        self.assertEqual(_run(od.docx_main, ["build", "--root", str(self.tmp)], None)[0], 1)
        self.assertTrue(self._out("00项目立项/01-立项材料/启动会纪要.docx").is_file())

    @needs_pandoc
    def test_check_all_scans_formal_dir(self):
        od.build_tree(self.tmp)
        self._fill_all()
        self.assertEqual(_run(od.docx_main, ["check", "--all", "--root", str(self.tmp)], None)[0], 2)
        self.assertEqual(_run(od.docx_main, ["build", "--root", str(self.tmp)], None)[0], 0)
        self.assertEqual(_run(od.docx_main, ["check", "--all", "--root", str(self.tmp)], None)[0], 0)

    @needs_pandoc
    def test_verify_detects_missing_then_passes_after_build(self):
        od.build_tree(self.tmp)
        self._fill_all()
        findings = od.verify_docs(self.tmp, self._tpl())
        self.assertEqual({f["check"] for f in findings}, {"产物缺失"})
        self.assertEqual(findings[0]["count"], 3)
        self.assertEqual(_run(od.docx_main, ["build", "--root", str(self.tmp)], None)[0], 0)
        self.assertEqual(od.verify_docs(self.tmp, self._tpl()), [])
        self.assertEqual(_run(od.docx_main, ["verify", "--root", str(self.tmp)], None)[0], 0)

    @needs_pandoc
    def test_verify_detects_stale_placeholder_toc_extra_and_export_hit(self):
        od.build_tree(self.tmp)
        self._fill_all()
        self.assertEqual(_run(od.docx_main, ["build", "--root", str(self.tmp)], None)[0], 0)
        stale = self._src("00项目立项/01-立项材料/项目立项报告.md")
        stale.write_text(_GOOD_MD.format(title="项目立项报告") + "\n补充一段。\n", encoding="utf-8")
        self._src("00项目立项/01-立项材料/启动会纪要.md").write_text("# 启动会纪要\n", encoding="utf-8")
        self._src("01系统需求/01-产品需求文档（PRD）/产品需求文档.md").write_text(
            "# 产品需求文档\n\n## 1 概述\n\n正文。\n", encoding="utf-8")
        _mkdocx(self._out("00项目立项/01-立项材料/临时.docx"), "正常")
        _mkdocx(self._out("00项目立项/01-立项材料/项目立项报告.docx"), "见 D-325")
        findings = {f["check"]: f for f in od.verify_docs(self.tmp, self._tpl())}
        self.assertTrue({"真源占位", "目录标记缺失", "产物过期", "多余产物", "出口自检"} <= set(findings))
        self.assertTrue(any("临时.docx" in h for h in findings["多余产物"]["hits"]))
        self.assertTrue(any("项目立项报告.docx" in h for h in findings["出口自检"]["hits"]))
        self.assertEqual(_run(od.docx_main, ["verify", "--root", str(self.tmp)], None)[0], 1)

    @needs_pandoc
    def test_build_and_verify_help_never_generate(self):
        od.build_tree(self.tmp)
        self.assertEqual(_run(od.docx_main, ["build", "--root", str(self.tmp), "--help"], None)[0], 0)
        self.assertEqual(_run(od.docx_main, ["verify", "--root", str(self.tmp), "--help"], None)[0], 0)
        self.assertFalse(list(self._out("").rglob("*.docx")))


if __name__ == "__main__":
    unittest.main()

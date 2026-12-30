#!/usr/bin/env python3
"""office-docs 逆推 md 单测 —— `to-md`／`diff`（docx/xlsx）／`backfill-md` 三域。

CLI 本体是 `office-docs/cli/office-docs`（`SourceFileLoader` 载入）；fixture 程序化构造最小
pptx／docx／xlsx（不依赖真实 Office；`docx to-md` 需本机 pandoc，用 `skipUnless` 跳过）。

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import shutil
import subprocess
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

_NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
       'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
       'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ─────────────────────── 程序化夹具：pptx ───────────────────────

def _sp(shape_id: int, paras: list, x_pt: int = 100, y_pt: int = 50,
        ph: str | None = None) -> str:
    """最小 `p:sp`；`paras` 每项是字符串或 run 列表（空串＝空段）。"""
    ps_xml = []
    for p in paras:
        runs_xml = "".join(f"<a:r><a:t>{t}</a:t></a:r>"
                           for t in (p if isinstance(p, list) else [p]))
        ps_xml.append(f"<a:p>{runs_xml}</a:p>")
    nvpr = f'<p:nvPr><p:ph type="{ph}"/></p:nvPr>' if ph else "<p:nvPr/>"
    return ('<p:sp><p:nvSpPr>'
            f'<p:cNvPr id="{shape_id}" name="Shape {shape_id}"/><p:cNvSpPr/>{nvpr}</p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x_pt * 12700}" y="{y_pt * 12700}"/>'
            '<a:ext cx="2540000" cy="1270000"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/>{"".join(ps_xml)}</p:txBody></p:sp>')


def _tbl(x_pt: int, y_pt: int, rows: list[list[str]], shape_id: int = 50) -> str:
    trs = []
    for row in rows:
        tcs = "".join(
            '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>'
            f'<a:p><a:r><a:t>{c}</a:t></a:r></a:p></a:txBody><a:tcPr/></a:tc>'
            for c in row)
        trs.append(f'<a:tr h="370840">{tcs}</a:tr>')
    return ('<p:graphicFrame><p:nvGraphicFramePr>'
            f'<p:cNvPr id="{shape_id}" name="Table {shape_id}"/><p:cNvGraphicFramePr/><p:nvPr/>'
            '</p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{x_pt * 12700}" y="{y_pt * 12700}"/>'
            '<a:ext cx="3000000" cy="1000000"/></p:xfrm>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblGrid/>{"".join(trs)}</a:tbl>'
            '</a:graphicData></a:graphic></p:graphicFrame>')


def _write_pptx(path: str, slides: list[dict]) -> None:
    """`slides`: `[{"shapes": [xml…], "notes": [段落…] | None, "notes_part": "notesSlide9"}]`"""
    n = len(slides)
    sld_ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 1}"/>' for i in range(n))
    pres = (_DECL + f'<p:presentation {_NS}><p:sldIdLst>{sld_ids}</p:sldIdLst>'
            '<p:sldSz cx="9144000" cy="5143500"/></p:presentation>')
    prels = [_DECL + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i in range(n):
        prels.append(f'<Relationship Id="rId{i + 1}" Type="{_REL}/slide" Target="slides/slide{i + 1}.xml"/>')
    prels.append("</Relationships>")
    root_rels = (_DECL + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 f'<Relationship Id="rId1" Type="{_REL}/officeDocument" Target="ppt/presentation.xml"/>'
                 '</Relationships>')
    ct_overrides = "".join(
        f'<Override PartName="/ppt/slides/slide{i + 1}.xml" ContentType="application/vnd.openxmlformats-'
        'officedocument.presentationml.slide+xml"/>' for i in range(n))
    ct = (_DECL + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-'
          'officedocument.presentationml.presentation.main+xml"/>'
          + ct_overrides + "</Types>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("ppt/presentation.xml", pres)
        z.writestr("ppt/_rels/presentation.xml.rels", "".join(prels))
        for i, spec in enumerate(slides, 1):
            inner = "".join(spec.get("shapes", []))
            slide = (_DECL + f'<p:sld {_NS}><p:cSld><p:spTree>'
                     '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                     '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
                     '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
                     + inner + "</p:spTree></p:cSld></p:sld>")
            z.writestr(f"ppt/slides/slide{i}.xml", slide)
            notes = spec.get("notes")
            if notes is not None:
                part = spec.get("notes_part", f"notesSlide{i}")
                nrels = (_DECL + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         f'<Relationship Id="rId1" Type="{_REL}/notesSlide" '
                         f'Target="../notesSlides/{part}.xml"/></Relationships>')
                z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", nrels)
                ps_xml = "".join(f"<a:p><a:r><a:t>{t}</a:t></a:r></a:p>" for t in notes)
                notes_xml = (_DECL + f'<p:notes {_NS}><p:cSld><p:spTree>'
                             '<p:sp><p:txBody><a:bodyPr/><a:lstStyle/>' + ps_xml + "</p:txBody></p:sp>"
                             "</p:spTree></p:cSld></p:notes>")
                z.writestr(f"ppt/notesSlides/{part}.xml", notes_xml)


def _two_slide_deck(path: str) -> None:
    _write_pptx(path, [
        {"shapes": [
            _sp(10, ["第一段", "第二段"], x_pt=100, y_pt=150),          # 视觉在后（XML 在前）
            _sp(11, ["总标题"], x_pt=100, y_pt=50, ph="title"),
            _tbl(100, 300, [["板块", "数量"], ["税务", "44"]]),
        ], "notes": ["备注一", "备注二"]},
        {"shapes": [
            _sp(21, ["第二页正文"], x_pt=100, y_pt=100),
            _sp(20, ["页眉标签"], x_pt=100, y_pt=10),
        ], "notes": ["第二页讲稿"], "notes_part": "notesSlide9"},   # 编号故意不等于页号
    ])


# ─────────────────────── 程序化夹具：docx ───────────────────────

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _wp(text: str) -> str:
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def _wtbl(rows: list[list[str]]) -> str:
    trs = "".join(
        "<w:tr>" + "".join(f"<w:tc>{_wp(c)}</w:tc>" for c in r) + "</w:tr>" for r in rows)
    return f"<w:tbl>{trs}</w:tbl>"


def _write_docx(path: str, body_xml: str) -> None:
    doc = (_DECL + f'<w:document xmlns:w="{_W}"><w:body>{body_xml}</w:body></w:document>')
    ct = (_DECL + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-'
          'officedocument.wordprocessingml.document.main+xml"/></Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("word/document.xml", doc)


# ─────────────────────── 夹具基类 ───────────────────────

class ReverseFixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name).resolve()
        od.CFG["baseline"] = None

    def tearDown(self):
        od.CFG["baseline"] = None
        self._tmp.cleanup()

    def run_cli(self, args: list[str], *, json_mode: bool = False,
                dry_run: bool = False) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = od.dispatch(list(args), od.Context(json_mode, dry_run)) or 0
        return code, out.getvalue(), err.getvalue()


# ─────────────────────── T1 · pptx to-md ───────────────────────

class TestPptxToMd(ReverseFixture):
    def setUp(self):
        super().setUp()
        self.deck = str(self.dir / "deck.pptx")
        _two_slide_deck(self.deck)

    def test_to_md_structure(self):
        md = od.pptx_to_md(self.deck)
        self.assertIn("## 第 1 页", md)
        self.assertIn("### 总标题", md)
        self.assertIn("- 第一段", md)
        self.assertIn("- 第二段", md)
        self.assertIn("| 板块 | 数量 |", md)
        self.assertIn("| --- | --- |", md)
        self.assertIn("| 税务 | 44 |", md)
        self.assertIn("> 备注：备注一", md)
        self.assertIn("> 备注二", md)
        # 阅读序：标题（y=50）在正文（y=150）之前，正文在表格（y=300）之前
        self.assertLess(md.index("### 总标题"), md.index("- 第一段"))
        self.assertLess(md.index("- 第二段"), md.index("| 板块 | 数量 |"))
        # 无 ph 时取阅读序首个非空形状（y=10 的页眉标签）
        self.assertIn("## 第 2 页", md)
        self.assertIn("### 页眉标签", md)
        self.assertIn("- 第二页正文", md)
        # 备注按 rels 的 Target 解析（notesSlide9 ≠ slide 2）
        self.assertIn("> 备注：第二页讲稿", md)

    def test_slides_filter_and_no_notes(self):
        code, out, err = self.run_cli(["pptx", "to-md", self.deck, "--slides", "2"])
        self.assertEqual(code, 0, err)
        self.assertIn("## 第 2 页", out)
        self.assertNotIn("## 第 1 页", out)
        code, out, _ = self.run_cli(["pptx", "to-md", self.deck, "--no-notes"])
        self.assertEqual(code, 0)
        self.assertNotIn("备注一", out)
        code, out, _ = self.run_cli(["pptx", "to-md", self.deck, "--slides", "1,2-2"])
        self.assertEqual(code, 0)
        self.assertIn("## 第 1 页", out)
        self.assertIn("## 第 2 页", out)

    def test_cli_out_and_json_ignored(self):
        out_md = self.dir / "out.md"
        code, out, _ = self.run_cli(["pptx", "to-md", self.deck, "--out", str(out_md)])
        self.assertEqual(code, 0)
        self.assertTrue(out_md.is_file())
        self.assertIn("### 总标题", out_md.read_text(encoding="utf-8"))
        # 全局 --json 时 to-md 仍输出 md 文本（不 JSON 化）
        code, out, _ = self.run_cli(["pptx", "to-md", self.deck], json_mode=True)
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("## 第 1 页"))
        # --dry-run 不写文件
        dry_out = self.dir / "dry.md"
        code, out, _ = self.run_cli(["pptx", "to-md", self.deck, "--out", str(dry_out)],
                                    dry_run=True)
        self.assertEqual(code, 0)
        self.assertIn("dry-run", out)
        self.assertFalse(dry_out.exists())

    def test_bad_args_and_out_of_range(self):
        code, _, _ = self.run_cli(["pptx", "to-md", self.deck, "--slides", "99"])
        self.assertEqual(code, 2)
        code, _, _ = self.run_cli(["pptx", "to-md", self.deck, "--slides", "x"])
        self.assertEqual(code, 2)
        code, out, _ = self.run_cli(["pptx", "to-md", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("to-md", out)

    def test_paragraph_items_and_text_diff(self):
        items = od.pptx_text_items(self.deck)
        refs = [x["ref"] for x in items]
        self.assertIn("slide1!sp[0].p0", refs)
        self.assertIn("slide1!sp[0].p1", refs)
        self.assertIn("slide1!sp[1].p0", refs)          # ph title 形状
        self.assertIn("slide1!tbl0.r0.c0", refs)
        edited = str(self.dir / "edited.pptx")
        _write_pptx(edited, [
            {"shapes": [_sp(10, ["第一段改", "第二段"], y_pt=150),
                        _sp(11, ["总标题"], y_pt=50, ph="title")]},
        ])
        ch = od.pptx_text_diff(self.deck, edited)
        self.assertIn({"ref": "slide1!sp[0].p0", "old": "第一段", "new": "第一段改"}, ch)


# ─────────────────────── T3/T4 · xlsx to-md / diff ───────────────────────

class TestXlsxToMd(ReverseFixture):
    def _make_xlsx(self, name: str = "t.xlsx") -> str:
        path = str(self.dir / name)
        od.write_table(path, ["名称", "值"], [["甲", "1"], ["", ""], ["乙", "2"]])
        return path

    def test_to_md_preserves_rows_and_blank_line(self):
        path = self._make_xlsx()
        md = od.xlsx_to_md(path)
        self.assertIn("## 工作表：Sheet1", md)
        self.assertIn("| 名称 | 值 |", md)
        self.assertIn("| 甲 | 1 |", md)
        self.assertIn("|  |  |", md)                    # 中间空行保留
        self.assertIn("| 乙 | 2 |", md)
        self.assertNotIn("|  |  |\n| ---", md)          # 首行仍是表头
        self.assertTrue(md.endswith("\n"))

    def test_multi_sheet_and_selection(self):
        path = self._make_xlsx()
        od.append_sheet(path, ["名称", "值"], [["丙", "3"]], sheet_name="Sheet2")
        md = od.xlsx_to_md(path)
        self.assertEqual(md.count("## 工作表："), 2)
        self.assertIn("## 工作表：Sheet2", md)
        code, out, _ = self.run_cli(["xlsx", "to-md", path, "--sheet", "Sheet2"])
        self.assertEqual(code, 0)
        self.assertNotIn("## 工作表：Sheet1", out)
        self.assertIn("| 丙 | 3 |", out)
        code, out, _ = self.run_cli(["xlsx", "to-md", path, "--index", "1"])
        self.assertEqual(code, 0)
        self.assertNotIn("Sheet2", out)
        code, _, _ = self.run_cli(["xlsx", "to-md", path, "--sheet", "Sheet2", "--index", "1"])
        self.assertEqual(code, 2)

    def test_range_defaults_to_first_sheet(self):
        path = self._make_xlsx()
        od.append_sheet(path, ["名称", "值"], [["丙", "3"]], sheet_name="Sheet2")
        code, out, _ = self.run_cli(["xlsx", "to-md", path, "--range", "A1:B2"])
        self.assertEqual(code, 0)
        self.assertIn("## 工作表：Sheet1", out)
        self.assertNotIn("Sheet2", out)
        self.assertIn("| 甲 | 1 |", out)
        self.assertNotIn("| 乙 | 2 |", out)

    def test_empty_sheet_and_non_xlsx(self):
        path = self._make_xlsx("empty.xlsx")
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        parts["xl/worksheets/sheet1.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData/></worksheet>').encode("utf-8")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for k, v in parts.items():
                z.writestr(k, v)
        md = od.xlsx_to_md(path)
        self.assertIn("## 工作表：Sheet1", md)
        self.assertIn("（空）", md)
        # 合法 zip 但不是工作簿 → 中文报错 rc2（不是 traceback）
        not_xlsx = self.dir / "not.xlsx"
        with zipfile.ZipFile(not_xlsx, "w") as z:
            z.writestr("a.txt", "x")
        code, _, err = self.run_cli(["xlsx", "to-md", str(not_xlsx)])
        self.assertEqual(code, 2)
        self.assertIn("xlsx", err)
        # 缺失文件 → 中文报错（既有 xlsx dump 不再回退成 FileNotFoundError）
        with self.assertRaises(od.XlsxError):
            od.xlsx_dump(str(self.dir / "missing.xlsx"))

    def test_merged_comment_and_no_meta(self):
        path = self._make_xlsx()
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        sheet = parts["xl/worksheets/sheet1.xml"].decode("utf-8")
        sheet = sheet.replace("</sheetData>",
                              '</sheetData><mergeCells count="1"><mergeCell ref="A1:B1"/></mergeCells>')
        parts["xl/worksheets/sheet1.xml"] = sheet.encode("utf-8")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for k, v in parts.items():
                z.writestr(k, v)
        md = od.xlsx_to_md(path)
        self.assertIn("<!-- merged: A1:B1 -->", md)
        code, out, _ = self.run_cli(["xlsx", "to-md", path, "--no-meta"])
        self.assertEqual(code, 0)
        self.assertNotIn("<!-- merged", out)

    def test_xlsx_diff_cell_and_sheets(self):
        base = str(self.dir / "base.xlsx")
        od.write_table(base, ["名称", "值"], [["甲", "1"], ["乙", "2"]])
        edited = str(self.dir / "edited.xlsx")
        od.write_table(edited, ["名称", "值"], [["甲", "1"], ["乙", "2改"]])
        ch = od.xlsx_diff(base, edited)
        self.assertEqual(ch, [{"ref": "Sheet1!B3", "old": "2", "new": "2改"}])

        more = str(self.dir / "more.xlsx")
        od.write_table(more, ["名称", "值"], [["甲", "1"], ["乙", "2"]])
        od.append_sheet(more, ["名称", "值"], [["丙", "3"]], sheet_name="Sheet2")
        ch = od.xlsx_diff(base, more)
        added = [c for c in ch if c["ref"] == "Sheet2"]
        self.assertEqual(added, [{"ref": "Sheet2", "old": None, "new": "[新增工作表]"}])
        # 新增 sheet 只出单条哨兵，不逐格展开
        self.assertFalse(any(c["ref"].startswith("Sheet2!") for c in ch))
        ch2 = od.xlsx_diff(more, base)
        self.assertIn({"ref": "Sheet2", "old": "[删除工作表]", "new": None}, ch2)

    def test_xlsx_diff_cli_json(self):
        base = self._make_xlsx("b.xlsx")
        edited = str(self.dir / "e.xlsx")
        od.write_table(edited, ["名称", "值"], [["甲", "9"], ["乙", "2"]])
        code, out, _ = self.run_cli(["xlsx", "diff", base, edited], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertIn({"ref": "Sheet1!B2", "old": "1", "new": "9"}, data)


# ─────────────────────── T4 · docx diff / text items ───────────────────────

class TestDocxDiff(ReverseFixture):
    def test_items_exclude_table_paragraphs_from_body_sequence(self):
        doc = str(self.dir / "d.docx")
        _write_docx(doc, _wp("第一段") + _wtbl([["甲", "乙"]]) + _wp("第三段"))
        items = od.docx_text_items(doc)
        refs = [x["ref"] for x in items]
        self.assertEqual(refs, ["docx!p[0]", "docx!tbl0.r0.c0", "docx!tbl0.r0.c1", "docx!p[1]"])
        self.assertEqual(items[0]["text"], "第一段")
        self.assertEqual(items[-1]["text"], "第三段")

    def test_diff_replace_insert_delete(self):
        base = str(self.dir / "base.docx")
        edited = str(self.dir / "edited.docx")
        _write_docx(base, _wp("第一段") + _wp("第二段") + _wtbl([["旧格"]]))
        _write_docx(edited, _wp("第一段改") + _wp("插入段") + _wp("第二段") + _wtbl([["新格"]]))
        ch = od.docx_diff(base, edited)
        self.assertIn({"ref": "docx!p[0]", "old": "第一段", "new": "第一段改"}, ch)
        self.assertIn({"ref": "docx!p[1]", "old": None, "new": "插入段"}, ch)
        self.assertIn({"ref": "docx!tbl0.r0.c0", "old": "旧格", "new": "新格"}, ch)
        # CLI --json
        code, out, _ = self.run_cli(["docx", "diff", base, edited], json_mode=True)
        self.assertEqual(code, 0)
        self.assertIsInstance(json.loads(out), list)

    def test_tab_and_break_text(self):
        doc = str(self.dir / "d.docx")
        body = ('<w:p><w:r><w:t>A</w:t><w:tab/><w:t>B</w:t><w:br/><w:t>C</w:t></w:r></w:p>')
        _write_docx(doc, body)
        self.assertEqual(od.docx_text_items(doc)[0]["text"], "A\tB\nC")


# ─────────────────────── T2 · docx to-md ───────────────────────

class TestDocxToMd(ReverseFixture):
    @needs_pandoc
    def test_to_md_from_rendered_docx(self):
        docx = str(self.dir / "t.docx")
        md_src = "# 标题\n\n正文段落\n\n- 列表一\n- 列表二\n\n| 列A | 列B |\n| --- | --- |\n| 1 | 2 |\n"
        subprocess.run([shutil.which("pandoc"), "-f", "markdown", "-t", "docx",
                        "-o", docx], input=md_src, text=True, check=True)
        md = od.docx_to_md(docx)
        self.assertIn("标题", md)
        self.assertIn("正文段落", md)
        self.assertIn("列表一", md)
        self.assertIn("列A", md)
        self.assertTrue(md.endswith("\n"))
        out = self.dir / "out.md"
        code, sout, _ = self.run_cli(["docx", "to-md", docx, "--out", str(out)])
        self.assertEqual(code, 0)
        self.assertTrue(out.is_file())
        self.assertIn("正文段落", out.read_text(encoding="utf-8"))

    def test_invalid_docx_rejected(self):
        bad = self.dir / "bad.docx"
        bad.write_text("not a zip", encoding="utf-8")
        code, _, err = self.run_cli(["docx", "to-md", str(bad)])
        self.assertEqual(code, 2)
        self.assertIn("docx", err)
        missing = str(self.dir / "nope.docx")
        code, _, _ = self.run_cli(["docx", "to-md", missing])
        self.assertEqual(code, 2)
        # zip 但缺 word/document.xml
        no_doc = self.dir / "nodoc.docx"
        with zipfile.ZipFile(no_doc, "w") as z:
            z.writestr("a.txt", "x")
        code, _, err = self.run_cli(["docx", "to-md", str(no_doc)])
        self.assertEqual(code, 2)
        self.assertIn("word/document.xml", err)


# ─────────────────────── T5 · backfill-md ───────────────────────

class TestBackfillMd(ReverseFixture):
    def _pptx_pair(self) -> tuple[str, str]:
        base = str(self.dir / "base.pptx")
        edited = str(self.dir / "edited.pptx")
        _write_pptx(base, [{"shapes": [_sp(10, ["旧文本"], y_pt=50)]}])
        _write_pptx(edited, [{"shapes": [_sp(10, ["新文本"], y_pt=50)]}])
        return base, edited

    def _md(self, body: str = "# 标题\n\n- 旧文本\n", name: str = "source.md") -> str:
        p = self.dir / name
        p.write_text(body, encoding="utf-8")
        return str(p)

    def test_report_only_by_default(self):
        base, edited = self._pptx_pair()
        src = self._md()
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base, "--edited", edited])
        self.assertEqual(code, 0)
        self.assertIn("已回填 1 项", out)
        self.assertEqual(Path(src).read_text(encoding="utf-8"), "# 标题\n\n- 旧文本\n")

    def test_json_and_out(self):
        base, edited = self._pptx_pair()
        src = self._md()
        out_md = self.dir / "new.md"
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                     "--edited", edited, "--out", str(out_md)], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["write_mode"], "out")
        self.assertTrue(data["written"])
        self.assertEqual(len(data["applied"]), 1)
        self.assertEqual(data["applied"][0]["ref"], "slide1!sp[0].p0")
        self.assertIn("新文本", out_md.read_text(encoding="utf-8"))
        self.assertIn("旧文本", Path(src).read_text(encoding="utf-8"))
        # 默认报告：不写
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                     "--edited", edited], json_mode=True)
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["written"])

    def test_apply_backs_up_and_dry_run(self):
        base, edited = self._pptx_pair()
        src = self._md()
        code, _, err = self.run_cli(["pptx", "backfill-md", src, "--base", base, "--edited", edited])
        self.assertEqual(code, 0, err)
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                     "--edited", edited, "--apply"], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertTrue(data["written"])
        self.assertEqual(data["write_mode"], "apply")
        self.assertEqual(Path(src).read_text(encoding="utf-8"), "# 标题\n\n- 新文本\n")
        bak = Path(str(Path(src).with_suffix("")) + ".bak.md")
        self.assertTrue(bak.is_file())
        self.assertEqual(data["backup"], str(bak))
        self.assertEqual(bak.read_text(encoding="utf-8"), "# 标题\n\n- 旧文本\n")
        # --dry-run 优先：即使带 --apply 也不写
        src2 = self._md(name="source2.md")
        code, out, _ = self.run_cli(["pptx", "backfill-md", src2, "--base", base,
                                     "--edited", edited, "--apply"], json_mode=True, dry_run=True)
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["written"])
        self.assertIn("旧文本", Path(src2).read_text(encoding="utf-8"))
        self.assertFalse(Path(str(Path(src2).with_suffix("")) + ".bak.md").exists())

    def test_unmatched_and_ambiguous(self):
        base, edited = self._pptx_pair()
        src = self._md("# 无关内容\n")
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                     "--edited", edited], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data["unmatched"]), 1)
        self.assertEqual(data["unmatched"][0]["old"], "旧文本")
        src2 = self._md("- 旧文本\n- 旧文本\n")
        code, out, _ = self.run_cli(["pptx", "backfill-md", src2, "--base", base,
                                     "--edited", edited], json_mode=True)
        data = json.loads(out)
        self.assertEqual(len(data["ambiguous"]), 1)
        self.assertEqual(data["ambiguous"][0]["count"], 2)
        self.assertEqual(data["applied"], [])

    def test_same_old_two_new_and_overlap_are_ambiguous(self):
        base = str(self.dir / "b2.pptx")
        edited = str(self.dir / "e2.pptx")
        _write_pptx(base, [{"shapes": [_sp(10, ["重复文本"], y_pt=10),
                                       _sp(11, ["重复文本"], y_pt=20)]}])
        _write_pptx(edited, [{"shapes": [_sp(10, ["甲"], y_pt=10),
                                         _sp(11, ["乙"], y_pt=20)]}])
        src = self._md("- 重复文本\n")
        code, out, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                     "--edited", edited], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data["ambiguous"]), 2)
        self.assertTrue(all("同一旧文本" in x["reason"] for x in data["ambiguous"]))

        base2 = str(self.dir / "b3.pptx")
        edited2 = str(self.dir / "e3.pptx")
        _write_pptx(base2, [{"shapes": [_sp(10, ["AB"], y_pt=10),
                                        _sp(11, ["BC"], y_pt=20)]}])
        _write_pptx(edited2, [{"shapes": [_sp(10, ["XX"], y_pt=10),
                                          _sp(11, ["YY"], y_pt=20)]}])
        src2 = self._md("ABC\n")
        code, out, _ = self.run_cli(["pptx", "backfill-md", src2, "--base", base2,
                                     "--edited", edited2], json_mode=True)
        data = json.loads(out)
        self.assertEqual(len(data["ambiguous"]), 2)
        self.assertTrue(all(x["reason"] == "替换位置重叠" for x in data["ambiguous"]))

    def test_xlsx_and_docx_backfill(self):
        base_x = str(self.dir / "bx.xlsx")
        ed_x = str(self.dir / "ex.xlsx")
        od.write_table(base_x, ["名称", "值"], [["甲", "旧值XYZ"]])
        od.write_table(ed_x, ["名称", "值"], [["甲", "新值XYZ"]])
        src = self._md("# 文档\n\n- 旧值XYZ\n")
        code, out, _ = self.run_cli(["xlsx", "backfill-md", src, "--base", base_x,
                                     "--edited", ed_x], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["applied"][0]["ref"], "Sheet1!B2")
        self.assertEqual(data["applied"][0]["new"], "新值XYZ")

        base_d = str(self.dir / "bd.docx")
        ed_d = str(self.dir / "ed.docx")
        _write_docx(base_d, _wp("旧句子"))
        _write_docx(ed_d, _wp("新句子"))
        src2 = self._md("- 旧句子\n")
        code, out, _ = self.run_cli(["docx", "backfill-md", src2, "--base", base_d,
                                     "--edited", ed_d], json_mode=True)
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["applied"][0]["ref"], "docx!p[0]")
        self.assertEqual(data["applied"][0]["old"], "旧句子")

    def test_arg_errors(self):
        base, edited = self._pptx_pair()
        src = self._md()
        code, _, err = self.run_cli(["pptx", "backfill-md", src, "--edited", edited])
        self.assertEqual(code, 2)
        self.assertIn("--base", err)
        code, _, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                   "--edited", edited, "--apply", "--out", str(self.dir / "o.md")])
        self.assertEqual(code, 2)
        code, _, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base,
                                   "--edited", edited, "--out", src])
        self.assertEqual(code, 2)
        code, _, _ = self.run_cli(["pptx", "backfill-md", src, "--base", base, "--edited"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()

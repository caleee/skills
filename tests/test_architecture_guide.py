#!/usr/bin/env python3
"""architecture-guide skill 的结构回归测试（stdlib unittest）。

锁住确定性约束，防止后续改判据/流程时悄悄破坏：
- 根 `<name>.md` 与 `SKILL.md` frontmatter（name + 单行 description）
- 目录必备文件（SKILL/AGENT/TEMPLATE/VERSION/flows/references）
- 16 个 blocks 编号连续、每块必备节（何时读 / 判据 / 来源）
- AG-ID（`AG-<块>-<条>`）块内连续、全局唯一、跨文件引用可解析
- SKILL 索引 ↔ blocks 文件一致、flows 引用的块文件存在

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "architecture-guide"
BLOCKS = PKG / "blocks"
FLOWS = PKG / "flows"
AG_ID = re.compile(r"\*\*AG-(\d\d)-(\d\d)\*\*")
AG_REF = re.compile(r"\bAG-(\d\d)-(\d\d)\b")


def _frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---"):
        return {}
    out = {}
    for ln in text.splitlines()[1:]:
        if ln.strip() == "---":
            break
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.+?)\s*$", ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


class TestArchitectureGuideStructure(unittest.TestCase):
    def test_root_index_frontmatter(self):
        root_md = ROOT / "architecture-guide.md"
        self.assertTrue(root_md.is_file())
        fm = _frontmatter(root_md.read_text(encoding="utf-8"))
        self.assertEqual(fm.get("name"), "architecture-guide")
        self.assertTrue(fm.get("description"), "description 不能为空")
        self.assertNotIn("\n", fm["description"])
        self.assertIn("architecture-guide/SKILL.md", root_md.read_text(encoding="utf-8"))

    def test_required_files(self):
        for f in ("SKILL.md", "AGENT.md", "TEMPLATE.md", "VERSION",
                  "references/sources.md", "references/glossary.md",
                  "flows/design.md", "flows/refactor.md", "flows/review.md"):
            self.assertTrue((PKG / f).is_file(), f"缺少 {f}")
        ver = (PKG / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
        fm = _frontmatter((PKG / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(fm.get("name"), "architecture-guide")
        self.assertTrue(fm.get("description"))

    def test_blocks_sequential_and_required_sections(self):
        files = sorted(BLOCKS.glob("*.md"))
        self.assertEqual(len(files), 16, "应正好 16 个功能域块")
        for idx, f in enumerate(files, 1):
            m = re.match(r"^(\d\d)-[a-z0-9-]+\.md$", f.name)
            self.assertIsNotNone(m, f"块文件名不合规: {f.name}")
            self.assertEqual(int(m.group(1)), idx, f"块编号不连续: {f.name}")
            t = f.read_text(encoding="utf-8")
            for need in ("> 何时读", "## 判据", "## 来源"):
                self.assertIn(need, t, f"{f.name} 缺少节: {need}")

    def test_ag_ids_unique_and_sequential(self):
        seen: set[str] = set()
        total = 0
        for f in sorted(BLOCKS.glob("*.md")):
            nn = f.name[:2]
            ids = AG_ID.findall(f.read_text(encoding="utf-8"))
            nums = []
            for blk, num in ids:
                self.assertEqual(blk, nn, f"{f.name} 中 AG-{blk}-{num} 块号不符")
                nums.append(int(num))
                aid = f"AG-{blk}-{num}"
                self.assertNotIn(aid, seen, f"重复 AG-ID: {aid}")
                seen.add(aid)
            self.assertEqual(nums, list(range(1, len(nums) + 1)),
                             f"{f.name} 的 AG 序号应 1..N 连续")
            total += len(nums)
        self.assertGreaterEqual(total, 200, "判据总数异常偏少")

    def test_ag_refs_resolve(self):
        defined = {f"AG-{b}-{n}" for b, n in
                   AG_ID.findall("".join(f.read_text(encoding="utf-8")
                                         for f in BLOCKS.glob("*.md")))}
        missing = []
        for f in PKG.rglob("*.md"):
            for b, n in AG_REF.findall(f.read_text(encoding="utf-8")):
                if f"AG-{b}-{n}" not in defined:
                    missing.append(f"{f.relative_to(PKG)}: AG-{b}-{n}")
        self.assertEqual(missing, [], f"存在悬空 AG 引用: {missing[:10]}")

    def test_skill_index_matches_blocks(self):
        t = (PKG / "SKILL.md").read_text(encoding="utf-8")
        listed = re.findall(r"\|\s*\d\d\s*\|\s*`blocks/(\d\d-[a-z0-9-]+\.md)`", t)
        actual = [f.name for f in sorted(BLOCKS.glob("*.md"))]
        self.assertEqual(listed, actual, "SKILL.md 块索引与 blocks/ 文件不一致")

    def test_block_file_refs_exist(self):
        names = {f.name for f in BLOCKS.glob("*.md")}
        bad = []
        for f in PKG.rglob("*.md"):
            for ref in re.findall(r"blocks/(\d\d-[a-z0-9-]+\.md)", f.read_text(encoding="utf-8")):
                if ref not in names:
                    bad.append(f"{f.relative_to(PKG)} → blocks/{ref}")
        self.assertEqual(bad, [], f"悬空块文件引用: {bad}")

    def test_flows_present_and_refs_valid(self):
        for name in ("design.md", "refactor.md", "review.md"):
            t = (FLOWS / name).read_text(encoding="utf-8")
            self.assertTrue(len(t) > 300, f"flows/{name} 过短")
            for ref in re.findall(r"blocks/(\d\d-[a-z0-9-]+\.md)", t):
                self.assertTrue((BLOCKS / ref).is_file(), f"flows/{name} 引用不存在: {ref}")

    def test_repo_indexes_synced(self):
        for path in ("AGENTS.md", "README.md", "CONTEXT.md", "skills.json"):
            self.assertIn("architecture-guide", (ROOT / path).read_text(encoding="utf-8"),
                          f"{path} 未同步 architecture-guide")


if __name__ == "__main__":
    unittest.main()

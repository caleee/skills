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
                  "references/architecture-guide.schema.json",
                  "references/review-report.template.md", "references/adr.template.md",
                  "scripts/arch_check.py",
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

    def test_one_ag_definition_per_line(self):
        bad = []
        for f in sorted(BLOCKS.glob("*.md")):
            for no, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if "**AG-" in line:
                    ids = AG_ID.findall(line)
                    if len(ids) != 1 or not line.startswith("- **AG-"):
                        bad.append(f"{f.name}:{no}")
        self.assertEqual(bad, [], f"每行应只有一条行首 AG 定义: {bad}")

    def test_self_contained_no_third_party_skill_mentions(self):
        banned = (
            "agent-pipeline", "llm-wiki", "plan-persist", "grilling", "nathankim0",
            "omaromar", "diogoX451", "diogo", "PanGan21", "wshobson", "VoltAgent",
            "contains-studio", "google-cloud-waf", "aws-well-architected-review",
        )
        hits = []
        files = [ROOT / "architecture-guide.md", *PKG.rglob("*.md"),
                 *PKG.rglob("*.json"), *PKG.rglob("*.py")]
        for f in files:
            t = f.read_text(encoding="utf-8")
            for b in banned:
                if b in t:
                    hits.append(f"{f.relative_to(ROOT)}: {b}")
        self.assertEqual(hits, [], f"skill 不应提及外部/第三方 skill: {hits}")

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

    def test_root_and_skill_description_match(self):
        root_fm = _frontmatter((ROOT / "architecture-guide.md").read_text(encoding="utf-8"))
        skill_fm = _frontmatter((PKG / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(root_fm.get("description"), skill_fm.get("description"),
                         "根索引与 SKILL.md 的 description 应一致")

    def test_ag_id_discipline_documented(self):
        t = (PKG / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("不复用", t)
        self.assertIn("已废弃", t)

    def test_repo_indexes_synced(self):
        for path in ("AGENTS.md", "README.md", "CONTEXT.md", "skills.json"):
            self.assertIn("architecture-guide", (ROOT / path).read_text(encoding="utf-8"),
                          f"{path} 未同步 architecture-guide")


if __name__ == "__main__":
    unittest.main()

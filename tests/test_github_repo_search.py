#!/usr/bin/env python3
"""github-repo-search CLI 单元测试 —— stdlib `unittest`，mock gh，**不联网**。

覆盖：查询限定符构建（stars/pushed/language/license/topic）、合并去重/过滤/排序/截断、
README 清洗与截断、search/inspect 的 gh 调用与输出、
compare 并排体检、依赖清单解析（8 种根清单）与 deps、
read 行窗口/字符截断、search-code/search-issues 合并去重与输出、
错误路径（gh 缺失/未登录/无结果/单仓失败）。

运行：`python3 -m unittest discover -s tests -v`
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import importlib.machinery
import importlib.util
import io
import json
import subprocess
import unittest
from pathlib import Path
from unittest import mock

CLI = (
    Path(__file__).resolve().parents[1]
    / "github-repo-search"
    / "cli"
    / "github-repo-search"
)


def _load_cli():
    loader = importlib.machinery.SourceFileLoader("github_repo_search_mod", str(CLI))
    spec = importlib.util.spec_from_loader("github_repo_search_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


gr = _load_cli()


def _proc(returncode: int = 0, stdout: str = "", stderr: str = ""):
    return subprocess.CompletedProcess(
        args=[], returncode=returncode, stdout=stdout, stderr=stderr
    )


def _row(
    name: str,
    stars: int,
    pushed: str = "2026-12-01T00:00:00Z",
    *,
    archived: bool = False,
    fork: bool = False,
    desc: str = "",
):
    return {
        "fullName": name,
        "description": desc,
        "stargazersCount": stars,
        "pushedAt": pushed,
        "updatedAt": pushed,
        "language": "Go",
        "license": {"key": "mit", "name": "MIT License"},
        "isArchived": archived,
        "isFork": fork,
        "url": f"https://github.com/{name}",
    }


def _run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = gr.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TestBuildSearchQuery(unittest.TestCase):
    def test_appends_default_qualifiers(self):
        q = gr.build_search_query("mcp server", today=dt.date(2026, 12, 24))
        self.assertEqual(q, "mcp server stars:>=100 pushed:>=2025-12-24")

    def test_custom_min_stars_and_days(self):
        q = gr.build_search_query(
            "low-code", min_stars=30, days=730, today=dt.date(2026, 12, 24)
        )
        self.assertEqual(q, "low-code stars:>=30 pushed:>=2024-12-24")

    def test_keeps_explicit_qualifiers(self):
        q = gr.build_search_query(
            "x stars:>=50 pushed:>=2024-01-01 language:go",
            today=dt.date(2026, 12, 24),
        )
        self.assertEqual(q, "x stars:>=50 pushed:>=2024-01-01 language:go")

    def test_negated_qualifier_is_recognized(self):
        q = gr.build_search_query(
            "-stars:>=50 vue", days=365, today=dt.date(2026, 12, 24)
        )
        self.assertEqual(q, "-stars:>=50 vue pushed:>=2025-12-24")


class TestFilterAndRank(unittest.TestCase):
    def setUp(self):
        self.rows = [
            _row("A/one", 800, "2026-12-01T00:00:00Z"),
            _row("a/one", 999, "2026-12-23T00:00:00Z"),  # 重复（大小写不敏感）→ 保留首条
            _row("A/arch", 5000, "2026-12-20T00:00:00Z", archived=True),
            _row("A/fork", 5000, "2026-12-20T00:00:00Z", fork=True),
            _row("A/low", 30, "2026-12-20T00:00:00Z"),
            _row("A/old", 500, "2024-01-01T00:00:00Z"),
            _row("B/two", 200, "2026-12-20T00:00:00Z"),
            _row("C/three", 200, "2026-12-22T00:00:00Z"),
        ]
        self.today = dt.date(2026, 12, 24)

    def test_dedup_filter_and_stars_sort(self):
        got = gr.filter_and_rank(
            self.rows,
            min_stars=100,
            days=365,
            limit=2,
            sort="stars",
            today=self.today,
        )
        self.assertEqual([r["fullName"] for r in got], ["A/one", "C/three"])
        self.assertEqual(got[0]["stargazersCount"], 800)  # 首条获胜，不是 999

    def test_updated_sort(self):
        got = gr.filter_and_rank(
            self.rows,
            min_stars=100,
            days=365,
            limit=2,
            sort="updated",
            today=self.today,
        )
        self.assertEqual([r["fullName"] for r in got], ["C/three", "B/two"])

    def test_best_match_keeps_input_order(self):
        got = gr.filter_and_rank(
            self.rows,
            min_stars=100,
            days=365,
            limit=3,
            sort="best-match",
            today=self.today,
        )
        self.assertEqual([r["fullName"] for r in got], ["A/one", "B/two", "C/three"])

    def test_filters_all_bad_rows(self):
        got = gr.filter_and_rank(
            [r for r in self.rows if r["fullName"] in ("A/arch", "A/fork", "A/low", "A/old")],
            min_stars=100,
            days=365,
            limit=10,
            sort="stars",
            today=self.today,
        )
        self.assertEqual(got, [])

    def test_non_dict_rows_ignored(self):
        got = gr.filter_and_rank(
            ["junk", None, _row("A/one", 500)],
            min_stars=100,
            days=365,
            limit=5,
            sort="stars",
            today=self.today,
        )
        self.assertEqual([r["fullName"] for r in got], ["A/one"])


class TestLicenseName(unittest.TestCase):
    def test_prefers_spdx_then_name_then_key(self):
        self.assertEqual(gr._license_name({"spdx_id": "MIT", "key": "mit"}), "MIT")
        self.assertEqual(gr._license_name({"key": "mit", "name": "MIT License"}), "MIT License")
        self.assertEqual(gr._license_name({"key": "mit"}), "mit")
        self.assertEqual(gr._license_name(None), "")


class TestCleanReadme(unittest.TestCase):
    def test_strips_badges_html_links_and_headings(self):
        raw = (
            "# Title\n\n"
            "[![Build](https://img.shields.io/badge/x)](https://ci)\n"
            "<img src='x'>Hello **world**\n\n"
            "[link](https://a)\n\n\n\nend"
        )
        out = gr.clean_readme(raw, 500)
        self.assertIn("Title", out)
        self.assertIn("Hello **world**", out)
        self.assertIn("link", out)
        self.assertIn("end", out)
        self.assertNotIn("img.shields.io", out)
        self.assertNotIn("<img", out)
        self.assertNotIn("https://a", out)
        self.assertNotIn("# Title", out)

    def test_truncates_with_ellipsis(self):
        out = gr.clean_readme("a" * 50, 10)
        self.assertEqual(len(out), 11)
        self.assertTrue(out.endswith("…"))

    def test_empty(self):
        self.assertEqual(gr.clean_readme("", 100), "")


class TestSearchCommand(unittest.TestCase):
    def test_multi_query_merges_dedups_and_outputs_table(self):
        first = json.dumps([_row("A/one", 800), _row("B/two", 200)])
        second = json.dumps([_row("A/one", 800), _row("C/three", 300)])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return _proc(0, stdout=first if len(calls) == 1 else second)

        args = argparse.Namespace(
            query=["q1", "q2"],
            min_stars=100,
            days=365,
            limit=10,
            sort="stars",
            json=False,
            gh="gh",
        )
        with mock.patch.object(gr.subprocess, "run", side_effect=fake_run):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 0)
        table = out.getvalue()
        self.assertEqual(table.count("[A/one]"), 1)  # 去重（链接文本只出现一次）
        self.assertIn("B/two", table)
        self.assertIn("C/three", table)
        self.assertIn("| Stars |", table)
        self.assertEqual(len(calls), 2)
        for argv in calls:
            joined = " ".join(argv)
            self.assertIn("search repos", joined)
            self.assertIn("stars:>=100", joined)
            self.assertIn("pushed:>=", joined)
            self.assertIn("--sort stars", joined)

    def test_empty_result_exits_2_with_hint(self):
        args = argparse.Namespace(
            query=["nothing"], min_stars=100, days=365, limit=5,
            sort="stars", json=False, gh="gh",
        )
        with mock.patch.object(gr.subprocess, "run", return_value=_proc(0, stdout="[]")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 2)
        self.assertIn("无候选", out.getvalue())

    def test_non_list_json_is_error_and_exits_1(self):
        args = argparse.Namespace(
            query=["q"], min_stars=100, days=365, limit=5,
            sort="stars", json=False, gh="gh",
        )
        with mock.patch.object(
            gr.subprocess, "run", return_value=_proc(0, stdout='{"message":"oops"}')
        ):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 1)
        self.assertIn("非列表", err.getvalue())

    def test_best_match_omits_sort_flag_and_keeps_order(self):
        payload = json.dumps([_row("C/three", 300), _row("A/one", 800)])
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return _proc(0, stdout=payload)

        args = argparse.Namespace(
            query=["q"], min_stars=100, days=365, limit=10,
            sort="best-match", json=False, gh="gh",
        )
        with mock.patch.object(gr.subprocess, "run", side_effect=fake_run):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 0)
        self.assertNotIn("--sort", calls[0])
        self.assertIn("--", calls[0])
        table = out.getvalue()
        self.assertLess(table.find("C/three"), table.find("A/one"))

    def test_partial_query_failure_continues(self):
        payload = json.dumps([_row("A/one", 800)])
        procs = [_proc(1, stderr="HTTP 403 rate limit"), _proc(0, stdout=payload)]
        args = argparse.Namespace(
            query=["bad", "good"], min_stars=100, days=365, limit=5,
            sort="stars", json=False, gh="gh",
        )
        with mock.patch.object(gr.subprocess, "run", side_effect=procs):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 0)
        self.assertIn("A/one", out.getvalue())
        self.assertIn("⚠", err.getvalue())

    def test_json_output_passthrough(self):
        payload = json.dumps([_row("A/one", 800)])
        args = argparse.Namespace(
            query=["q"], min_stars=100, days=365, limit=5,
            sort="stars", json=True, gh="gh",
        )
        with mock.patch.object(gr.subprocess, "run", return_value=_proc(0, stdout=payload)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data[0]["fullName"], "A/one")


class TestGhErrors(unittest.TestCase):
    def test_gh_missing_returns_1_with_hint(self):
        with mock.patch.object(gr.subprocess, "run", side_effect=FileNotFoundError):
            rc, _, err = _run(["search", "-q", "x"])
        self.assertEqual(rc, 1)
        self.assertIn("gh", err)
        self.assertIn("auth login", err)

    def test_gh_not_logged_in_returns_1(self):
        proc = _proc(1, stderr="You are not logged in. Run gh auth login.")
        with mock.patch.object(gr.subprocess, "run", return_value=proc):
            rc, _, err = _run(["search", "-q", "x"])
        self.assertEqual(rc, 1)
        self.assertIn("gh auth login", err)

    def test_usage_error_exits_1(self):
        with self.assertRaises(SystemExit) as cm:
            gr.main(["search"])  # 缺 -q
        self.assertEqual(cm.exception.code, 1)

    def test_numeric_validation_rejects_bad_values(self):
        for argv in (
            ["search", "-q", "x", "--limit", "-1"],
            ["search", "-q", "x", "--days", "1000000000"],
            ["search", "-q", "x", "--min-stars", "-5"],
            ["inspect", "o/r", "--readme-chars", "-20"],
        ):
            with self.subTest(argv=argv):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as cm:
                        gr.main(argv)
                self.assertEqual(cm.exception.code, 1)

    def test_inspect_gh_missing_returns_1(self):
        with mock.patch.object(gr.subprocess, "run", side_effect=FileNotFoundError):
            rc, _, err = _run(["inspect", "o/r"])
        self.assertEqual(rc, 1)
        self.assertIn("gh", err)

    def test_inspect_gh_not_logged_in_returns_1(self):
        proc = _proc(1, stderr="You are not logged in. Run gh auth login.")
        with mock.patch.object(gr.subprocess, "run", return_value=proc):
            rc, _, err = _run(["inspect", "o/r"])
        self.assertEqual(rc, 1)
        self.assertIn("gh auth login", err)


class TestInspectCommand(unittest.TestCase):
    META = {
        "html_url": "https://github.com/o/r",
        "description": "Demo repo",
        "stargazers_count": 123,
        "forks_count": 4,
        "language": "Go",
        "license": {"spdx_id": "MIT", "name": "MIT License"},
        "archived": False,
        "pushed_at": "2026-12-01T00:00:00Z",
        "created_at": "2020-01-01T00:00:00Z",
        "topics": ["cli", "demo"],
        "open_issues_count": 7,
        "homepage": "https://example.com",
    }

    def _fake_gh(self, argv, gh="gh"):
        if argv[:2] == ["api", "repos/o/r"]:
            return json.dumps(self.META)
        if argv[:2] == ["api", "repos/o/r/releases/latest"]:
            return json.dumps(
                {"tag_name": "v1.2.3", "published_at": "2026-01-02T00:00:00Z"}
            )
        if argv[:2] == ["api", "repos/o/r/readme"]:
            return "# Demo\n[![b](https://img.shields.io/x)](https://ci)\nHello"
        raise gr.GhError("Not Found")

    def test_inspect_json_success(self):
        with mock.patch.object(gr, "run_gh", side_effect=self._fake_gh):
            rc, out, _ = _run(["inspect", "o/r", "--json", "--readme-chars", "80"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(len(data), 1)
        item = data[0]
        self.assertEqual(item["repo"], "o/r")
        self.assertEqual(item["stars"], 123)
        self.assertEqual(item["license"], "MIT")
        self.assertEqual(item["topics"], ["cli", "demo"])
        self.assertEqual(item["latestRelease"]["tag"], "v1.2.3")
        self.assertIn("Demo", item["readme"])
        self.assertNotIn("img.shields.io", item["readme"])

    def test_inspect_missing_release_and_readme(self):
        def fake(argv, gh="gh"):
            if argv[:2] == ["api", "repos/o/r"]:
                return json.dumps(self.META)
            raise gr.GhError("HTTP 404: Not Found")

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["inspect", "o/r", "--json"])
        self.assertEqual(rc, 0)
        item = json.loads(out)[0]
        self.assertIsNone(item["latestRelease"])
        self.assertEqual(item["readme"], "")

    def test_inspect_partial_failure_continues(self):
        def fake(argv, gh="gh"):
            if argv[:2] == ["api", "repos/bad/one"]:
                raise gr.GhError("HTTP 404: Not Found")
            return self._fake_gh(argv)

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["inspect", "bad/one", "o/r"])
        self.assertEqual(rc, 0)
        self.assertIn("获取失败", out)
        self.assertIn("### o/r", out)
        self.assertIn("Stars 123", out)
        self.assertIn("v1.2.3", out)

    def test_inspect_all_failed_returns_2(self):
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhError("HTTP 404")):
            rc, out, _ = _run(["inspect", "o/r", "--json"])
        self.assertEqual(rc, 2)
        data = json.loads(out)
        self.assertIn("error", data[0])

    def test_inspect_bad_slug_format(self):
        item = gr.inspect_repo("not-a-repo")
        self.assertIn("error", item)
        self.assertIn("owner/repo", item["error"])
        self.assertIn("url", item)

    def test_inspect_non_object_meta_is_error(self):
        with mock.patch.object(gr, "run_gh", return_value="[]"):
            rc, out, _ = _run(["inspect", "o/r", "--json"])
        self.assertEqual(rc, 2)
        item = json.loads(out)[0]
        self.assertIn("非对象", item["error"])


class TestSearchEnhancements(unittest.TestCase):
    def test_structured_qualifiers_appended(self):
        q = gr.build_search_query(
            "cli",
            today=dt.date(2026, 12, 24),
            language="Jupyter Notebook",
            license="mit",
            topics=["mcp", "tool"],
        )
        self.assertEqual(
            q,
            'cli stars:>=100 pushed:>=2025-12-24 language:"Jupyter Notebook" '
            "license:mit topic:mcp topic:tool",
        )

    def test_structured_qualifiers_skip_when_query_has_them(self):
        q = gr.build_search_query(
            "cli language:go license:apache-2.0 topic:cli",
            today=dt.date(2026, 12, 24),
            language="rust",
            license="mit",
            topics=["other"],
        )
        self.assertEqual(
            q, "cli language:go license:apache-2.0 topic:cli stars:>=100 pushed:>=2025-12-24"
        )

    def test_filter_can_include_archived_and_forks(self):
        rows = [
            _row("A/ok", 500, "2026-12-20T00:00:00Z"),
            _row("A/arch", 5000, "2026-12-20T00:00:00Z", archived=True),
            _row("A/fork", 5000, "2026-12-20T00:00:00Z", fork=True),
        ]
        default = gr.filter_and_rank(rows, today=dt.date(2026, 12, 24))
        self.assertEqual([r["fullName"] for r in default], ["A/ok"])
        with_arch = gr.filter_and_rank(
            rows, today=dt.date(2026, 12, 24), include_archived=True
        )
        self.assertEqual([r["fullName"] for r in with_arch], ["A/arch", "A/ok"])
        with_both = gr.filter_and_rank(
            rows,
            today=dt.date(2026, 12, 24),
            include_archived=True,
            include_forks=True,
        )
        self.assertEqual(len(with_both), 3)

    def test_search_command_passes_new_filters(self):
        payload = json.dumps(
            [
                _row("A/arch", 5000, "2026-12-20T00:00:00Z", archived=True),
                _row("A/fork", 5000, "2026-12-20T00:00:00Z", fork=True),
                _row("A/ok", 500, "2026-12-20T00:00:00Z"),
            ]
        )
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            return _proc(0, stdout=payload)

        args = argparse.Namespace(
            query=["cli"],
            min_stars=100,
            days=365,
            limit=10,
            sort="stars",
            json=True,
            gh="gh",
            language="Go",
            license="mit",
            topic=["cli"],
            include_archived=True,
            include_forks=True,
        )
        with mock.patch.object(gr.subprocess, "run", side_effect=fake_run):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = gr.cmd_search(args)
        self.assertEqual(rc, 0)
        joined = " ".join(calls[0])
        self.assertIn("language:Go", joined)
        self.assertIn("license:mit", joined)
        self.assertIn("topic:cli", joined)
        names = [r["fullName"] for r in json.loads(out.getvalue())]
        self.assertEqual(names, ["A/arch", "A/fork", "A/ok"])


class TestCompareCommand(unittest.TestCase):
    @staticmethod
    def _meta(name, stars=100):
        return {
            "html_url": f"https://github.com/{name}",
            "description": f"repo {name}",
            "stargazers_count": stars,
            "forks_count": 7,
            "language": "Go",
            "license": {"spdx_id": "MIT"},
            "archived": False,
            "pushed_at": "2026-12-01T00:00:00Z",
            "created_at": "2020-01-01T00:00:00Z",
            "topics": ["cli"],
            "open_issues_count": 3,
            "homepage": "",
            "size": 2048,
            "default_branch": "main",
        }

    def _fake(self, argv, gh="gh"):
        endpoint = argv[1] if len(argv) > 1 else ""
        if endpoint == "repos/o/r":
            return json.dumps(self._meta("o/r", 123))
        if endpoint == "repos/o/r/releases/latest":
            return json.dumps({"tag_name": "v1.0.0", "published_at": "2026-01-02T00:00:00Z"})
        if endpoint == "repos/o/s":
            return json.dumps(self._meta("o/s", 456))
        raise gr.GhError("HTTP 404: Not Found")

    def test_compare_json_and_table(self):
        with mock.patch.object(gr, "run_gh", side_effect=self._fake):
            rc, out, _ = _run(["compare", "o/r", "o/s", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual([d["stars"] for d in data], [123, 456])
        self.assertEqual(data[0]["sizeKB"], 2048)
        self.assertEqual(data[0]["defaultBranch"], "main")
        self.assertEqual(data[0]["latestRelease"]["tag"], "v1.0.0")
        self.assertIsNone(data[1]["latestRelease"])
        with mock.patch.object(gr, "run_gh", side_effect=self._fake):
            rc, out, _ = _run(["compare", "o/r", "o/s"])
        self.assertEqual(rc, 0)
        self.assertIn("| Stars | Forks |", out)
        self.assertIn("o/r", out)
        self.assertIn("v1.0.0", out)
        self.assertIn("2048", out)

    def test_compare_partial_and_all_failure(self):
        def fake(argv, gh="gh"):
            if argv[1] == "repos/o/r":
                return json.dumps(self._meta("o/r", 123))
            raise gr.GhError("HTTP 404: Not Found")

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["compare", "bad/one", "o/r"])
        self.assertEqual(rc, 0)
        self.assertIn("获取失败", out)
        self.assertIn("o/r", out)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhError("HTTP 404")):
            rc, out, _ = _run(["compare", "o/r", "o/s", "--json"])
        self.assertEqual(rc, 2)
        self.assertTrue(all("error" in d for d in json.loads(out)))

    def test_compare_requires_two_repos_and_env_error(self):
        rc, _, err = _run(["compare", "o/r"])
        self.assertEqual(rc, 1)
        self.assertIn("至少给两个", err)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhEnvError("gh 未登录")):
            rc, _, err = _run(["compare", "o/r", "o/s"])
        self.assertEqual(rc, 1)
        self.assertIn("未登录", err)


class TestManifestParsing(unittest.TestCase):
    def test_package_json(self):
        text = json.dumps(
            {
                "dependencies": {"react": "^18", "zod": "3"},
                "devDependencies": {"vitest": "1"},
                "optionalDependencies": {"fsevents": "2"},
            }
        )
        self.assertEqual(
            gr.parse_manifest("package.json", text),
            ["react", "zod", "vitest", "fsevents"],
        )

    def test_requirements_and_gemfile(self):
        req = "# c\nflask>=2\nrequests[socks]==2.31 ; python_version>'3'\n-r other.txt\npkg @ https://x\n"
        self.assertEqual(gr.parse_manifest("requirements.txt", req), ["flask", "requests", "pkg"])
        gem = "source 'https://rubygems.org'\ngem 'rails', '~> 7'\ngem \"pg\"\n"
        self.assertEqual(gr.parse_manifest("Gemfile", gem), ["rails", "pg"])

    def test_pyproject(self):
        text = """
[project]
name = "demo"
dependencies = ["requests>=2", "click"]
[project.optional-dependencies]
dev = ["pytest"]
[tool.poetry.dependencies]
python = "^3.11"
httpx = "^0.27"
[tool.poetry.group.dev.dependencies]
ruff = "^0.5"
"""
        self.assertEqual(
            gr.parse_manifest("pyproject.toml", text),
            ["requests", "click", "pytest", "httpx", "ruff"],
        )

    def test_cargo_go_composer_pubspec(self):
        cargo = '[package]\nname="x"\n[dependencies]\nserde = "1"\n[dev-dependencies]\ntokio = "1"\n[target.\'cfg(unix)\'.dependencies]\nlibc="0.2"\n'
        self.assertEqual(
            gr.parse_manifest("Cargo.toml", cargo), ["serde", "tokio", "libc"]
        )
        gomod = "module x\nrequire (\n  github.com/a/b v1.0.0\n  github.com/c/d v2.0.0 // indirect\n)\nrequire github.com/e/f v0.1.0\n"
        self.assertEqual(
            gr.parse_manifest("go.mod", gomod),
            ["github.com/a/b", "github.com/c/d", "github.com/e/f"],
        )
        composer = json.dumps(
            {"require": {"php": "^8", "ext-json": "*", "monolog/monolog": "^3"}, "require-dev": {"phpunit/phpunit": "^11"}}
        )
        self.assertEqual(
            gr.parse_manifest("composer.json", composer),
            ["monolog/monolog", "phpunit/phpunit"],
        )
        pubspec = "name: app\ndependencies:\n  flutter:\n    sdk: flutter\n  http: ^1.0.0\ndev_dependencies:\n  test: ^1.0.0\n"
        self.assertEqual(
            gr.parse_manifest("pubspec.yaml", pubspec), ["flutter", "http", "test"]
        )

    def test_bad_content_returns_empty(self):
        self.assertEqual(gr.parse_manifest("package.json", "{bad"), [])
        self.assertEqual(gr.parse_manifest("pyproject.toml", "[broken"), [])
        self.assertEqual(gr.parse_manifest("unknown.file", "x"), [])


class TestDepsCommand(unittest.TestCase):
    def _fake(self, argv, gh="gh"):
        endpoint = argv[1]
        if endpoint == "repos/o/r/contents":
            return json.dumps(
                [
                    {"name": "package.json", "type": "file"},
                    {"name": "requirements.txt", "type": "file"},
                    {"name": "src", "type": "dir"},
                ]
            )
        if endpoint == "repos/o/r/contents/package.json":
            return json.dumps({"dependencies": {"react": "^18"}})
        if endpoint == "repos/o/r/contents/requirements.txt":
            return "flask>=2\n"
        raise gr.GhError("HTTP 404: Not Found")

    def test_deps_json_table_and_hint(self):
        with mock.patch.object(gr, "run_gh", side_effect=self._fake):
            rc, out, _ = _run(["deps", "o/r", "--json"])
        self.assertEqual(rc, 0)
        item = json.loads(out)[0]
        self.assertEqual(item["manifests"]["package.json"]["dependencies"], ["react"])
        self.assertEqual(item["manifests"]["requirements.txt"]["install"], "pip install -r requirements.txt")
        self.assertEqual(item["errors"], [])
        with mock.patch.object(gr, "run_gh", side_effect=self._fake):
            rc, out, _ = _run(["deps", "o/r"])
        self.assertEqual(rc, 0)
        self.assertIn("package.json：1 个依赖", out)
        self.assertIn("pip install", out)

    def test_deps_no_manifest_and_partial_failure(self):
        def fake(argv, gh="gh"):
            if argv[1] == "repos/o/r/contents":
                return json.dumps([{"name": "README.md", "type": "file"}])
            raise gr.GhError("HTTP 404: Not Found")

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["deps", "o/r"])
        self.assertEqual(rc, 2)
        self.assertIn("未发现支持的根清单", out)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhEnvError("未登录")):
            rc, _, err = _run(["deps", "o/r"])
        self.assertEqual(rc, 1)
        self.assertIn("未登录", err)


class TestReadCommand(unittest.TestCase):
    CONTENT = "line1\nline2\nline3\nline4\n"

    def test_read_window_ref_encoding_and_json(self):
        calls = []

        def fake(argv, gh="gh"):
            calls.append(argv)
            return self.CONTENT

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(
                [
                    "read",
                    "o/r",
                    "docs/My File.md",
                    "--ref",
                    "feature/x",
                    "--start-line",
                    "2",
                    "--max-lines",
                    "2",
                    "--json",
                ]
            )
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data["content"], "line2\nline3")
        self.assertEqual(data["totalLines"], 4)
        self.assertEqual(data["startLine"], 2)
        self.assertEqual(data["lineCount"], 2)
        self.assertTrue(data["truncated"])
        self.assertEqual(data["truncatedBy"], "lines")
        self.assertEqual(
            calls[0][1],
            "repos/o/r/contents/docs/My%20File.md?ref=feature%2Fx",
        )
        self.assertIn("application/vnd.github.raw", " ".join(calls[0]))

    def test_read_chars_truncation_and_human_output(self):
        with mock.patch.object(gr, "run_gh", return_value="abcdef\nghijkl\n"):
            rc, out, _ = _run(["read", "o/r", "a.txt", "--max-chars", "4"])
        self.assertEqual(rc, 0)
        self.assertIn("abcd", out)
        self.assertIn("已截断", out)
        self.assertNotIn("ghijkl", out)

    def test_read_invalid_path_and_api_error(self):
        rc, out, _ = _run(["read", "o/r", "../secret", "--json"])
        self.assertEqual(rc, 2)
        self.assertIn("相对路径", json.loads(out)["error"])
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhError("HTTP 404: Not Found")):
            rc, out, _ = _run(["read", "o/r", "missing.md"])
        self.assertEqual(rc, 2)
        self.assertIn("获取失败", out)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhEnvError("未登录")):
            rc, _, err = _run(["read", "o/r", "a.txt"])
        self.assertEqual(rc, 1)
        self.assertIn("未登录", err)

    def test_read_start_line_beyond_end(self):
        with mock.patch.object(gr, "run_gh", return_value="a\nb\n"):
            rc, out, _ = _run(["read", "o/r", "a.txt", "--start-line", "9", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertEqual(data["content"], "")
        self.assertEqual(data["lineCount"], 0)
        self.assertFalse(data["truncated"])


class TestCodeAndIssueSearch(unittest.TestCase):
    CODE_ROWS = [
        {
            "path": "src/a.py",
            "repository": {"nameWithOwner": "o/r"},
            "sha": "1",
            "textMatches": [{"fragment": "def foo(): pass"}],
            "url": "https://github.com/o/r/blob/1/src/a.py",
        },
        {
            "path": "src/a.py",
            "repository": {"nameWithOwner": "o/r"},
            "sha": "1",
            "textMatches": [],
            "url": "https://github.com/o/r/blob/1/src/a.py",
        },
    ]
    ISSUE_ROWS = [
        {
            "number": 3,
            "title": "Bug",
            "state": "open",
            "isPullRequest": False,
            "repository": {"nameWithOwner": "o/r"},
            "url": "https://github.com/o/r/issues/3",
            "updatedAt": "2026-12-01T00:00:00Z",
            "commentsCount": 1,
        },
        {
            "number": 4,
            "title": "Fix bug",
            "state": "open",
            "isPullRequest": True,
            "repository": {"nameWithOwner": "o/r"},
            "url": "https://github.com/o/r/pull/4",
            "updatedAt": "2026-12-02T00:00:00Z",
            "commentsCount": 0,
        },
    ]

    def test_search_code_flags_dedupe_and_output(self):
        calls = []

        def fake(argv, gh="gh"):
            calls.append(argv)
            return json.dumps(self.CODE_ROWS)

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["search-code", "-q", "def foo", "--language", "python", "--limit", "5"])
        self.assertEqual(rc, 0)
        self.assertIn("src/a.py", out)
        self.assertEqual(out.count("| src/a.py |"), 1)
        self.assertIn("search code", " ".join(calls[0]))
        self.assertIn("--language python", " ".join(calls[0]))
        with mock.patch.object(gr, "run_gh", return_value=json.dumps(self.CODE_ROWS)):
            rc, out, _ = _run(["search-code", "-q", "def foo", "--json"])
        self.assertEqual(rc, 0)
        self.assertEqual(len(json.loads(out)), 1)

    def test_search_issues_state_and_pr_label(self):
        calls = []

        def fake(argv, gh="gh"):
            calls.append(argv)
            return json.dumps(self.ISSUE_ROWS)

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, _ = _run(["search-issues", "-q", "bug", "--state", "open"])
        self.assertEqual(rc, 0)
        self.assertIn("PR", out)
        self.assertIn("Issue", out)
        self.assertIn("--state open", " ".join(calls[0]))
        self.assertIn("Bug", out)
        self.assertIn("Fix bug", out)

    def test_query_with_spaces_is_split_into_terms(self):
        calls = []

        def fake(argv, gh="gh"):
            calls.append(argv)
            return "[]"

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            _run(["search-issues", "-q", "repo:cli/cli bug"])
            _run(["search-code", "-q", 'repo:cli/cli "func main"'])
        self.assertEqual(calls[0][-3:], ["--", "repo:cli/cli", "bug"])
        self.assertEqual(calls[1][-3:], ["--", "repo:cli/cli", "func main"])

    def test_code_and_issue_empty_and_failure_exit_codes(self):
        with mock.patch.object(gr, "run_gh", return_value="[]"):
            rc, out, _ = _run(["search-code", "-q", "x"])
        self.assertEqual(rc, 2)
        self.assertIn("无匹配的代码", out)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhError("HTTP 403")):
            rc, _, err = _run(["search-code", "-q", "x"])
        self.assertEqual(rc, 1)
        self.assertIn("⚠", err)
        with mock.patch.object(gr, "run_gh", return_value="[]"):
            rc, out, _ = _run(["search-issues", "-q", "x"])
        self.assertEqual(rc, 2)
        self.assertIn("无匹配的 issue", out)
        with mock.patch.object(gr, "run_gh", side_effect=gr.GhError("HTTP 403")):
            rc, _, err = _run(["search-issues", "-q", "x"])
        self.assertEqual(rc, 1)
        self.assertIn("⚠", err)

    def test_partial_query_failure_continues(self):
        calls = []

        def fake(argv, gh="gh"):
            calls.append(argv)
            if len(calls) == 1:
                raise gr.GhError("HTTP 403")
            return json.dumps(self.ISSUE_ROWS)

        with mock.patch.object(gr, "run_gh", side_effect=fake):
            rc, out, err = _run(["search-issues", "-q", "bad", "-q", "good"])
        self.assertEqual(rc, 0)
        self.assertIn("Bug", out)
        self.assertIn("⚠", err)


class TestParserSurface(unittest.TestCase):
    def test_new_flags_parse(self):
        args = gr.build_parser().parse_args(
            [
                "search",
                "-q",
                "cli",
                "--language",
                "Rust",
                "--license",
                "mit",
                "--topic",
                "mcp",
                "--include-archived",
                "--include-forks",
            ]
        )
        self.assertEqual(args.language, "Rust")
        self.assertEqual(args.license, "mit")
        self.assertEqual(args.topic, ["mcp"])
        self.assertTrue(args.include_archived)
        self.assertTrue(args.include_forks)

    def test_help_lists_new_commands(self):
        parser = gr.build_parser()
        text = parser.format_help()
        for command in ("compare", "deps", "read", "search-code", "search-issues"):
            self.assertIn(command, text)


if __name__ == "__main__":
    unittest.main()

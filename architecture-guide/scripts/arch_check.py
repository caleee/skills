#!/usr/bin/env python3
"""architecture-guide 可选架构检测器（stdlib-only，Python 3.11+）。

用法：
  python3 scripts/arch_check.py check [--root DIR] [--config PATH] [--json]
  python3 scripts/arch_check.py validate-config [--config PATH]

读取项目根 `.architecture-guide.toml`（格式见 skill 的 TEMPLATE.md / references/architecture-guide.schema.json），
只做**高确定性**三类检查：
  - layer_violations : 跨层 import 不在 [dependencies] 允许列表（同层允许；未列层视为 []；仅写 [layers] 不写
                       [dependencies] 视为不允许任何跨层依赖）；以及跨模块 import 不在 [modules.*].allowed 内
  - framework_leaks  : [forbidden] 声明的框架/模块 import 前缀出现在该层
  - cycles           : [modules] 模块级依赖环；未配置 [modules] 时按文件级依赖环

设计原则：窄、低假阳性、声明驱动。导入根仅支持项目根与 src/；其他布局/非 Python 栈请用生态工具
（ArchUnit/import-linter/dependency-cruiser 等）。
退出码：0 通过（含仅 warn）；1 存在 error 级 finding；2 用法/配置错误。
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import sys
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

STYLES = {"clean", "hexagonal", "layered", "modular-monolith", "microservices", "custom"}
CHECK_LEVELS = {"error", "warn", "off"}
CHECK_KEYS = ("layer_violations", "cycles", "framework_leaks")
AG_HINT = {"layer_violations": "AG-02-01", "framework_leaks": "AG-09-03", "cycles": "AG-03-07"}
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache",
             ".ruff_cache", ".tox", ".pytest_cache", "build", "dist", ".idea"}


class ConfigError(Exception):
    pass


# ---------------------------------------------------------------- config

def load_config(path: Path) -> dict:
    if tomllib is None:
        raise ConfigError("需要 Python 3.11+ 的 tomllib")
    if not path.is_file():
        raise ConfigError(f"找不到配置文件: {path}")
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except Exception as e:  # tomllib.TOMLDecodeError 等
        raise ConfigError(f"TOML 解析失败: {e}") from e
    return data


def _is_str_list(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v)


def validate_config(cfg: dict) -> list[str]:
    """校验配置结构；返回错误列表（空 = 通过）。"""
    if not isinstance(cfg, dict):
        return ["配置根须为表（table）"]
    errs: list[str] = []
    allowed_top = {"project", "layers", "dependencies", "forbidden", "modules", "checks", "adr"}
    unknown = set(cfg) - allowed_top
    if unknown:
        errs.append(f"未知顶层节: {sorted(unknown)}")

    proj = cfg.get("project", {})
    if not isinstance(proj, dict):
        errs.append("[project] 须为表")
    else:
        extra = set(proj) - {"name", "style"}
        if extra:
            errs.append(f"[project] 未知键: {sorted(extra)}")
        name = proj.get("name")
        if not isinstance(name, str) or not name.strip():
            errs.append("[project].name 必填字符串")
        style = proj.get("style", "layered")
        if not isinstance(style, str) or style not in STYLES:
            errs.append(f"[project].style 非法: {style!r}（可选 {sorted(STYLES)}）")

    layers = cfg.get("layers", {})
    layer_names: set[str] = set()
    if not isinstance(layers, dict):
        errs.append("[layers] 须为表")
    else:
        for k, v in layers.items():
            layer_names.add(k)
            if not _is_str_list(v) or not v:
                errs.append(f"[layers].{k} 须为非空字符串列表")

    deps = cfg.get("dependencies", {})
    if not isinstance(deps, dict):
        errs.append("[dependencies] 须为表")
    elif layers:
        for k, v in deps.items():
            if k not in layer_names:
                errs.append(f"[dependencies].{k} 未在 [layers] 定义")
            if not _is_str_list(v):
                errs.append(f"[dependencies].{k} 须为字符串列表")
            else:
                for t in v:
                    if t != k and t not in layer_names:
                        errs.append(f"[dependencies].{k} 指向未定义层: {t}")

    forb = cfg.get("forbidden", {})
    if not isinstance(forb, dict):
        errs.append("[forbidden] 须为表")
    else:
        for k, v in forb.items():
            if layers and k not in layer_names:
                errs.append(f"[forbidden].{k} 未在 [layers] 定义")
            if not _is_str_list(v):
                errs.append(f"[forbidden].{k} 须为字符串列表")

    mods = cfg.get("modules", {})
    mod_names = set(mods) if isinstance(mods, dict) else set()
    if not isinstance(mods, dict):
        errs.append("[modules] 须为表")
    else:
        for k, v in mods.items():
            if not isinstance(v, dict):
                errs.append(f"[modules].{k} 须为表")
                continue
            extra = set(v) - {"paths", "allowed"}
            if extra:
                errs.append(f"[modules].{k} 未知键: {sorted(extra)}")
            if not _is_str_list(v.get("paths")) or not v.get("paths"):
                errs.append(f"[modules].{k}.paths 须为非空字符串列表")
            if "allowed" in v:
                if not _is_str_list(v["allowed"]):
                    errs.append(f"[modules].{k}.allowed 须为字符串列表")
                else:
                    for t in v["allowed"]:
                        if t != k and t not in mod_names:
                            errs.append(f"[modules].{k}.allowed 指向未定义模块: {t}")

    checks = cfg.get("checks", {})
    if not isinstance(checks, dict):
        errs.append("[checks] 须为表")
    else:
        for k, v in checks.items():
            if k not in CHECK_KEYS:
                errs.append(f"[checks] 未知键: {k}（可选 {list(CHECK_KEYS)}）")
            elif not isinstance(v, str) or v not in CHECK_LEVELS:
                errs.append(f"[checks].{k} 非法值: {v!r}（可选 error|warn|off）")

    adr = cfg.get("adr", {})
    if not isinstance(adr, dict):
        errs.append("[adr] 须为表")
    elif set(adr) - {"dir"}:
        errs.append(f"[adr] 未知键: {sorted(set(adr) - {'dir'})}")
    elif "dir" in adr and (not isinstance(adr["dir"], str) or not adr["dir"].strip()):
        errs.append("[adr].dir 须为非空字符串")
    return errs


# ---------------------------------------------------------------- matching

def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _matches(rel: str, patterns: list[str]) -> bool:
    for pat in patterns:
        cands = [pat]
        if pat.startswith("**/"):
            cands.append(pat[3:])
        if any(fnmatch.fnmatchcase(rel, c) for c in cands):
            return True
    return False


def find_unit(rel: str, layers: dict, modules: dict | None) -> str | None:
    """返回所属 unit 名：优先 modules（若给定），否则 layers。"""
    if modules:
        for name, spec in modules.items():
            if _matches(rel, spec.get("paths", [])):
                return f"module:{name}"
    for name, pats in layers.items():
        if _matches(rel, pats):
            return f"layer:{name}"
    return None


# ---------------------------------------------------------------- imports

class ImportRec:
    __slots__ = ("raw", "line", "target")

    def __init__(self, raw: str, line: int, target: Path | None):
        self.raw = raw
        self.line = line
        self.target = target


def _resolve_module(name: str, root: Path) -> Path | None:
    if not name:
        return None
    parts = name.split(".")
    for base in (root, root / "src"):
        p = base.joinpath(*parts)
        for cand in (p.with_suffix(".py") if p.suffix != ".py" else p, p / "__init__.py"):
            if cand.is_file():
                return cand.resolve()
    return None


def _resolve_rel(file: Path, level: int, module: str | None, root: Path) -> Path | None:
    base = file.parent
    for _ in range(max(level - 1, 0)):
        base = base.parent
    if module:
        base = base.joinpath(*module.split("."))
    for cand in (base.with_suffix(".py") if base.suffix != ".py" else base, base / "__init__.py"):
        if cand.is_file():
            return cand.resolve()
    return None


def extract_imports(file: Path, root: Path) -> list[ImportRec]:
    try:
        tree = ast.parse(file.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    out: list[ImportRec] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                out.append(ImportRec(a.name, node.lineno, _resolve_module(a.name, root)))
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.level > 0:
                mod = node.module or ""
                raw = "." * node.level + mod
                tgt = _resolve_rel(file, node.level, mod or None, root)
                out.append(ImportRec(raw, node.lineno, tgt))
                if node.module is None:  # from . import x, y
                    for a in node.names:
                        t = _resolve_rel(file, node.level, a.name, root)
                        if t is not None and t != tgt:
                            out.append(ImportRec(f".{a.name}", node.lineno, t))
                else:  # from ..pkg import name（含无 __init__.py 的命名空间包）
                    for a in node.names:
                        t = _resolve_rel(file, node.level, f"{mod}.{a.name}", root)
                        if t is not None and t != tgt:
                            out.append(ImportRec(f"{raw}.{a.name}", node.lineno, t))
            else:
                mod = node.module or ""
                out.append(ImportRec(mod, node.lineno, _resolve_module(mod, root)))
                for a in node.names:
                    t = _resolve_module(f"{mod}.{a.name}" if mod else a.name, root)
                    if t is not None:
                        out.append(ImportRec(f"{mod}.{a.name}", node.lineno, t))
    return out


def _forbidden_hit(import_name: str, patterns: list[str]) -> str | None:
    if not import_name or import_name.startswith("."):
        return None
    for pat in patterns:
        if import_name == pat or import_name.startswith(pat + ".") or fnmatch.fnmatchcase(import_name, pat):
            return pat
    return None


# ---------------------------------------------------------------- cycles

def _tarjan(nodes: list[str], adj: dict[str, set[str]]) -> list[list[str]]:
    index = 0
    indices: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    onstack: set[str] = set()
    sccs: list[list[str]] = []

    def strong(v: str) -> None:
        nonlocal index
        indices[v] = low[v] = index
        index += 1
        stack.append(v)
        onstack.add(v)
        for w in sorted(adj.get(v, ())):
            if w not in indices:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in onstack:
                low[v] = min(low[v], indices[w])
        if low[v] == indices[v]:
            comp = []
            while True:
                w = stack.pop()
                onstack.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                sccs.append(sorted(comp))

    sys.setrecursionlimit(max(10000, len(nodes) * 4 + 100))
    for n in sorted(nodes):
        if n not in indices:
            strong(n)
    return sccs


# ---------------------------------------------------------------- runner

def collect_python_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in root.rglob("*.py"):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        files.append(p)
    return sorted(files)


def run_check(root: Path, cfg: dict) -> list[dict]:
    checks = {"layer_violations": "error", "cycles": "warn", "framework_leaks": "error"}
    checks.update(cfg.get("checks", {}) or {})
    layers = cfg.get("layers", {}) or {}
    module_specs = cfg.get("modules", {}) or {}
    deps = cfg.get("dependencies", {}) or {}
    forb = cfg.get("forbidden", {}) or {}
    have_deps = ("dependencies" in cfg) or bool(layers)

    files = collect_python_files(root)
    rels = {f.resolve(): _rel(f, root) for f in files}
    layers_of = {f.resolve(): (find_unit(rels[f.resolve()], layers, None) or "").removeprefix("layer:") or None
                 for f in files}
    modules_of: dict[Path, str | None] = {}
    for f in files:
        r = rels[f.resolve()]
        hit = None
        for mname, spec in module_specs.items():
            if _matches(r, spec.get("paths", [])):
                hit = mname
                break
        modules_of[f.resolve()] = hit

    findings: list[dict] = []
    seen_keys: set[tuple] = set()

    def add(rule: str, sev: str, f: Path, line: int, msg: str, target: str = "",
            dedupe_extra: str = "") -> None:
        if sev == "off":
            return
        rel = rels.get(f.resolve(), str(f))
        key = (rule, rel, line, dedupe_extra if dedupe_extra else target)
        if key in seen_keys:
            return
        seen_keys.add(key)
        findings.append({"rule": rule, "severity": sev, "file": rel,
                         "line": line, "message": msg, "target": target, "ag": AG_HINT.get(rule, "")})

    imp_cache: dict[Path, list[ImportRec]] = {}
    for f in files:
        imps = extract_imports(f, root)
        imp_cache[f.resolve()] = imps
        src_layer = layers_of[f.resolve()]
        src_mod = modules_of.get(f.resolve())

        for rec in imps:
            # framework leaks（对层）
            if src_layer and src_layer in forb:
                pat = _forbidden_hit(rec.raw, forb[src_layer])
                if pat:
                    add("framework_leaks", checks["framework_leaks"], f, rec.line,
                        f"{src_layer} 禁止 import `{rec.raw}`（命中模式 `{pat}`）", rec.raw,
                        dedupe_extra=f"pat:{pat}")

            if rec.target is None:
                continue
            tgt = rec.target
            tgt_rel = rels.get(tgt.resolve())
            if tgt_rel is None:  # 目标不在项目内
                continue
            tgt_layer = layers_of.get(tgt.resolve())
            # layer violations
            if have_deps and src_layer and tgt_layer and src_layer != tgt_layer:
                allowed = deps.get(src_layer, [])
                if tgt_layer not in allowed:
                    add("layer_violations", checks["layer_violations"], f, rec.line,
                        f"{src_layer} → {tgt_layer}（`{rec.raw}` → {tgt_rel}）；允许: {allowed or []}",
                        tgt_rel, dedupe_extra=f"layer:{tgt_layer}")
            # module boundary: [modules.<name>].allowed（未列即违规）
            if src_mod and src_mod in module_specs and "allowed" in module_specs[src_mod]:
                tgt_mod = modules_of.get(tgt.resolve())
                if tgt_mod and tgt_mod != src_mod:
                    allowed_mods = module_specs[src_mod].get("allowed", [])
                    if tgt_mod not in allowed_mods:
                        add("layer_violations", checks["layer_violations"], f, rec.line,
                            f"模块 {src_mod} → {tgt_mod}（`{rec.raw}` → {tgt_rel}）；允许: {allowed_mods}",
                            tgt_rel, dedupe_extra=f"module:{tgt_mod}")

    # cycles：有 [modules] 按 modules；否则按文件级（含同层内环，如 commands 内循环）
    if checks["cycles"] != "off":
        def _unit(p: Path) -> str | None:
            if module_specs:
                return modules_of.get(p.resolve())
            return rels.get(p.resolve())

        adj: dict[str, set[str]] = {}
        for f in files:
            su = _unit(f)
            if not su:
                continue
            for rec in imp_cache[f.resolve()]:
                if rec.target is None or rec.target.resolve() not in rels:
                    continue
                tu = _unit(rec.target)
                if tu and tu != su:
                    adj.setdefault(su, set()).add(tu)
        for comp in _tarjan(list(adj), adj):
            cyc = " ↔ ".join(comp)
            f = next((x for x in files if _unit(x) in comp), None)
            add("cycles", checks["cycles"], f or root, 0, f"依赖环（{cyc}）", cyc)

    order = {"error": 0, "warn": 1, "off": 2}
    findings.sort(key=lambda x: (order.get(x["severity"], 9), x["file"], x["line"], x["rule"]))
    return findings


def _print_text(findings: list[dict]) -> None:
    for f in findings:
        tag = f["severity"].upper()
        loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
        print(f"[{tag}] {f['rule']} ({f['ag']}) {loc} — {f['message']}")
    if not findings:
        print("OK: 未发现违规")
    else:
        n_err = sum(1 for x in findings if x["severity"] == "error")
        n_warn = sum(1 for x in findings if x["severity"] == "warn")
        print(f"共 {len(findings)} 条（error {n_err} / warn {n_warn}）")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="architecture-guide 可选架构检测器（stdlib-only）")
    sub = ap.add_subparsers(dest="cmd")
    p_check = sub.add_parser("check", help="按 .architecture-guide.toml 检查 Python 项目")
    p_check.add_argument("--root", default=".", help="项目根（默认 cwd）")
    p_check.add_argument("--config", default=None, help="配置文件（默认 <root>/.architecture-guide.toml）")
    p_check.add_argument("--json", action="store_true", help="输出 JSON")
    p_val = sub.add_parser("validate-config", help="校验配置文件结构")
    p_val.add_argument("--config", default=".architecture-guide.toml")
    p_val.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd not in ("check", "validate-config"):
        ap.print_help()
        return 2

    if args.cmd == "validate-config":
        cfg_path = Path(args.config)
    else:
        root = Path(args.root).resolve()
        cfg_path = Path(args.config) if args.config else root / ".architecture-guide.toml"

    try:
        cfg = load_config(cfg_path)
    except ConfigError as e:
        print(f"CONFIG ERROR: {e}", file=sys.stderr)
        return 2
    errs = validate_config(cfg)
    if errs:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "config_errors": errs}, ensure_ascii=False, indent=2))
        else:
            print("CONFIG ERROR:", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
        return 2
    if args.cmd == "validate-config":
        if getattr(args, "json", False):
            print(json.dumps({"ok": True, "config": str(cfg_path)}, ensure_ascii=False))
        else:
            print(f"OK: 配置有效（{cfg_path}）")
        return 0

    findings = run_check(root, cfg)
    if getattr(args, "json", False):
        print(json.dumps({"ok": not any(x["severity"] == "error" for x in findings),
                          "findings": findings}, ensure_ascii=False, indent=2))
    else:
        _print_text(findings)
    return 1 if any(x["severity"] == "error" for x in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())

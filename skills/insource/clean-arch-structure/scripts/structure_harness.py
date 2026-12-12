#!/usr/bin/env python3
"""
Clean Architecture Structure (V2 - Part 3 of 6) - Zero-Dependency Screaming Architecture,
Component Cohesion/Coupling Metrics (REP/CCP/CRP + ADP/SDP/SAP + I/A/D), Plugin Immunity
& Component Encapsulation Harness.

Subcommands:
  map      Living Component, Encapsulation & Cohesion Map (<80 lines):
             - Screaming Score (domain capabilities vs. technical layer buckets)
             - Components, Public Facades & Dowalil Visibility Ratios
             - Coarse-Grained Component Dependency Graph
             - Single-Consumer Shared Warnings (CRP)
  metrics  Robert C. Martin Part IV Component Coupling & Main Sequence Metrics:
             - Fan-in (Ca), Fan-out (Ce), Instability I = Ce / (Ca + Ce)
             - Polyglot Abstractness A = Na / Nc (TS/Python/Go/Rust/Java/C#)
             - Distance from Main Sequence D = |A + I - 1| + Mean & StdDev
             - Zone Classification (Main Sequence / Zone of Pain / Zone of Uselessness)
             - SDP Edge Audit (flags edges where I(src) < I(dst))
  check    Enforce 12 deterministic rules with actionable remediation guidance:
             1.  no-tech-bucket-screaming-violation   (Ch. 21)
             2.  no-rogue-dumping-ground              (Ch. 13 CRP)
             3.  no-deep-cross-component-import       (Ch. 34 Encapsulation)
             4.  no-wildcard-barrel-reexport          (Anti-Barrel Poisoning)
             5.  no-intra-component-barrel-import     (No self-importing own facade)
             6.  no-peripherique-bypass               (Ch. 34 Web -> DB bypass)
             7.  no-plugin-inversion-leak             (Ch. 17 Core -> Plugin leak)
             8.  no-over-exported-component-surface   (Ch. 34 Organization != Encapsulation)
             9.  no-cross-component-cycles            (Ch. 14 ADP)
             10. no-sdp-instability-inversion         (Ch. 14 SDP: stable -> unstable)
             11. no-zone-of-uselessness               (Ch. 14 SAP: dead speculative abstractions)
             12. no-volatile-zone-of-pain             (Ch. 14 SAP: rigid concrete hub outside leaf kernel)

Supports TypeScript/JavaScript, Python (full stdlib AST), Go, Rust, C#, and Java.

Exit codes:
  0 = Clean (0 active violations)
  1 = Violations found
  2 = Configuration / usage error
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

DEFAULT_IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "out",
    "coverage",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "target",
    "bin",
    "obj",
    "tests",
    "test",
    "__tests__",
    "test-support",
    "test_support",
    "evals",
}

DEFAULT_STRUCTURE_CONFIG: Dict = {
    "schema": "structure-contract.v1",
    "source_roots": ["src", "app", "internal", "packages", "modules"],
    "shared_dirs": ["shared", "kernel", "shared-kernel"],
    "non_volatile_components": ["shared", "kernel", "shared-kernel"],
    "plugin_dirs": ["plugins", "extensions", "integrations", "delivery", "cli"],
    "composition_dirs": ["main", "bootstrap", "cmd", "composition"],
    "delivery_dirs": ["web", "http", "routes", "api", "controllers", "actions", "delivery", "pages"],
    "persistence_dirs": ["db", "database", "persistence", "prisma", "drizzle", "repositories", "sql", "storage"],
    "tech_bucket_dirs": [
        "controllers", "models", "views", "services", "repositories",
        "dtos", "handlers", "managers", "entities", "presenters",
    ],
    "dumping_ground_dirs": ["utils", "util", "helpers", "helper", "misc", "common"],
    "public_facade_names": [
        "public.ts", "public.tsx", "public.js", "api.ts", "api.tsx", "api.js",
        "index.ts", "index.tsx", "index.js",
        "api.py", "public.py", "__init__.py",
        "lib.rs", "mod.rs",
    ],
    "max_unencapsulated_export_ratio": 0.70,
    "min_files_for_encapsulation_check": 4,
    "sdp_tolerance": 0.15,
    "zone_of_uselessness_min_abstractness": 0.75,
    "zone_of_uselessness_min_instability": 0.75,
    "zone_of_pain_max_abstractness": 0.15,
    "zone_of_pain_max_instability": 0.20,
    "zone_of_pain_min_fan_in": 2,
    "checks": {
        "no_tech_bucket_screaming_violation": True,
        "no_rogue_dumping_ground": True,
        "no_deep_cross_component_import": True,
        "no_wildcard_barrel_reexport": True,
        "no_intra_component_barrel_import": True,
        "no_peripherique_bypass": True,
        "no_plugin_inversion_leak": True,
        "no_over_exported_component_surface": True,
        "no_cross_component_cycles": True,
        "no_sdp_instability_inversion": True,
        "no_zone_of_uselessness": True,
        "no_volatile_zone_of_pain": True,
    },
    "ignore_dirs": sorted(DEFAULT_IGNORE_DIRS),
    "ignore_rules": [],
}

SUPPORTED_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".cs", ".java"}

TS_IMPORT_PATTERNS = [
    re.compile(r"""^\s*import\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""^\s*export\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)"""),
    re.compile(r"""\bimport\(\s*['"]([^'"]+)['"]\s*\)"""),
]

TS_WILDCARD_EXPORT_RE = re.compile(r"""^\s*export\s+\*\s+(?:as\s+\w+\s+)?from\s+['"]([^'"]+)['"]""", re.MULTILINE)
LEAKY_FACADE_TARGET_RE = re.compile(r"(?:repoimpl|repositoryimpl|postgres|prisma|drizzle|sqlalchemy|schema|tables|controller|route)", re.IGNORECASE)


@dataclass(frozen=True)
class ImportRef:
    raw: str
    line: int
    is_relative: bool


@dataclass(frozen=True)
class Violation:
    rule: str
    file: str
    line: int
    target: str
    message: str
    guidance: str

    def fingerprint(self) -> str:
        return f"{self.rule}|{self.file}|{self.target}"


@dataclass(frozen=True)
class ComponentMetrics:
    name: str
    file_count: int
    fan_in: int
    fan_out: int
    instability: float
    na: int
    nc: int
    abstractness: float
    distance: float
    zone: str
    is_non_volatile: bool
    has_facade: bool
    visibility_ratio: float


def normalize_posix(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def line_number_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def strip_c_like_comments(text: str) -> str:
    def repl(match: re.Match) -> str:
        return "".join("\n" if ch == "\n" else " " for ch in match.group(0))
    text = re.sub(r"/\*[\s\S]*?\*/", repl, text)
    text = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)
    return text


def scan_repo_files(root: Path, ignore_dirs: Set[str]) -> Dict[str, Path]:
    all_files: Dict[str, Path] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() in SUPPORTED_EXTS:
                all_files[normalize_posix(p, root)] = p
    return all_files


def load_config(root: Path, config_path: Optional[Path]) -> Dict:
    cfg = json.loads(json.dumps(DEFAULT_STRUCTURE_CONFIG))
    candidates = [config_path] if config_path else [root / "structure-contract.json", root / "arch-contract.json"]
    for cand in candidates:
        if cand and cand.exists():
            data = json.loads(cand.read_text(encoding="utf-8"))
            if "structure_contract" in data and isinstance(data["structure_contract"], dict):
                data = data["structure_contract"]
            for k in (
                "source_roots", "shared_dirs", "non_volatile_components", "plugin_dirs",
                "composition_dirs", "delivery_dirs", "persistence_dirs", "tech_bucket_dirs",
                "dumping_ground_dirs", "public_facade_names",
                "max_unencapsulated_export_ratio", "min_files_for_encapsulation_check",
                "sdp_tolerance", "zone_of_uselessness_min_abstractness", "zone_of_uselessness_min_instability",
                "zone_of_pain_max_abstractness", "zone_of_pain_max_instability", "zone_of_pain_min_fan_in",
                "ignore_dirs", "ignore_rules",
            ):
                if k in data:
                    cfg[k] = data[k]
            if "checks" in data and isinstance(data["checks"], dict):
                for ck, cv in data["checks"].items():
                    if ck in cfg["checks"]:
                        cfg["checks"][ck] = cv
            break
    return cfg


def get_git_changed_files(root: Path) -> Optional[Set[str]]:
    try:
        r1 = subprocess.run(["git", "diff", "--name-only", "HEAD"], cwd=str(root), capture_output=True, text=True, check=False)
        r2 = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=str(root), capture_output=True, text=True, check=False)
        if r1.returncode != 0:
            return None
        return {l.strip().replace("\\", "/") for l in (r1.stdout + "\n" + r2.stdout).splitlines() if l.strip()}
    except OSError:
        return None


def extract_imports(path: Path) -> List[ImportRef]:
    ext = path.suffix.lower()
    raw_text = path.read_text(encoding="utf-8", errors="ignore")
    refs: List[ImportRef] = []

    if ext == ".py":
        try:
            tree = ast.parse(raw_text, filename=str(path))
        except SyntaxError:
            return refs
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    refs.append(ImportRef(raw=a.name, line=node.lineno, is_relative=False))
            elif isinstance(node, ast.ImportFrom):
                dots = "." * (node.level or 0)
                mod = node.module or ""
                if mod:
                    refs.append(ImportRef(raw=f"{dots}{mod}", line=node.lineno, is_relative=(node.level or 0) > 0))
                elif (node.level or 0) > 0:
                    for a in node.names:
                        if a.name != "*":
                            refs.append(ImportRef(raw=f"{dots}{a.name}", line=node.lineno, is_relative=True))
        return refs

    text = strip_c_like_comments(raw_text)
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        seen: Set[Tuple[int, str]] = set()
        for pat in TS_IMPORT_PATTERNS:
            for m in pat.finditer(text):
                spec = m.group(1).strip()
                line = line_number_at(text, m.start())
                if (line, spec) not in seen:
                    seen.add((line, spec))
                    refs.append(ImportRef(raw=spec, line=line, is_relative=spec.startswith(".")))
    elif ext == ".go":
        for m in re.finditer(r"""^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)" """, text, re.MULTILINE | re.VERBOSE):
            refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, m.start()), is_relative=False))
        for block in re.finditer(r"""\bimport\s*\(([\s\S]*?)\)""", text):
            bs = block.start(1)
            for m in re.finditer(r"""(?:[A-Za-z0-9_.]+\s+)?"([^"]+)" """, block.group(1), re.VERBOSE):
                refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, bs + m.start()), is_relative=False))
    elif ext in {".cs", ".java"}:
        for m in re.finditer(r"^\s*(?:using|import)\s+(?:static\s+)?([A-Za-z0-9_.]+)\s*;", text, re.MULTILINE):
            refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, m.start()), is_relative=False))
    elif ext == ".rs":
        for m in re.finditer(r"^\s*use\s+([A-Za-z0-9_:]+)", text, re.MULTILINE):
            refs.append(ImportRef(raw=m.group(1).replace("::", "/"), line=line_number_at(text, m.start()), is_relative=m.group(1).startswith(("self::", "super::"))))
    return refs


def build_py_module_index(all_files: Dict[str, Path]) -> Dict[str, str]:
    idx: Dict[str, str] = {}
    for rel, p in all_files.items():
        if p.suffix.lower() == ".py":
            mod = rel[:-3].replace("/", ".")
            if mod.endswith(".__init__"):
                mod = mod[: -len(".__init__")]
            idx[mod] = rel
            for prefix in ("src.", "app."):
                if mod.startswith(prefix):
                    idx[mod[len(prefix):]] = rel
    return idx


def resolve_internal_target(
    src_path: Path,
    imp: ImportRef,
    root: Path,
    all_files: Dict[str, Path],
    py_index: Dict[str, str],
) -> Optional[str]:
    ext = src_path.suffix.lower()

    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        spec = imp.raw
        candidates: List[Path] = []
        if spec.startswith("."):
            candidates.append((src_path.parent / spec).resolve())
        elif spec.startswith("@/") or spec.startswith("~/"):
            stripped = spec[2:]
            candidates.append((root / stripped).resolve())
            candidates.append((root / "src" / stripped).resolve())
        elif spec.startswith(("src/", "app/", "modules/", "packages/")):
            candidates.append((root / spec).resolve())
        else:
            return None

        for base in candidates:
            probe_bases = [base]
            if base.suffix in {".js", ".mjs", ".cjs"}:
                probe_bases.append(base.with_suffix(""))
            for pb in probe_bases:
                for suffix in ["", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]:
                    p = Path(str(pb) + suffix)
                    try:
                        rel = normalize_posix(p, root)
                    except ValueError:
                        continue
                    if rel in all_files:
                        return rel
                for idx in ["index.ts", "index.tsx", "index.js", "index.jsx"]:
                    p = pb / idx
                    try:
                        rel = normalize_posix(p, root)
                    except ValueError:
                        continue
                    if rel in all_files:
                        return rel
        return None

    if ext == ".py":
        if imp.is_relative:
            dots = len(imp.raw) - len(imp.raw.lstrip("."))
            mod = imp.raw.lstrip(".")
            base_dir = src_path.parent
            for _ in range(max(dots - 1, 0)):
                base_dir = base_dir.parent
            target_base = base_dir / Path(*mod.split(".")) if mod else base_dir
            for probe in [target_base.with_suffix(".py"), target_base / "__init__.py"]:
                try:
                    rel = normalize_posix(probe.resolve(), root)
                except ValueError:
                    continue
                if rel in all_files:
                    return rel
            return None
        mod = imp.raw
        if mod in py_index:
            return py_index[mod]
        parts = mod.split(".")
        while len(parts) > 1:
            parts.pop()
            prefix = ".".join(parts)
            if prefix in py_index:
                return py_index[prefix]
        return None

    norm_imp = imp.raw.replace(".", "/").lower()
    for rel in all_files:
        rel_no_ext = str(Path(rel).with_suffix("")).lower()
        if norm_imp.endswith(rel_no_ext) or rel_no_ext.endswith(norm_imp):
            return rel
    return None


def parse_component_info(rel: str, cfg: Dict) -> Tuple[Optional[str], Optional[str], Tuple[str, ...]]:
    parts = Path(rel).parts
    if len(parts) < 2:
        return None, None, parts
    source_roots = {s.lower() for s in cfg["source_roots"]}
    if parts[0].lower() in source_roots:
        if len(parts) < 3:
            return parts[0], None, parts[1:]
        return parts[0], parts[1], parts[2:]
    return None, parts[0], parts[1:]


def is_public_facade_file(rel_parts: Tuple[str, ...], cfg: Dict) -> bool:
    if len(rel_parts) != 1:
        return False
    fname = rel_parts[0].lower()
    facade_names = {f.lower() for f in cfg["public_facade_names"]}
    if fname in facade_names:
        return True
    if fname.endswith(".go") and not fname.endswith("_test.go"):
        return True
    return False


def file_is_publicly_exported(path: Path) -> bool:
    ext = path.suffix.lower()
    txt = path.read_text(encoding="utf-8", errors="ignore")
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        return bool(re.search(r"^\s*export\s+(?:default\s+)?(?:abstract\s+)?(?:class|function|const|let|interface|type|enum)\b", strip_c_like_comments(txt), re.MULTILINE))
    if ext in {".java", ".cs"}:
        return bool(re.search(r"^\s*public\s+(?:final\s+|abstract\s+|sealed\s+|static\s+|record\s+)?(?:class|interface|enum|struct|record)\b", strip_c_like_comments(txt), re.MULTILINE))
    if ext == ".rs":
        return bool(re.search(r"^\s*pub\s+(?:fn|struct|enum|trait|type)\b", strip_c_like_comments(txt), re.MULTILINE))
    if ext == ".go":
        return bool(re.search(r"^\s*(?:func|type)\s+[A-Z]", strip_c_like_comments(txt), re.MULTILINE))
    if ext == ".py":
        return not path.name.startswith("_")
    return False


def count_abstract_and_total_types(path: Path) -> Tuple[int, int]:
    """
    Polyglot calibration of Robert C. Martin's Na (abstract contracts) and Nc (total types/units).
    Returns (Na, Nc).
    """
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="ignore")
    na = 0
    nc = 0

    if ext == ".py":
        try:
            tree = ast.parse(raw, filename=str(path))
        except SyntaxError:
            return 0, 0
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                nc += 1
                base_names = []
                for b in node.bases:
                    if isinstance(b, ast.Name):
                        base_names.append(b.id)
                    elif isinstance(b, ast.Attribute):
                        base_names.append(b.attr)
                has_abstract_method = any(
                    isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and any(
                        (isinstance(d, ast.Name) and d.id == "abstractmethod")
                        or (isinstance(d, ast.Attribute) and d.attr == "abstractmethod")
                        for d in item.decorator_list
                    )
                    for item in node.body
                )
                if any(bn in {"Protocol", "ABC"} for bn in base_names) or has_abstract_method:
                    na += 1
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                nc += 1
        return na, nc

    text = strip_c_like_comments(raw)
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        # Abstract: interface, abstract class, exported type alias (domain/contract types)
        n_iface = len(re.findall(r"^\s*(?:export\s+)?interface\s+\w+", text, re.MULTILINE))
        n_abs_cls = len(re.findall(r"^\s*(?:export\s+)?abstract\s+class\s+\w+", text, re.MULTILINE))
        n_type = len(re.findall(r"^\s*(?:export\s+)?type\s+[A-Z]\w*\s*=", text, re.MULTILINE))
        # Concrete: non-abstract class, top-level exported function or arrow const
        n_cls = len(re.findall(r"^\s*(?:export\s+(?:default\s+)?)?class\s+\w+", text, re.MULTILINE))
        n_fn = len(re.findall(r"^\s*export\s+(?:default\s+)?(?:async\s+)?function\s+\w+", text, re.MULTILINE))
        n_const_fn = len(re.findall(r"^\s*export\s+const\s+\w+\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z0-9_]+)\s*=>", text, re.MULTILINE))
        na = n_iface + n_abs_cls + n_type
        nc = na + n_cls + n_fn + n_const_fn
        return na, nc

    if ext == ".go":
        n_iface = len(re.findall(r"^\s*type\s+\w+\s+interface\b", text, re.MULTILINE))
        n_struct = len(re.findall(r"^\s*type\s+\w+\s+struct\b", text, re.MULTILINE))
        n_fn = len(re.findall(r"^\s*func\s+[A-Z]\w*\s*\(", text, re.MULTILINE))
        na = n_iface
        nc = n_iface + n_struct + n_fn
        return na, nc

    if ext == ".rs":
        n_trait = len(re.findall(r"^\s*(?:pub(?:\([^)]*\))?\s+)?trait\s+\w+", text, re.MULTILINE))
        n_conc = len(re.findall(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum)\s+\w+", text, re.MULTILINE))
        na = n_trait
        nc = n_trait + n_conc
        return na, nc

    if ext in {".java", ".cs"}:
        n_iface = len(re.findall(r"\binterface\s+\w+", text))
        n_abs = len(re.findall(r"\babstract\s+class\s+\w+", text))
        n_all_cls = len(re.findall(r"\b(?:class|record|struct)\s+\w+", text))
        na = n_iface + n_abs
        nc = n_iface + n_all_cls
        return na, nc

    return 0, 0


def find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    visited: Set[str] = set()
    stack: List[str] = []
    in_stack: Set[str] = set()
    cycles: List[List[str]] = []
    seen_canonical: Set[Tuple[str, ...]] = set()

    def dfs(node: str) -> None:
        visited.add(node)
        stack.append(node)
        in_stack.add(node)
        for nxt in sorted(graph.get(node, ())):
            if nxt not in visited:
                dfs(nxt)
            elif nxt in in_stack:
                idx = stack.index(nxt)
                cyc = stack[idx:]
                min_i = min(range(len(cyc)), key=lambda i: cyc[i])
                canon = tuple(cyc[min_i:] + cyc[:min_i])
                if canon not in seen_canonical:
                    seen_canonical.add(canon)
                    cycles.append(list(canon) + [canon[0]])
        stack.pop()
        in_stack.remove(node)

    for node in sorted(graph.keys()):
        if node not in visited:
            dfs(node)
    return cycles


def compute_component_metrics(
    root: Path,
    cfg: Dict,
    all_files: Dict[str, Path],
    py_index: Dict[str, str],
) -> Tuple[Dict[str, ComponentMetrics], Dict[str, Set[str]], Dict[Tuple[str, str], str]]:
    """
    Computes Robert C. Martin's Part IV Component Coupling & Main Sequence metrics (Ca, Ce, I, Na, Nc, A, D)
    plus Herbert Dowalil's visibility ratio for every top-level component.
    """
    comp_roots = {d.lower() for d in cfg["composition_dirs"]}
    non_volatile = {d.lower() for d in cfg.get("non_volatile_components", cfg["shared_dirs"])}

    comp_entries: Dict[str, List[Tuple[str, Path, Tuple[str, ...]]]] = defaultdict(list)
    for rel, path in sorted(all_files.items()):
        _, mod, inner = parse_component_info(rel, cfg)
        if mod:
            comp_entries[mod].append((rel, path, inner))

    # Track file-level cross-component edges (excluding composition root `main` from fan-in/fan-out distortion?
    # Note: Uncle Bob's Ch. 14 Fig. 14.1 includes Main at the top with Fan-in=0, I=1. Counting external files depending
    # on a component gives accurate Ca/Ce; we exclude `main` only from SDP/SAP violation checks!)
    incoming_files: Dict[str, Set[str]] = defaultdict(set)
    outgoing_files: Dict[str, Set[str]] = defaultdict(set)
    comp_graph: Dict[str, Set[str]] = defaultdict(set)
    comp_first_edge_file: Dict[Tuple[str, str], str] = {}

    for rel, path in sorted(all_files.items()):
        _, src_mod, _ = parse_component_info(rel, cfg)
        if not src_mod:
            continue
        for imp in extract_imports(path):
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)
            if not tgt or tgt == rel:
                continue
            _, dst_mod, _ = parse_component_info(tgt, cfg)
            if dst_mod and dst_mod != src_mod:
                outgoing_files[src_mod].add(rel)
                incoming_files[dst_mod].add(rel)
                if src_mod.lower() not in comp_roots:
                    comp_graph[src_mod].add(dst_mod)
                    comp_first_edge_file.setdefault((src_mod, dst_mod), rel)

    z_useless_a = cfg.get("zone_of_uselessness_min_abstractness", 0.75)
    z_useless_i = cfg.get("zone_of_uselessness_min_instability", 0.75)
    z_pain_a = cfg.get("zone_of_pain_max_abstractness", 0.15)
    z_pain_i = cfg.get("zone_of_pain_max_instability", 0.20)
    z_pain_ca = cfg.get("zone_of_pain_min_fan_in", 2)

    metrics_map: Dict[str, ComponentMetrics] = {}
    for mod, entries in sorted(comp_entries.items()):
        ca = len(incoming_files[mod])
        ce = len(outgoing_files[mod])
        total_na = 0
        total_nc = 0
        exported_files = 0
        has_facade = False

        for rel, path, inner in entries:
            if is_public_facade_file(inner, cfg):
                has_facade = True
            if file_is_publicly_exported(path):
                exported_files += 1
            na_f, nc_f = count_abstract_and_total_types(path)
            total_na += na_f
            total_nc += nc_f

        abstractness = (total_na / total_nc) if total_nc > 0 else 0.0
        if ca + ce > 0:
            instability = ce / (ca + ce)
        else:
            # Isolated component with 0 dependents: treat as unstable (I=1.0) so dead abstract orphans are visible!
            instability = 1.0

        distance = abs(abstractness + instability - 1.0)
        is_nv = mod.lower() in non_volatile

        if is_nv and instability <= z_pain_i and abstractness <= z_pain_a:
            zone = "Non-Volatile Leaf (safe)"
        elif total_nc >= 2 and abstractness >= z_useless_a and instability >= z_useless_i and ca == 0:
            zone = "Zone of Uselessness"
        elif total_nc >= 2 and ca >= z_pain_ca and instability <= z_pain_i and abstractness <= z_pain_a:
            zone = "Zone of Pain"
        elif distance <= 0.35:
            zone = "Main Sequence"
        else:
            zone = "Drift Watch"

        vis_ratio = (1.0 / len(entries)) if has_facade else (exported_files / len(entries))

        metrics_map[mod] = ComponentMetrics(
            name=mod,
            file_count=len(entries),
            fan_in=ca,
            fan_out=ce,
            instability=round(instability, 3),
            na=total_na,
            nc=total_nc,
            abstractness=round(abstractness, 3),
            distance=round(distance, 3),
            zone=zone,
            is_non_volatile=is_nv,
            has_facade=has_facade,
            visibility_ratio=round(vis_ratio, 3),
        )

    return metrics_map, comp_graph, comp_first_edge_file


# ==============================================================================
# SUBCOMMAND: map (Living Component & Encapsulation Map)
# ==============================================================================
def cmd_map(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    metrics_map, comp_graph, _ = compute_component_metrics(root, cfg, all_files, py_index)

    tech_buckets = {d.lower() for d in cfg["tech_bucket_dirs"]}
    dumping_dirs = {d.lower() for d in cfg["dumping_ground_dirs"]}
    shared_dirs = {d.lower() for d in cfg["shared_dirs"]}
    plugin_dirs = {d.lower() for d in cfg["plugin_dirs"]}
    comp_roots = {d.lower() for d in cfg["composition_dirs"]}

    top_modules: Dict[str, List[Tuple[str, Tuple[str, ...]]]] = defaultdict(list)
    for rel in sorted(all_files):
        _, mod, inner = parse_component_info(rel, cfg)
        if mod:
            top_modules[mod].append((rel, inner))

    domain_components: List[str] = []
    tech_modules_found: List[str] = []
    dumping_found: List[str] = []

    for mod in sorted(top_modules):
        low = mod.lower()
        if low in dumping_dirs:
            dumping_found.append(mod)
        elif low in tech_buckets:
            tech_modules_found.append(mod)
        elif low not in shared_dirs and low not in plugin_dirs and low not in comp_roots:
            domain_components.append(mod)

    denom = len(domain_components) + len(tech_modules_found) + len(dumping_found)
    screaming_score = (len(domain_components) / denom) if denom else 1.0

    # CRP Single-Consumer Shared detection
    shared_consumers: Dict[str, Set[str]] = defaultdict(set)
    for rel, path in sorted(all_files.items()):
        _, src_mod, _ = parse_component_info(rel, cfg)
        if not src_mod:
            continue
        for imp in extract_imports(path):
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)
            if not tgt or tgt == rel:
                continue
            _, dst_mod, _ = parse_component_info(tgt, cfg)
            if dst_mod and dst_mod != src_mod and dst_mod.lower() in shared_dirs:
                shared_consumers[tgt].add(src_mod)

    single_consumer_shared: List[Tuple[str, List[str]]] = []
    for rel in sorted(all_files):
        _, mod, _ = parse_component_info(rel, cfg)
        if mod and mod.lower() in shared_dirs:
            consumers = sorted(shared_consumers.get(rel, set()))
            if len(consumers) <= 1:
                single_consumer_shared.append((rel, consumers))

    lines: List[str] = [
        "# Living Component, Encapsulation & Cohesion Map (V2)",
        f"Root: {root.name} | Files: {len(all_files)} | Screaming Score: {screaming_score:.0%} ({len(domain_components)} domain / {len(tech_modules_found) + len(dumping_found)} tech+utils)",
        "",
        "## Business Components, Facades & Part IV Snapshot (I / A / D)",
    ]
    if domain_components:
        for comp in domain_components[:16]:
            entries = top_modules[comp]
            facades = [rel for rel, inner in entries if is_public_facade_file(inner, cfg)]
            facade_str = facades[0] if facades else "(NO narrow facade!)"
            cm = metrics_map[comp]
            lines.append(
                f"- {comp} ({cm.file_count}f | Vis={cm.visibility_ratio:.0%}) | I={cm.instability:.2f} A={cm.abstractness:.2f} D={cm.distance:.2f} [{cm.zone}] | Facade: {facade_str}"
            )
    else:
        lines.append("- (no domain components detected)")

    lines.append("")
    lines.append("## Component Dependency Graph (Excluding Main)")
    if comp_graph:
        for src in sorted(comp_graph)[:14]:
            lines.append(f"- {src} -> {', '.join(sorted(comp_graph[src]))}")
    else:
        lines.append("- (0 cross-component edges)")

    lines.append("")
    lines.append("## Structural & Cohesion Signals")
    if tech_modules_found:
        lines.append(f"- WARNING (Ch. 21 Screaming): Tech-layer top folders: {', '.join(tech_modules_found)}")
    if dumping_found:
        lines.append(f"- WARNING (Ch. 13 CRP Dumping Ground): Catch-all folders: {', '.join(dumping_found)}")
    if single_consumer_shared:
        preview = ", ".join(f"{r} (consumers={len(c)})" for r, c in single_consumer_shared[:5])
        lines.append(f"- WARNING (Ch. 13 CRP Single-Consumer Shared): Pull back into owner: {preview}")
    if not tech_modules_found and not dumping_found and not single_consumer_shared:
        lines.append("- OK: Layout screams business capabilities with clean CRP/CCP component ownership.")

    print("\n".join(lines[:80]))
    return 0


# ==============================================================================
# SUBCOMMAND: metrics (Robert C. Martin Part IV Component Metrics Report)
# ==============================================================================
def cmd_metrics(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    metrics_map, comp_graph, _ = compute_component_metrics(root, cfg, all_files, py_index)

    comp_roots = {d.lower() for d in cfg["composition_dirs"]}
    sdp_tol = cfg.get("sdp_tolerance", 0.15)
    sdp_violations: List[Dict] = []

    for src, dsts in sorted(comp_graph.items()):
        if src.lower() in comp_roots or src not in metrics_map:
            continue
        for dst in sorted(dsts):
            if dst.lower() in comp_roots or dst not in metrics_map:
                continue
            i_src = metrics_map[src].instability
            i_dst = metrics_map[dst].instability
            if i_dst - i_src > sdp_tol:
                sdp_violations.append({"from": src, "to": dst, "I_from": i_src, "I_to": i_dst})

    d_vals = [m.distance for m in metrics_map.values() if not m.is_non_volatile and m.name.lower() not in comp_roots]
    mean_d = sum(d_vals) / len(d_vals) if d_vals else 0.0
    std_d = math.sqrt(sum((x - mean_d) ** 2 for x in d_vals) / len(d_vals)) if d_vals else 0.0

    if args.as_json:
        print(
            json.dumps(
                {
                    "root": str(root),
                    "component_count": len(metrics_map),
                    "mean_distance": round(mean_d, 3),
                    "stddev_distance": round(std_d, 3),
                    "components": [m.__dict__ for m in metrics_map.values()],
                    "sdp_inversions": sdp_violations,
                },
                indent=2,
            )
        )
        return 0

    print("# Robert C. Martin Part IV Component Metrics (SDP / SAP / Main Sequence)")
    print(f"Root: {root.name} | Components: {len(metrics_map)} | Mean D: {mean_d:.3f} (StdDev: {std_d:.3f})\n")
    print(f"{'Component':<22} {'Ca':>4} {'Ce':>4} {'I':>6} {'Na/Nc':>7} {'A':>6} {'D':>6} {'Vis':>6}  Zone")
    print("-" * 88)
    for m in metrics_map.values():
        nan = f"{m.na}/{m.nc}"
        print(
            f"{m.name:<22} {m.fan_in:>4} {m.fan_out:>4} {m.instability:>6.2f} {nan:>7} "
            f"{m.abstractness:>6.2f} {m.distance:>6.2f} {m.visibility_ratio:>5.0%}  {m.zone}"
        )

    print("\n## SDP Edge Audit (Require I(from) >= I(to))")
    if not sdp_violations:
        print("- PASS: All cross-component edges flow in the direction of stability.")
    else:
        for sv in sdp_violations:
            print(f"- VIOLATION: {sv['from']} (I={sv['I_from']:.2f}) -> {sv['to']} (I={sv['I_to']:.2f}) [stable depends on unstable!]")
    return 0


# ==============================================================================
# SUBCOMMAND: check (12 Deterministic Structure, Encapsulation & Part IV Rules)
# ==============================================================================
def run_check(root: Path, cfg: Dict, target_files: Optional[Set[str]] = None) -> Tuple[List[Violation], int]:
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    checks = cfg["checks"]
    ignored_rules = set(cfg.get("ignore_rules", []))

    tech_buckets = {d.lower() for d in cfg["tech_bucket_dirs"]}
    dumping_dirs = {d.lower() for d in cfg["dumping_ground_dirs"]}
    shared_dirs = {d.lower() for d in cfg["shared_dirs"]}
    plugin_dirs = {d.lower() for d in cfg["plugin_dirs"]}
    comp_roots = {d.lower() for d in cfg["composition_dirs"]}
    delivery_dirs = {d.lower() for d in cfg["delivery_dirs"]}
    persistence_dirs = {d.lower() for d in cfg["persistence_dirs"]}

    metrics_map, comp_graph, comp_first_edge_file = compute_component_metrics(root, cfg, all_files, py_index)

    violations: List[Violation] = []
    reported_top_buckets: Set[str] = set()
    reported_dumping: Set[str] = set()
    comp_files: Dict[str, List[Tuple[str, Path, Tuple[str, ...]]]] = defaultdict(list)

    for rel, path in sorted(all_files.items()):
        in_scope = target_files is None or rel in target_files
        src_root, mod, inner = parse_component_info(rel, cfg)
        if mod:
            comp_files[mod].append((rel, path, inner))
        parts_lower = [p.lower() for p in Path(rel).parts[:-1]]

        # Rule 1: Tech-bucket screaming violation (Ch. 21)
        if in_scope and checks.get("no_tech_bucket_screaming_violation", True) and mod and mod.lower() in tech_buckets:
            key = f"{src_root or ''}/{mod}"
            if key not in reported_top_buckets:
                reported_top_buckets.add(key)
                violations.append(
                    Violation(
                        rule="no-tech-bucket-screaming-violation",
                        file=rel,
                        line=1,
                        target=f"{key}/",
                        message=f"Top-level directory '{key}/' screams technical layer instead of business domain (Ch. 21).",
                        guidance="Organize top-level folders by business capability (`src/orders/`, `src/billing/`) using Package by Component.",
                    )
                )

        # Rule 2: Rogue dumping ground (Ch. 13 CRP)
        if in_scope and checks.get("no_rogue_dumping_ground", True):
            for idx, ppart in enumerate(parts_lower):
                if ppart in dumping_dirs:
                    folder_path = "/".join(Path(rel).parts[: idx + 1])
                    if folder_path not in reported_dumping:
                        reported_dumping.add(folder_path)
                        violations.append(
                            Violation(
                                rule="no-rogue-dumping-ground",
                                file=rel,
                                line=1,
                                target=f"{folder_path}/",
                                message=f"Catch-all dumping ground '{folder_path}/' violates CRP and becomes a volatile dependency magnet.",
                                guidance="Move single-consumer helpers private inside their owning component; keep only non-volatile multi-consumer leaf types in `shared/kernel/`.",
                            )
                        )
                    break

        # Rule 4: Wildcard barrel re-export
        if in_scope and checks.get("no_wildcard_barrel_reexport", True):
            ext = path.suffix.lower()
            raw_text = path.read_text(encoding="utf-8", errors="ignore")
            if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
                clean = strip_c_like_comments(raw_text)
                for m in TS_WILDCARD_EXPORT_RE.finditer(clean):
                    violations.append(
                        Violation(
                            rule="no-wildcard-barrel-reexport",
                            file=rel,
                            line=line_number_at(clean, m.start()),
                            target=m.group(0).strip(),
                            message=f"Wildcard barrel re-export '{m.group(0).strip()}' leaks internals and breaks tree-shaking.",
                            guidance="Replace `export *` with explicit named exports in ONE narrow component facade (`public.ts`).",
                        )
                    )
            elif ext == ".py":
                try:
                    tree = ast.parse(raw_text, filename=str(path))
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ImportFrom) and any(a.name == "*" for a in node.names):
                            violations.append(
                                Violation(
                                    rule="no-wildcard-barrel-reexport",
                                    file=rel,
                                    line=node.lineno,
                                    target=f"from {node.module or ''} import *",
                                    message="Wildcard `import *` leaks internal symbols and hides dependency edges.",
                                    guidance="Use explicit named imports/exports and define `__all__` in the component's `api.py` facade.",
                                )
                            )
                except SyntaxError:
                    pass

        if not in_scope:
            continue

        src_is_comp_root = bool(mod and mod.lower() in comp_roots)
        src_is_plugin = bool(mod and mod.lower() in plugin_dirs) or any(p in plugin_dirs for p in parts_lower)
        src_is_delivery = any(p in delivery_dirs for p in parts_lower)
        src_is_facade = bool(mod and is_public_facade_file(inner, cfg))

        for imp in extract_imports(path):
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)
            if not tgt or tgt == rel:
                continue

            _, dst_mod, dst_inner = parse_component_info(tgt, cfg)
            dst_parts_lower = [p.lower() for p in Path(tgt).parts[:-1]]
            dst_is_shared = bool(dst_mod and dst_mod.lower() in shared_dirs)
            dst_is_plugin = bool(dst_mod and dst_mod.lower() in plugin_dirs) or any(p in plugin_dirs for p in dst_parts_lower)
            dst_is_persistence = any(p in persistence_dirs for p in dst_parts_lower)
            dst_is_facade = bool(dst_mod and is_public_facade_file(dst_inner, cfg))

            # Rule 5: Intra-component barrel self-import
            if checks.get("no_intra_component_barrel_import", True):
                if mod and dst_mod == mod and dst_is_facade and not src_is_facade:
                    violations.append(
                        Violation(
                            rule="no-intra-component-barrel-import",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Internal file '{rel}' imports its own component's public facade '{tgt}'.",
                            guidance="Use direct sibling relative imports internally; never import your own component's facade.",
                        )
                    )

            # Rule 3: Deep cross-component import (Ch. 34)
            if checks.get("no_deep_cross_component_import", True):
                if (
                    mod and dst_mod and mod != dst_mod
                    and not src_is_comp_root
                    and not dst_is_shared
                    and dst_mod.lower() not in tech_buckets
                    and dst_mod.lower() not in dumping_dirs
                    and dst_mod.lower() not in plugin_dirs
                    and not dst_is_facade
                ):
                    violations.append(
                        Violation(
                            rule="no-deep-cross-component-import",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Encapsulation breach (Ch. 34): '{mod}' deep-imports '{tgt}' from '{dst_mod}' instead of its Public Facade.",
                            guidance=f"Import ONLY from '{dst_mod}'s narrow Public Facade (`{dst_mod}/public.ts` or `{dst_mod}/api.py`).",
                        )
                    )

            # Rule 6: Peripherique Anti-Pattern (Ch. 34)
            if checks.get("no_peripherique_bypass", True):
                if src_is_delivery and dst_is_persistence and not src_is_comp_root:
                    violations.append(
                        Violation(
                            rule="no-peripherique-bypass",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Peripherique Anti-Pattern (Ch. 34): Delivery/web module '{rel}' calls persistence module '{tgt}' directly.",
                            guidance="Route delivery/web handlers through the component's Public Facade or Use Case, never directly to DB repos.",
                        )
                    )

            # Rule 7: Plugin Inversion Leak (Ch. 17)
            if checks.get("no_plugin_inversion_leak", True):
                if not src_is_comp_root and not src_is_plugin and not src_is_delivery and dst_is_plugin:
                    violations.append(
                        Violation(
                            rule="no-plugin-inversion-leak",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Plugin Architecture breach (Ch. 17): Core module '{rel}' imports plugin/delivery module '{tgt}'.",
                            guidance="Dependencies must point Plugin -> Core. Declare a Plugin interface/registry in Core and register in Main.",
                        )
                    )

            # Rule 8a: Public facade leaking concrete DB/ORM/Controller internals
            if checks.get("no_over_exported_component_surface", True) and src_is_facade:
                if LEAKY_FACADE_TARGET_RE.search(tgt) or dst_is_persistence:
                    violations.append(
                        Violation(
                            rule="no-over-exported-component-surface",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Public facade '{rel}' re-exports internal implementation/persistence module '{tgt}'.",
                            guidance="Expose ONLY narrow public interfaces, DTOs, and domain events; keep repos, schemas, and *Impl private.",
                        )
                    )

    # Rule 8b: Organization != Encapsulation check
    if checks.get("no_over_exported_component_surface", True):
        min_files = cfg.get("min_files_for_encapsulation_check", 4)
        max_ratio = cfg.get("max_unencapsulated_export_ratio", 0.70)
        for mod, entries in sorted(comp_files.items()):
            low = mod.lower()
            if low in tech_buckets or low in dumping_dirs or low in shared_dirs or low in plugin_dirs or low in comp_roots:
                continue
            if len(entries) < min_files:
                continue
            if target_files is not None and not any(r in target_files for r, _, _ in entries):
                continue
            has_facade = any(is_public_facade_file(inner, cfg) for _, _, inner in entries)
            if not has_facade:
                exported_count = sum(1 for _, p, _ in entries if file_is_publicly_exported(p))
                ratio = exported_count / len(entries)
                if ratio > max_ratio:
                    violations.append(
                        Violation(
                            rule="no-over-exported-component-surface",
                            file=entries[0][0],
                            line=1,
                            target=f"{mod} (no-narrow-facade)",
                            message=f"Organization != Encapsulation (Ch. 34): '{mod}' has {len(entries)} files, NO public facade, and {ratio:.0%} public exports.",
                            guidance=f"Add ONE narrow named facade (`{mod}/public.ts` or `{mod}/api.py`) and hide internal implementations.",
                        )
                    )

    # Rule 9: ADP — Cross-component cycles (Ch. 14)
    if checks.get("no_cross_component_cycles", True):
        # Exclude shared/main from cycle graph
        filtered_graph = {
            s: {d for d in ds if d.lower() not in shared_dirs and d.lower() not in comp_roots}
            for s, ds in comp_graph.items()
            if s.lower() not in shared_dirs and s.lower() not in comp_roots
        }
        for cyc in find_cycles(filtered_graph):
            edge_file = comp_first_edge_file.get((cyc[0], cyc[1]), cyc[0])
            if target_files is None or any(parse_component_info(tf, cfg)[1] in cyc for tf in target_files):
                violations.append(
                    Violation(
                        rule="no-cross-component-cycles",
                        file=edge_file,
                        line=1,
                        target=" -> ".join(cyc),
                        message=f"ADP Violation (Ch. 14): Circular dependency between components: {' -> '.join(cyc)}",
                        guidance="Break the cycle via DIP (invert one edge through an interface/Domain Event) or extract a shared leaf component.",
                    )
                )

    # Rule 10: SDP — Stable Dependencies Principle (Ch. 14: I(src) >= I(dst))
    if checks.get("no_sdp_instability_inversion", True):
        sdp_tol = cfg.get("sdp_tolerance", 0.15)
        for src, dsts in sorted(comp_graph.items()):
            if src.lower() in comp_roots or src.lower() in tech_buckets or src.lower() in dumping_dirs:
                continue
            if src not in metrics_map:
                continue
            for dst in sorted(dsts):
                if dst.lower() in comp_roots or dst.lower() in shared_dirs or dst.lower() in tech_buckets or dst.lower() in dumping_dirs:
                    continue
                if dst not in metrics_map:
                    continue
                m_src = metrics_map[src]
                m_dst = metrics_map[dst]
                if m_dst.instability - m_src.instability > sdp_tol:
                    edge_file = comp_first_edge_file.get((src, dst), comp_files[src][0][0])
                    if target_files is None or edge_file in target_files or any(parse_component_info(tf, cfg)[1] in {src, dst} for tf in target_files):
                        violations.append(
                            Violation(
                                rule="no-sdp-instability-inversion",
                                file=edge_file,
                                line=1,
                                target=f"{src} -> {dst}",
                                message=(
                                    f"SDP Violation (Ch. 14): Stable component '{src}' (I={m_src.instability:.2f}) "
                                    f"depends on more unstable component '{dst}' (I={m_dst.instability:.2f})."
                                ),
                                guidance=(
                                    f"Depend in the direction of stability (I must decrease). Invert '{src} -> {dst}' via DIP: "
                                    f"declare a narrow Port interface in '{src}' (or an abstract contract component) and implement it in '{dst}'."
                                ),
                            )
                        )

    # Rules 11 & 12: SAP — Zone of Uselessness & Volatile Zone of Pain (Ch. 14)
    for mod, cm in sorted(metrics_map.items()):
        low = mod.lower()
        if low in comp_roots or low in tech_buckets or low in dumping_dirs or low in plugin_dirs or low in delivery_dirs:
            continue
        entries = comp_files.get(mod, [])
        if not entries:
            continue
        if target_files is not None and not any(r in target_files for r, _, _ in entries):
            continue

        if checks.get("no_zone_of_uselessness", True) and cm.zone == "Zone of Uselessness":
            violations.append(
                Violation(
                    rule="no-zone-of-uselessness",
                    file=entries[0][0],
                    line=1,
                    target=f"{mod} (zone-of-uselessness)",
                    message=(
                        f"SAP Zone of Uselessness (Ch. 14): Component '{mod}' is highly abstract (A={cm.abstractness:.2f}, "
                        f"Na={cm.na}/{cm.nc}) yet has 0 external dependents (I={cm.instability:.2f}, D={cm.distance:.2f})."
                    ),
                    guidance=(
                        "Delete speculative unused interfaces/abstract classes (AI cargo-cult slop), or invert real "
                        "implementations onto these contracts if a true volatility boundary exists."
                    ),
                )
            )

        if checks.get("no_volatile_zone_of_pain", True) and cm.zone == "Zone of Pain" and not cm.is_non_volatile:
            violations.append(
                Violation(
                    rule="no-volatile-zone-of-pain",
                    file=entries[0][0],
                    line=1,
                    target=f"{mod} (zone-of-pain)",
                    message=(
                        f"SAP Zone of Pain (Ch. 14): Component '{mod}' is maximally stable (Ca={cm.fan_in}, I={cm.instability:.2f}) "
                        f"yet purely concrete (A={cm.abstractness:.2f}, D={cm.distance:.2f})."
                    ),
                    guidance=(
                        "Stable components should be abstract enough to extend without breaking dependents (SAP), OR split per "
                        "consumer (CRP). If this component is truly a frozen non-volatile leaf library (like `Money`/`Result`), "
                        "explicitly list it in `non_volatile_components` in structure-contract.json."
                    ),
                )
            )

    violations = [v for v in violations if v.rule not in ignored_rules]
    return violations, len(all_files)


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    target_files: Optional[Set[str]] = None
    if args.changed_only:
        changed = get_git_changed_files(root)
        if changed is None:
            print("WARN: --changed-only requested outside a git repository; scanning all files.", file=sys.stderr)
        else:
            target_files = changed

    violations, file_count = run_check(root, cfg, target_files=target_files)

    if args.write_baseline:
        bp = Path(args.write_baseline).resolve()
        data = {
            "schema": "structure-baseline.v1",
            "violation_count": len(violations),
            "fingerprints": sorted({v.fingerprint() for v in violations}),
        }
        bp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote structure baseline to {bp} ({len(data['fingerprints'])} legacy fingerprints recorded).")
        return 0

    suppressed = 0
    if args.baseline:
        bp = Path(args.baseline).resolve()
        if not bp.exists():
            print(f"ERROR: Baseline file not found: {bp}", file=sys.stderr)
            return 2
        known = set(json.loads(bp.read_text(encoding="utf-8")).get("fingerprints", []))
        active = [v for v in violations if v.fingerprint() not in known]
        suppressed = len(violations) - len(active)
        violations = active

    if args.as_json:
        print(json.dumps({"root": str(root), "files_scanned": file_count, "suppressed_by_baseline": suppressed, "violation_count": len(violations), "violations": [v.__dict__ for v in violations]}, indent=2))
    else:
        scope = "changed files" if target_files is not None else "full repo"
        print(f"Clean Architecture Structure Harness V2 ({scope}): scanned {file_count} files")
        if suppressed:
            print(f"Baseline: {suppressed} legacy structural violation(s) suppressed.")
        if not violations:
            print("PASS: 0 active structural, cohesion & coupling violations found.")
        else:
            print(f"FAIL: {len(violations)} active violation(s) found.\n")
            for idx, v in enumerate(violations, 1):
                print(f"[{idx}] {v.rule}")
                print(f"    Location : {v.file}:{v.line}")
                print(f"    Target   : {v.target}")
                print(f"    Problem  : {v.message}")
                print(f"    Fix      : {v.guidance}\n")

    return 0 if not violations else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Clean Architecture Structure & Component Metrics Harness (V2).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_map = sub.add_parser("map", help="Living Component, Encapsulation & Cohesion Map")
    p_map.add_argument("--root", required=True)
    p_map.add_argument("--config")

    p_metrics = sub.add_parser("metrics", help="Robert C. Martin Part IV Component Metrics (Ca, Ce, I, A, D, Zones, SDP)")
    p_metrics.add_argument("--root", required=True)
    p_metrics.add_argument("--config")
    p_metrics.add_argument("--json", dest="as_json", action="store_true")

    p_check = sub.add_parser("check", help="Run 12 deterministic Screaming, Cohesion, Coupling (ADP/SDP/SAP) & Encapsulation rules")
    p_check.add_argument("--root", required=True)
    p_check.add_argument("--config")
    p_check.add_argument("--changed-only", action="store_true")
    p_check.add_argument("--baseline")
    p_check.add_argument("--write-baseline")
    p_check.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "map":
        return cmd_map(args)
    if args.command == "metrics":
        return cmd_metrics(args)
    if args.command == "check":
        return cmd_check(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

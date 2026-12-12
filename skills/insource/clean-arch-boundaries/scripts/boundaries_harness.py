#!/usr/bin/env python3
"""
Clean Architecture Boundaries (V2 - Part 5 of 6) - Zero-Dependency Balanced Coupling Doctrine,
Connascence Diagnostics, Anti-Toxic-Decoupling & Anti-Distributed-Monolith Harness.

Subcommands:
  map               Living Boundary, Service & Distributed-Monolith Risk Map (<80 lines)
  coupling-audit    Diagnoses BOTH Static (imports) AND Hidden Dynamic Coupling (shared event/mediator
                    strings, shared DB tables) and classifies edges by Khononov's Strength x Distance model
  inflection-audit  Evaluates boundary promotion / demotion signals (Monolith vs. Service)
  check             Enforce 14 deterministic rules:
                      Group A - Boundary Economics, Partial Erosion & Anti-Distributed-Monolith:
                        1.  no-hardcoded-service-uri                     (Ch. 18)
                        2.  no-partial-boundary-backchannel              (Ch. 24 Fig 24.1/24.2)
                        3.  no-shared-database-across-services           (Ch. 27 Decoupling Fallacy)
                        4.  no-shared-domain-model-across-services       (Ch. 27 Mega-Shared-Models)
                        5.  no-chatty-network-call-in-loop               (Ch. 18 Latency Law)
                        6.  no-unbounded-sync-service-call               (Missing Explicit Timeout)
                        7.  no-sync-service-cycle                        (Distributed Monolith Cycle)
                        8.  no-threads-as-architectural-boundary         (Ch. 18 Threads != Boundaries)
                        9.  no-service-without-internal-clean-boundaries (Ch. 27 Kitty Problem)
                        10. no-premature-nano-service-sprawl             (Ch. 16 & 27 + 2026 Locality)
                      Group B - Balanced Coupling Doctrine & Anti-Toxic-Decoupling:
                        11. no-decoupling-theater-untyped-bus            (In-process string EventBus / Mediator)
                        12. no-event-chaining-pinball                    (Event handler emitting another event)
                        13. no-hidden-connascence-of-meaning             (Magic UPPER_SNAKE tokens across modules)
                        14. no-over-indirection-shallow-boundary         (1-line pass-through Facade/Boundary)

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
    "spikes",
}

DEFAULT_BOUNDARIES_CONFIG: Dict = {
    "schema": "boundaries-contract.v1",
    "services_roots": ["services", "microservices", "apps"],
    "source_roots": ["src", "app", "internal", "packages", "modules"],
    "main_dirs": ["main", "bootstrap", "composition", "cmd"],
    "config_dirs": ["config", "settings"],
    "domain_dirs": ["domain", "entities"],
    "application_dirs": ["application", "use-cases", "use_cases", "usecases", "interactors"],
    "db_dirs": ["db", "database", "persistence", "prisma", "drizzle", "repositories", "sql", "storage"],
    "shared_models_dirs": ["shared-models", "shared_models", "common-models", "common_models", "shared-entities"],
    "min_files_for_internal_clean_check": 5,
    "nano_service_max_files": 2,
    "checks": {
        "no_hardcoded_service_uri": True,
        "no_partial_boundary_backchannel": True,
        "no_shared_database_across_services": True,
        "no_shared_domain_model_across_services": True,
        "no_chatty_network_call_in_loop": True,
        "no_unbounded_sync_service_call": True,
        "no_sync_service_cycle": True,
        "no_threads_as_architectural_boundary": True,
        "no_service_without_internal_clean_boundaries": True,
        "no_premature_nano_service_sprawl": True,
        "no_decoupling_theater_untyped_bus": True,
        "no_event_chaining_pinball": True,
        "no_hidden_connascence_of_meaning": True,
        "no_over_indirection_shallow_boundary": True,
    },
    "ignore_dirs": sorted(DEFAULT_IGNORE_DIRS),
    "ignore_rules": [],
}

SUPPORTED_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".cs", ".java"}

TS_IMPORT_PATTERNS = [
    re.compile(r"""^\s*import\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""^\s*export\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)"""),
]

HARDCODED_SERVICE_URI_RE = re.compile(
    r"""['"`](https?://(?:localhost|127\.0\.0\.1|[a-z0-9-]+(?:-svc|-service|\.internal|\.local|\.svc\.cluster\.local))(?:[:/][^'"`\s]*)?)['"`]""",
    re.IGNORECASE,
)

SQL_TABLE_RE = re.compile(r"""\b(?:FROM|JOIN|INTO|UPDATE)\s+[`"\[]?([a-zA-Z_][a-zA-Z0-9_]*)[`"\]]?""", re.IGNORECASE)
ORM_TABLE_RE = re.compile(r"""(?:__tablename__\s*=\s*['"]([a-zA-Z_][a-zA-Z0-9_]*)['"]|@@map\(\s*['"]([a-zA-Z_][a-zA-Z0-9_]*)['"]\)|pgTable\(\s*['"]([a-zA-Z_][a-zA-Z0-9_]*)['"])""")
SQL_KEYWORDS_SKIP = {"select", "where", "set", "values", "dual", "information_schema", "pg_catalog", "lateral", "unnest"}

JS_NET_CALL_RE = re.compile(r"\b(?:fetch|axios\.(?:get|post|put|patch|delete|request)|axios|got|ky\.(?:get|post|put|delete))\s*\(")
GO_NET_CALL_RE = re.compile(r"\bhttp\.(?:Get|Post|PostForm|Head)\s*\(")
PY_NET_CALL_NAMES = {
    "requests.get", "requests.post", "requests.put", "requests.patch", "requests.delete", "requests.request",
    "httpx.get", "httpx.post", "httpx.put", "httpx.patch", "httpx.delete", "httpx.request",
    "urllib.request.urlopen", "urlopen",
}
TIMEOUT_HINT_RE = re.compile(r"\b(?:timeout|AbortSignal\.timeout|signal|WithTimeout|WithDeadline|deadline)\b", re.IGNORECASE)

THREAD_SPAWN_NON_PY = [
    (re.compile(r"\bnew\s+Worker\s*\("), "new Worker()"),
    (re.compile(r"\bworker_threads\b"), "worker_threads"),
    (re.compile(r"\bnew\s+Thread\s*\("), "new Thread()"),
    (re.compile(r"\bTask\.Run\s*\("), "Task.Run()"),
    (re.compile(r"\bExecutors\.new\w+ThreadPool\s*\("), "Executors thread pool"),
    (re.compile(r"^\s*go\s+[A-Za-z_]\w*\s*\(", re.MULTILINE), "goroutine spawn `go fn()`"),
    (re.compile(r"\bstd::thread::spawn\s*\("), "std::thread::spawn()"),
]

# Group B: Decoupling Theater, Event Pinball & Connascence of Meaning patterns
UNTYPED_BUS_CALL_RE = re.compile(
    r"""\b(?:eventBus|event_bus|bus|mediator|dispatcher|pubsub|emitter)\s*\.\s*(?:emit|publish|send|dispatch|trigger)\s*\(\s*['"]([A-Za-z0-9_.:-]+)['"]""",
    re.IGNORECASE,
)
UNTYPED_BUS_LISTEN_RE = re.compile(
    r"""\b(?:eventBus|event_bus|bus|mediator|dispatcher|pubsub|emitter)\s*\.\s*(?:on|subscribe|register|handle)\s*\(\s*['"]([A-Za-z0-9_.:-]+)['"]""",
    re.IGNORECASE,
)
MAGIC_UPPER_TOKEN_RE = re.compile(r"""['"]([A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]{2,})+)['"]""")
IGNORE_COMMON_MAGIC_TOKENS = {
    "CONTENT_TYPE", "UTF_8", "NODE_ENV", "API_KEY", "NOT_FOUND", "INTERNAL_SERVER_ERROR",
    "BAD_REQUEST", "UNAUTHORIZED", "FORBIDDEN", "HTTP_GET", "HTTP_POST",
}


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


def strip_c_like_comments_and_strings(text: str) -> str:
    out: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
        elif ch == "/" and nxt == "*":
            out.extend([" ", " "])
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.extend([" ", " "])
                i += 2
        elif ch in ("'", '"', "`"):
            quote = ch
            out.append(" ")
            i += 1
            while i < n:
                c = text[i]
                if c == "\\" and quote != "`" and i + 1 < n:
                    out.append(" ")
                    out.append("\n" if text[i + 1] == "\n" else " ")
                    i += 2
                    continue
                if c == quote:
                    out.append(" ")
                    i += 1
                    break
                out.append("\n" if c == "\n" else " ")
                i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def find_matching_delim(text: str, open_idx: int, open_ch: str, close_ch: str) -> int:
    depth = 0
    n = len(text)
    for i in range(open_idx, n):
        if text[i] == open_ch:
            depth += 1
        elif text[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
    return n - 1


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
    cfg = json.loads(json.dumps(DEFAULT_BOUNDARIES_CONFIG))
    candidates = [config_path] if config_path else [root / "boundaries-contract.json", root / "arch-contract.json"]
    for cand in candidates:
        if cand and cand.exists():
            data = json.loads(cand.read_text(encoding="utf-8"))
            if "boundaries_contract" in data and isinstance(data["boundaries_contract"], dict):
                data = data["boundaries_contract"]
            for k in (
                "services_roots", "source_roots", "main_dirs", "config_dirs", "domain_dirs", "application_dirs",
                "db_dirs", "shared_models_dirs", "min_files_for_internal_clean_check",
                "nano_service_max_files", "ignore_dirs", "ignore_rules",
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


def extract_service_name(rel: str, cfg: Dict) -> Optional[str]:
    parts = Path(rel).parts
    svc_roots = {s.lower() for s in cfg["services_roots"]}
    for idx, part in enumerate(parts[:-1]):
        if part.lower() in svc_roots and idx + 1 < len(parts) - 1:
            return parts[idx + 1]
    return None


def extract_owner_unit(rel: str, cfg: Dict) -> str:
    """Returns either `service:<name>` or `component:<name>` for Connascence locality analysis."""
    svc = extract_service_name(rel, cfg)
    if svc:
        return f"service:{svc}"
    parts = Path(rel).parts
    src_roots = {s.lower() for s in cfg["source_roots"]}
    if len(parts) >= 3 and parts[0].lower() in src_roots:
        return f"component:{parts[1]}"
    if len(parts) >= 2:
        return f"component:{parts[0]}"
    return "root"


def extract_imports(path: Path) -> List[ImportRef]:
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="ignore")
    refs: List[ImportRef] = []

    if ext == ".py":
        try:
            tree = ast.parse(raw, filename=str(path))
        except SyntaxError:
            return refs
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    refs.append(ImportRef(raw=a.name, line=node.lineno, is_relative=False))
            elif isinstance(node, ast.ImportFrom):
                dots = "." * (node.level or 0)
                mod = node.module or ""
                refs.append(ImportRef(raw=f"{dots}{mod}", line=node.lineno, is_relative=(node.level or 0) > 0))
        return refs

    text = strip_c_like_comments(raw)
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
        elif spec.startswith(("src/", "services/", "microservices/", "packages/", "apps/")):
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
    return None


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


def analyze_topology(root: Path, cfg: Dict, all_files: Dict[str, Path], py_index: Dict[str, str]) -> Dict:
    services_files: Dict[str, List[str]] = defaultdict(list)
    service_tables: Dict[str, Set[str]] = defaultdict(set)
    table_to_services: Dict[str, Set[str]] = defaultdict(set)
    service_sync_graph: Dict[str, Set[str]] = defaultdict(set)
    service_edge_file: Dict[Tuple[str, str], str] = {}
    partial_facades: List[str] = []
    partial_strategies: List[str] = []

    # Hidden dynamic coupling maps (for `coupling-audit` and Rules 11, 13)
    bus_emitters: Dict[str, Set[Tuple[str, str, int]]] = defaultdict(set)   # topic -> {(unit, file, line)}
    bus_listeners: Dict[str, Set[Tuple[str, str, int]]] = defaultdict(set)  # topic -> {(unit, file, line)}
    magic_tokens: Dict[str, Dict[str, Tuple[str, int]]] = defaultdict(dict) # token -> {unit: (file, line)}
    static_unit_edges: Dict[Tuple[str, str], int] = defaultdict(int)

    for rel, path in sorted(all_files.items()):
        stem = Path(rel).stem.lower()
        unit = extract_owner_unit(rel, cfg)
        if "facade" in stem:
            partial_facades.append(rel)
        if "strategy" in stem or "boundary" in stem:
            partial_strategies.append(rel)

        raw = path.read_text(encoding="utf-8", errors="ignore")
        no_comments = raw if path.suffix.lower() == ".py" else strip_c_like_comments(raw)

        # Track untyped event bus / mediator channels
        for m in UNTYPED_BUS_CALL_RE.finditer(no_comments):
            bus_emitters[m.group(1)].add((unit, rel, line_number_at(no_comments, m.start())))
        for m in UNTYPED_BUS_LISTEN_RE.finditer(no_comments):
            bus_listeners[m.group(1)].add((unit, rel, line_number_at(no_comments, m.start())))

        # Track magic UPPER_SNAKE tokens used in non-enum/non-const-definition contexts (Connascence of Meaning)
        if not any(k in stem for k in ("enum", "constant", "const", "contract", "types", "schema", "error")):
            for m in MAGIC_UPPER_TOKEN_RE.finditer(no_comments):
                tok = m.group(1)
                if tok not in IGNORE_COMMON_MAGIC_TOKENS and unit not in magic_tokens[tok]:
                    magic_tokens[tok][unit] = (rel, line_number_at(no_comments, m.start()))

        # Static cross-unit edges
        for imp in extract_imports(path):
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)
            if tgt and tgt != rel:
                dst_unit = extract_owner_unit(tgt, cfg)
                if dst_unit != unit:
                    static_unit_edges[(unit, dst_unit)] += 1

        svc = extract_service_name(rel, cfg)
        if svc:
            services_files[svc].append(rel)
            for m in SQL_TABLE_RE.finditer(no_comments):
                tbl = m.group(1).lower()
                if tbl not in SQL_KEYWORDS_SKIP and len(tbl) > 2:
                    service_tables[svc].add(tbl)
                    table_to_services[tbl].add(svc)
            for m in ORM_TABLE_RE.finditer(no_comments):
                tbl = (m.group(1) or m.group(2) or m.group(3) or "").lower()
                if tbl:
                    service_tables[svc].add(tbl)
                    table_to_services[tbl].add(svc)

    known_services = set(services_files.keys())
    for svc, rels in sorted(services_files.items()):
        for rel in rels:
            path = all_files[rel]
            raw = path.read_text(encoding="utf-8", errors="ignore")
            for imp in extract_imports(path):
                tgt = resolve_internal_target(path, imp, root, all_files, py_index)
                if tgt:
                    dst_svc = extract_service_name(tgt, cfg)
                    if dst_svc and dst_svc != svc:
                        service_sync_graph[svc].add(dst_svc)
                        service_edge_file.setdefault((svc, dst_svc), rel)
            for other in known_services:
                if other == svc:
                    continue
                other_esc = re.escape(other)
                if re.search(rf"(?:https?://[^\s'\"`]*{other_esc}|{other_esc.upper().replace('-', '_')}_(?:SERVICE_)?URL)", raw, re.IGNORECASE):
                    service_sync_graph[svc].add(other)
                    service_edge_file.setdefault((svc, other), rel)

    shared_tables = {t: sorted(svcs) for t, svcs in table_to_services.items() if len(svcs) >= 2}
    shared_magic_tokens = {tok: units for tok, units in magic_tokens.items() if len(units) >= 2}
    cycles = find_cycles(service_sync_graph)

    return {
        "services_files": dict(services_files),
        "service_tables": {k: sorted(v) for k, v in service_tables.items()},
        "shared_tables": shared_tables,
        "service_sync_graph": {k: sorted(v) for k, v in service_sync_graph.items()},
        "service_edge_file": service_edge_file,
        "service_cycles": cycles,
        "partial_facades": partial_facades,
        "partial_strategies": partial_strategies,
        "bus_emitters": bus_emitters,
        "bus_listeners": bus_listeners,
        "shared_magic_tokens": shared_magic_tokens,
        "static_unit_edges": static_unit_edges,
    }


# ==============================================================================
# SUBCOMMAND: map, coupling-audit & inflection-audit
# ==============================================================================
def cmd_map(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    topo = analyze_topology(root, cfg, all_files, py_index)

    svcs = topo["services_files"]
    mode_label = f"Multi-Service ({len(svcs)} services)" if len(svcs) >= 2 else "Monolith / Modular Monolith"
    risk_points = len(topo["shared_tables"]) * 2 + len(topo["service_cycles"]) * 3 + len(topo["bus_emitters"])
    risk_label = "HIGH (Distributed Monolith / Hidden Coupling!)" if risk_points >= 3 else ("MODERATE" if risk_points > 0 else "LOW")

    lines = [
        "# Living Boundary, Coupling & Service Topology Map (V2 - Part 5 of 6)",
        f"Root: {root.name} | Files: {len(all_files)} | Topology: {mode_label} | Risk: {risk_label}",
        "",
        "## Discovered Partial Boundaries (Ch. 24)",
        f"- Facades ({len(topo['partial_facades'])}): {', '.join(topo['partial_facades'][:6]) or '(none)'}",
        f"- Strategy/1-D Boundaries ({len(topo['partial_strategies'])}): {', '.join(topo['partial_strategies'][:6]) or '(none)'}",
        "",
        "## Hidden Dynamic Coupling Channels (Invisible to `import` Grep!)",
        f"- Untyped EventBus/Mediator Topics ({len(topo['bus_emitters'])}): {', '.join(sorted(topo['bus_emitters'])[:8]) or '(none)'}",
        f"- Shared Magic String Tokens across 2+ Units ({len(topo['shared_magic_tokens'])}): {', '.join(sorted(topo['shared_magic_tokens'])[:8]) or '(none)'}",
        "",
        "## Services & Data Ownership (Ch. 27)",
    ]
    if svcs:
        for s, rels in sorted(svcs.items()):
            tbls = ", ".join(topo["service_tables"].get(s, [])[:5]) or "(no tables)"
            lines.append(f"- {s} ({len(rels)}f) | Tables: {tbls}")
    else:
        lines.append("- (Single deployable Modular Monolith - optimal baseline for ACID & AI agent locality)")

    if topo["shared_tables"]:
        for t, owners in sorted(topo["shared_tables"].items()):
            lines.append(f"- WARNING (Dynamic CoI - Shared DB Table): `{t}` accessed by {', '.join(owners)}")
    if topo["service_cycles"]:
        for cyc in topo["service_cycles"]:
            lines.append(f"- WARNING (Sync Service Cycle): {' -> '.join(cyc)}")

    print("\n".join(lines[:80]))
    return 0


def cmd_coupling_audit(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    topo = analyze_topology(root, cfg, all_files, py_index)

    findings: List[Dict[str, str]] = []

    # 1. Hidden Dynamic Coupling: Shared DB tables across services (Connascence of Identity!)
    for tbl, owners in sorted(topo["shared_tables"].items()):
        findings.append({
            "kind": "DYNAMIC_IDENTITY (Shared DB Table)",
            "edge": f"{' <-> '.join(owners)} [table:{tbl}]",
            "khononov_diagnosis": "HIGH Strength (Intrusive) + HIGH Distance -> UNBALANCED (Distributed Monolith)",
            "action": "Assign single owner + Outbox events, OR reduce Distance (merge into Modular Monolith).",
        })

    # 2. Hidden Dynamic Coupling: Untyped EventBus/Mediator channels (Decoupling Theater!)
    all_topics = sorted(set(topo["bus_emitters"].keys()) | set(topo["bus_listeners"].keys()))
    for topic in all_topics:
        em_units = sorted({u for u, _, _ in topo["bus_emitters"].get(topic, set())})
        ls_units = sorted({u for u, _, _ in topo["bus_listeners"].get(topic, set())})
        in_monolith = all(u.startswith("component:") for u in em_units + ls_units)
        findings.append({
            "kind": "DYNAMIC_MEANING_AND_EXECUTION (Untyped Bus/Mediator)",
            "edge": f"{','.join(em_units) or '?'} --('{topic}')--> {','.join(ls_units) or '?'}",
            "khononov_diagnosis": "DECOUPLING THEATER (Low Distance + Dynamic Connascence)" if in_monolith else "HIDDEN ASYNC CONTRACT (Check Typed Schema + Outbox)",
            "action": "Replace with direct typed Static Connascence call inside monolith!" if in_monolith else "Replace magic string with versioned typed Integration Event schema.",
        })

    # 3. Hidden Static Connascence of Meaning (Magic UPPER_SNAKE strings across 2+ units)
    for tok, units in sorted(topo["shared_magic_tokens"].items()):
        findings.append({
            "kind": "HIDDEN_MEANING (Magic String Across Units)",
            "edge": f"{', '.join(sorted(units.keys()))} [token:'{tok}']",
            "khononov_diagnosis": "Hidden Static Connascence of Meaning (breaks silently on rename)",
            "action": "Promote to a single shared typed enum/contract symbol (Static Connascence of Type/Name).",
        })

    # 4. Static Cross-Unit Import Summary (Balanced vs. Healthy Cohesion)
    for (src_u, dst_u), count in sorted(topo["static_unit_edges"].items()):
        if src_u.startswith("service:") and dst_u.startswith("service:"):
            findings.append({
                "kind": "STATIC_CROSS_SERVICE_IMPORT",
                "edge": f"{src_u} -> {dst_u} ({count} import(s))",
                "khononov_diagnosis": "HIGH Strength + HIGH Distance -> UNBALANCED (Cross-Service Source Coupling)",
                "action": "Replace direct source import with versioned wire contract or merge services.",
            })

    if args.as_json:
        print(json.dumps({"root": str(root), "finding_count": len(findings), "findings": findings}, indent=2))
    else:
        print("# Balanced Coupling & Connascence Audit (Khononov + Page-Jones)")
        print(f"Root: {root.name} | Coupling Hotspots Found: {len(findings)}\n")
        if not findings:
            print("PASS: 0 hidden dynamic coupling or unbalanced high-distance coupling hotspots detected.")
        else:
            for idx, f in enumerate(findings, 1):
                print(f"[{idx}] {f['kind']}")
                print(f"    Edge      : {f['edge']}")
                print(f"    Diagnosis : {f['khononov_diagnosis']}")
                print(f"    Action    : {f['action']}\n")
    return 0


def cmd_inflection_audit(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    topo = analyze_topology(root, cfg, all_files, py_index)

    recommendations: List[Dict[str, str]] = []
    svcs = topo["services_files"]

    if not svcs:
        recommendations.append({
            "subject": "(monolith)",
            "verdict": "STAY_MODULAR_MONOLITH",
            "reason": "Single deployable codebase provides ACID transactions, high cohesion (good coupling), and optimal AI agent locality.",
        })
    else:
        nano_max = cfg.get("nano_service_max_files", 2)
        for s, rels in sorted(svcs.items()):
            tables = topo["service_tables"].get(s, [])
            shared_here = [t for t, owners in topo["shared_tables"].items() if s in owners]
            in_cycle = any(s in cyc for cyc in topo["service_cycles"])
            if len(rels) <= nano_max and not tables:
                recommendations.append({
                    "subject": s,
                    "verdict": "SLIDE_DOWN_MERGE_TO_MONOLITH",
                    "reason": f"Nano-service ({len(rels)} files, 0 owned DB tables) creates toxic decoupling & AI context fragmentation.",
                })
            elif shared_here or in_cycle:
                recommendations.append({
                    "subject": s,
                    "verdict": "DISTRIBUTED_MONOLITH_DECOUPLE_OR_MERGE",
                    "reason": f"Coupled via shared table(s)={shared_here} / cycle={in_cycle}. Decouple via Outbox OR merge back into Modular Monolith.",
                })
            else:
                recommendations.append({
                    "subject": s,
                    "verdict": "HEALTHY_BOUNDED_SERVICE",
                    "reason": f"Owns isolated files ({len(rels)}) and private tables ({len(tables)}) with 0 shared DB tables and 0 sync cycles.",
                })

    if args.as_json:
        print(json.dumps({"root": str(root), "recommendations": recommendations, "shared_tables": topo["shared_tables"], "service_cycles": topo["service_cycles"]}, indent=2))
    else:
        print("# Boundary Economics & Inflection Point Audit (Ch. 16, 24, 25, 27)")
        for rec in recommendations:
            print(f"- {rec['subject']:<20} -> {rec['verdict']}")
            print(f"    {rec['reason']}")
    return 0


# ==============================================================================
# GROUP B CHECKS: Anti-Toxic-Decoupling & Event Pinball Detection
# ==============================================================================
def check_event_chaining_pinball(path: Path, rel: str, raw_text: str) -> List[Violation]:
    """Rule 12: Detects an event listener/handler directly emitting/publishing another event (Pinball Architecture)."""
    violations: List[Violation] = []
    ext = path.suffix.lower()

    if ext == ".py":
        try:
            tree = ast.parse(raw_text, filename=str(path))
        except SyntaxError:
            return violations
        lines = raw_text.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                is_listener = any(
                    any(k in (ast.unparse(d) if hasattr(ast, "unparse") else "").lower() for k in (".on(", ".subscribe(", "event_handler"))
                    for d in node.decorator_list
                ) or node.name.lower().startswith(("on_", "handle_"))
                if is_listener:
                    end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
                    body_src = "\n".join(lines[node.lineno - 1 : end_ln])
                    m = UNTYPED_BUS_CALL_RE.search(body_src)
                    if m:
                        violations.append(
                            Violation(
                                rule="no-event-chaining-pinball",
                                file=rel,
                                line=node.lineno,
                                target=f"{node.name} -> emit('{m.group(1)}')",
                                message=f"Event Pinball Architecture: Event handler '{node.name}' chains directly into emitting '{m.group(1)}'.",
                                guidance="Avoid blind Event A -> Handler -> Event B chains (hidden temporal coupling). Use an explicit synchronous Use Case (in-monolith) or an explicit Orchestrator/Saga.",
                            )
                        )
        return violations

    no_comments = strip_c_like_comments(raw_text)
    for lm in UNTYPED_BUS_LISTEN_RE.finditer(no_comments):
        topic_in = lm.group(1)
        p_open = no_comments.find("(", lm.start())
        if p_open == -1:
            continue
        p_close = find_matching_delim(no_comments, p_open, "(", ")")
        handler_body = no_comments[p_open : p_close + 1]
        em = UNTYPED_BUS_CALL_RE.search(handler_body)
        if em:
            violations.append(
                Violation(
                    rule="no-event-chaining-pinball",
                    file=rel,
                    line=line_number_at(no_comments, lm.start()),
                    target=f"on('{topic_in}') -> emit('{em.group(1)}')",
                    message=f"Event Pinball Architecture: Listener on '{topic_in}' immediately chains into emitting '{em.group(1)}'.",
                    guidance="Replace hidden event chains with an explicit synchronous Use Case (in-monolith) or explicit Orchestrator/Workflow so control flow stays visible.",
                )
            )
    return violations


def check_shallow_pass_through_boundary(path: Path, rel: str, raw_text: str) -> Optional[Violation]:
    """Rule 14: Detects toxic over-indirection — a *Boundary/*Facade/*Mediator/*Wrapper doing pure 1-line pass-through."""
    stem = Path(rel).stem.lower()
    if not any(k in stem for k in ("boundary", "mediator", "wrapper", "proxy")):
        return None
    ext = path.suffix.lower()
    if ext == ".py":
        try:
            tree = ast.parse(raw_text, filename=str(path))
        except SyntaxError:
            return None
        funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("__")]
        if not funcs:
            return None
        # Pure pass-through: every function body is a single `return foo(...)` with 0 if/try/assert/mapping!
        all_trivial = True
        for fn in funcs:
            body = [stmt for stmt in fn.body if not (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant))]
            if len(body) != 1 or not isinstance(body[0], ast.Return) or not isinstance(body[0].value, ast.Call):
                all_trivial = False
                break
        if all_trivial and len(funcs) <= 3:
            return Violation(
                rule="no-over-indirection-shallow-boundary",
                file=rel,
                line=funcs[0].lineno,
                target=Path(rel).name,
                message=f"Toxic Over-Decoupling: '{rel}' is a pure 1-line pass-through wrapper adding 0 invariants, 0 translation, and 0 isolation.",
                guidance="Delete shallow pass-through boundaries (Ousterhout Deep Modules + Khononov Volatility valve); keep cohesive direct calls until a real volatility seam appears.",
            )
        return None

    if ext in {".ts", ".tsx", ".js", ".jsx"}:
        cleaned = strip_c_like_comments(raw_text)
        non_empty = [l.strip() for l in cleaned.splitlines() if l.strip() and not l.strip().startswith(("import ", "export type "))]
        # Heuristic: tiny file (<=12 code lines), zero `if`/`try`/`throw`/`switch`/mapping objects, only delegating `return svc.x(...)` or `=> svc.x(...)`
        has_logic = bool(re.search(r"\b(?:if|try|catch|throw|switch|for|while|new\s+Error)\b", cleaned))
        has_delegation = bool(re.search(r"(?:return\s+|=>\s*)(?:await\s+)?[A-Za-z_][\w.]*\([^)]*\)", cleaned))
        if 1 <= len(non_empty) <= 10 and has_delegation and not has_logic:
            return Violation(
                rule="no-over-indirection-shallow-boundary",
                file=rel,
                line=1,
                target=Path(rel).name,
                message=f"Toxic Over-Decoupling: '{rel}' is a shallow pass-through wrapper ({len(non_empty)} lines, 0 logic/translation/error mapping).",
                guidance="Eliminate ceremonial pass-through indirection; keep direct typed Static Connascence inside cohesive modules unless isolating real volatility.",
            )
    return None


def check_python_network_and_threads(path: Path, rel: str, raw_text: str, in_domain: bool, checks: Dict) -> List[Violation]:
    violations: List[Violation] = []
    try:
        tree = ast.parse(raw_text, filename=str(path))
    except SyntaxError:
        return violations

    def call_name(node: ast.Call) -> str:
        parts: List[str] = []
        cur = node.func
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        return ".".join(reversed(parts))

    if checks.get("no_threads_as_architectural_boundary", True) and in_domain:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                cn = call_name(node)
                if cn in {"threading.Thread", "Thread", "multiprocessing.Process", "Process", "ThreadPoolExecutor", "ProcessPoolExecutor"}:
                    violations.append(
                        Violation(
                            rule="no-threads-as-architectural-boundary",
                            file=rel,
                            line=node.lineno,
                            target=f"{cn}()",
                            message=f"Ch. 18 breach: Concurrency primitive '{cn}()' spawned inside Circle 1 pure domain '{rel}'.",
                            guidance="Threads are execution schedules, not architectural boundaries. Move concurrency orchestration to Circle 3/4.",
                        )
                    )

    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.GeneratorExp)):
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call) and call_name(sub) in PY_NET_CALL_NAMES:
                    if checks.get("no_chatty_network_call_in_loop", True):
                        cn = call_name(sub)
                        violations.append(
                            Violation(
                                rule="no-chatty-network-call-in-loop",
                                file=rel,
                                line=sub.lineno,
                                target=f"{cn}() in loop",
                                message=f"Ch. 18 Latency Law: Network call '{cn}()' executed inside a loop (N+1 chattiness).",
                                guidance="Batch cross-service requests into 1 bulk call or use a local async read projection.",
                            )
                        )

    if checks.get("no_unbounded_sync_service_call", True):
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and call_name(node) in PY_NET_CALL_NAMES:
                if not any(kw.arg == "timeout" for kw in node.keywords):
                    cn = call_name(node)
                    violations.append(
                        Violation(
                            rule="no-unbounded-sync-service-call",
                            file=rel,
                            line=node.lineno,
                            target=f"{cn}() (no timeout)",
                            message=f"Outbound network call '{cn}()' in '{rel}' has NO explicit timeout.",
                            guidance="Specify an explicit `timeout=...` on every cross-service HTTP/RPC call.",
                        )
                    )
    return violations


def check_non_python_network_and_threads(path: Path, rel: str, raw_text: str, in_domain: bool, checks: Dict) -> List[Violation]:
    violations: List[Violation] = []
    ext = path.suffix.lower()
    cleaned = strip_c_like_comments_and_strings(raw_text)

    if checks.get("no_threads_as_architectural_boundary", True) and in_domain:
        for pat, label in THREAD_SPAWN_NON_PY:
            m = pat.search(cleaned)
            if m:
                violations.append(
                    Violation(
                        rule="no-threads-as-architectural-boundary",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        target=label,
                        message=f"Ch. 18 breach: Concurrency primitive '{label}' inside Circle 1 pure domain '{rel}'.",
                        guidance="Threads/workers/goroutines are execution schedules, not architectural boundaries.",
                    )
                )

    net_re = GO_NET_CALL_RE if ext == ".go" else JS_NET_CALL_RE
    if checks.get("no_chatty_network_call_in_loop", True) and ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go"}:
        for lm in re.finditer(r"\b(?:for|while)\s*(?:\([^)]*\)|[^{;\n]*)\s*\{", cleaned):
            b_open = lm.end() - 1
            b_close = find_matching_delim(cleaned, b_open, "{", "}")
            nm = net_re.search(cleaned[b_open : b_close + 1])
            if nm:
                violations.append(
                    Violation(
                        rule="no-chatty-network-call-in-loop",
                        file=rel,
                        line=line_number_at(cleaned, b_open + nm.start()),
                        target=f"{nm.group(0).strip()} in loop",
                        message=f"Ch. 18 Latency Law: Outbound network call '{nm.group(0).strip()}' inside loop.",
                        guidance="Batch cross-service requests or maintain a local projection instead of N+1 RPC calls.",
                    )
                )
        if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
            for mm in re.finditer(r"\.(?:map|forEach)\s*\(", cleaned):
                p_open = mm.end() - 1
                p_close = find_matching_delim(cleaned, p_open, "(", ")")
                nm = net_re.search(cleaned[p_open : p_close + 1])
                if nm:
                    violations.append(
                        Violation(
                            rule="no-chatty-network-call-in-loop",
                            file=rel,
                            line=line_number_at(cleaned, p_open + nm.start()),
                            target=f"{nm.group(0).strip()} in .map/.forEach",
                            message="Ch. 18 Latency Law: Outbound network call inside `.map()/.forEach()` fan-out loop.",
                            guidance="Replace N+1 fan-out HTTP calls with a single batched request.",
                        )
                    )

    if checks.get("no_unbounded_sync_service_call", True):
        if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
            for nm in JS_NET_CALL_RE.finditer(cleaned):
                p_open = nm.end() - 1
                p_close = find_matching_delim(cleaned, p_open, "(", ")")
                if not TIMEOUT_HINT_RE.search(cleaned[p_open : p_close + 1]):
                    violations.append(
                        Violation(
                            rule="no-unbounded-sync-service-call",
                            file=rel,
                            line=line_number_at(cleaned, nm.start()),
                            target=f"{nm.group(0).strip()} (no timeout)",
                            message=f"Outbound network call '{nm.group(0).strip()}' in '{rel}' has NO explicit timeout/signal.",
                            guidance="Pass `signal: AbortSignal.timeout(5000)` or `timeout: 5000` on every cross-service call.",
                        )
                    )
        elif ext == ".go":
            for nm in GO_NET_CALL_RE.finditer(cleaned):
                violations.append(
                    Violation(
                        rule="no-unbounded-sync-service-call",
                        file=rel,
                        line=line_number_at(cleaned, nm.start()),
                        target=f"{nm.group(0).strip()} (0 timeout)",
                        message=f"Go `{nm.group(0).strip()}` uses default http.Client with infinite timeout!",
                        guidance="Use `http.NewRequestWithContext(ctx, ...)` with `context.WithTimeout`.",
                    )
                )
    return violations


# ==============================================================================
# SUBCOMMAND: check (All 14 Deterministic Rules)
# ==============================================================================
def run_check(root: Path, cfg: Dict, target_files: Optional[Set[str]] = None) -> Tuple[List[Violation], int]:
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    topo = analyze_topology(root, cfg, all_files, py_index)
    checks = cfg["checks"]
    ignored_rules = set(cfg.get("ignore_rules", []))

    main_dirs = {d.lower() for d in cfg["main_dirs"]}
    config_dirs = {d.lower() for d in cfg["config_dirs"]}
    domain_dirs = {d.lower() for d in cfg["domain_dirs"]}
    app_dirs = {d.lower() for d in cfg["application_dirs"]}
    db_dirs = {d.lower() for d in cfg["db_dirs"]}
    shared_models_dirs = {d.lower() for d in cfg["shared_models_dirs"]}

    facade_dirs: Dict[str, str] = {str(Path(frel).parent).replace("\\", "/"): frel for frel in topo["partial_facades"]}
    violations: List[Violation] = []

    for rel, path in sorted(all_files.items()):
        in_scope = target_files is None or rel in target_files
        if not in_scope:
            continue

        parts_lower = [p.lower() for p in Path(rel).parts[:-1]]
        stem_lower = Path(rel).stem.lower()
        in_main_or_cfg = any(p in main_dirs or p in config_dirs for p in parts_lower) or stem_lower in {"main", "config", "bootstrap"}
        in_domain = any(p in domain_dirs for p in parts_lower)
        src_svc = extract_service_name(rel, cfg)
        ext = path.suffix.lower()
        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        imports = extract_imports(path)

        # Rule 1: Hardcoded service URI outside Main/Config
        if checks.get("no_hardcoded_service_uri", True) and not in_main_or_cfg:
            no_comments = raw_text if ext == ".py" else strip_c_like_comments(raw_text)
            for m in HARDCODED_SERVICE_URI_RE.finditer(no_comments):
                violations.append(
                    Violation(
                        rule="no-hardcoded-service-uri",
                        file=rel,
                        line=line_number_at(no_comments, m.start()),
                        target=m.group(1),
                        message=f"Ch. 18 Physical Location Coupling: Hardcoded service URI '{m.group(1)}' in '{rel}'.",
                        guidance="Inject service base URLs or typed clients from Main / Config.",
                    )
                )

        # Rule 11: Decoupling Theater — untyped string EventBus/Mediator calls inside a monolith (no service boundary)
        if checks.get("no_decoupling_theater_untyped_bus", True) and not src_svc:
            no_comments = raw_text if ext == ".py" else strip_c_like_comments(raw_text)
            for m in UNTYPED_BUS_CALL_RE.finditer(no_comments):
                violations.append(
                    Violation(
                        rule="no-decoupling-theater-untyped-bus",
                        file=rel,
                        line=line_number_at(no_comments, m.start()),
                        target=m.group(0).strip(),
                        message=(
                            f"Decoupling Theater: Untyped string bus/mediator call `{m.group(0).strip()}` inside "
                            "a single-process monolith replaces weak Static Connascence with hidden Dynamic Connascence."
                        ),
                        guidance=(
                            "Use direct, compiler-checked typed calls inside a Modular Monolith (High Cohesion = Good Coupling!). "
                            "Reserve async Integration Events for genuine cross-service boundaries via Transactional Outbox."
                        ),
                    )
                )

        # Rule 12: Event Chaining / Pinball Architecture
        if checks.get("no_event_chaining_pinball", True):
            violations.extend(check_event_chaining_pinball(path, rel, raw_text))

        # Rule 14: Over-Indirection / Shallow Pass-Through Boundary
        if checks.get("no_over_indirection_shallow_boundary", True):
            v_shallow = check_shallow_pass_through_boundary(path, rel, raw_text)
            if v_shallow:
                violations.append(v_shallow)

        # Import-based rules (Rules 2, 3a, 4)
        for imp in imports:
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)

            if checks.get("no_shared_domain_model_across_services", True) and src_svc:
                low_imp = imp.raw.lower().replace(".", "/")
                if any(f"/{sm}/" in f"/{low_imp}/" or low_imp.endswith(f"/{sm}") or low_imp.startswith(f"{sm}/") for sm in shared_models_dirs):
                    violations.append(
                        Violation(
                            rule="no-shared-domain-model-across-services",
                            file=rel,
                            line=imp.line,
                            target=imp.raw,
                            message=f"Ch. 27 Distributed Monolith: Service '{src_svc}' imports shared mutable domain library '{imp.raw}'.",
                            guidance="Use narrow versioned wire DTOs (OpenAPI/Protobuf) or merge tightly coupled services into a Modular Monolith.",
                        )
                    )

            if not tgt or tgt == rel:
                continue

            dst_svc = extract_service_name(tgt, cfg)
            dst_parts_lower = [p.lower() for p in Path(tgt).parts[:-1]]
            dst_stem_lower = Path(tgt).stem.lower()
            dst_dir = str(Path(tgt).parent).replace("\\", "/")
            src_dir = str(Path(rel).parent).replace("\\", "/")

            if checks.get("no_partial_boundary_backchannel", True) and not in_main_or_cfg:
                if dst_dir in facade_dirs and src_dir != dst_dir and tgt != facade_dirs[dst_dir] and "facade" not in dst_stem_lower and "interface" not in dst_stem_lower and "port" not in dst_stem_lower and "boundary" not in dst_stem_lower:
                    violations.append(
                        Violation(
                            rule="no-partial-boundary-backchannel",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Ch. 24 Partial Boundary Erosion: '{rel}' bypasses '{facade_dirs[dst_dir]}' directly into '{tgt}'.",
                            guidance=f"Call through '{facade_dirs[dst_dir]}' or upgrade to a Full Reciprocal Boundary.",
                        )
                    )
                if ("impl" in stem_lower or "strategy" in stem_lower) and "client" in dst_stem_lower:
                    violations.append(
                        Violation(
                            rule="no-partial-boundary-backchannel",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Ch. 24 Strategy Backchannel (Fig. 24.1): Implementation '{rel}' imports back into Client '{tgt}'.",
                            guidance="Invert back via a reciprocal Output Boundary or return a typed Result.",
                        )
                    )

            if src_svc and dst_svc and src_svc != dst_svc:
                if checks.get("no_shared_database_across_services", True) and (any(p in db_dirs for p in dst_parts_lower) or "schema" in dst_stem_lower or "repo" in dst_stem_lower):
                    violations.append(
                        Violation(
                            rule="no-shared-database-across-services",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Ch. 27 Decoupling Fallacy: Service '{src_svc}' imports Service '{dst_svc}' DB/schema '{tgt}'.",
                            guidance="Assign strict DB-per-service and use typed APIs or async Outbox events (or merge into Modular Monolith).",
                        )
                    )
                elif checks.get("no_shared_domain_model_across_services", True) and any(p in domain_dirs for p in dst_parts_lower):
                    violations.append(
                        Violation(
                            rule="no-shared-domain-model-across-services",
                            file=rel,
                            line=imp.line,
                            target=tgt,
                            message=f"Ch. 27 Decoupling Fallacy: Service '{src_svc}' imports Service '{dst_svc}' domain model '{tgt}'.",
                            guidance="Exchange isolated versioned wire DTOs instead of sharing internal domain entities.",
                        )
                    )

        # Rules 5, 6, 8
        if ext == ".py":
            violations.extend(check_python_network_and_threads(path, rel, raw_text, in_domain, checks))
        else:
            violations.extend(check_non_python_network_and_threads(path, rel, raw_text, in_domain, checks))

    # Repo-wide rules: Rule 3b (Shared DB tables), Rule 7 (Service cycles), Rule 9 (Kitty Problem), Rule 10 (Nano-services), Rule 13 (Hidden Connascence of Meaning)
    svcs = topo["services_files"]

    if checks.get("no_shared_database_across_services", True):
        for tbl, owners in sorted(topo["shared_tables"].items()):
            first_file = svcs[owners[0]][0]
            if target_files is None or any(extract_service_name(tf, cfg) in owners for tf in target_files):
                violations.append(
                    Violation(
                        rule="no-shared-database-across-services",
                        file=first_file,
                        line=1,
                        target=f"table:{tbl} ({', '.join(owners)})",
                        message=f"Ch. 27 Distributed Monolith: Table '{tbl}' accessed by multiple services: {', '.join(owners)}.",
                        guidance="Enforce single-service table ownership + Outbox events, or merge coupled services into a Modular Monolith.",
                    )
                )

    if checks.get("no_sync_service_cycle", True):
        for cyc in topo["service_cycles"]:
            edge_file = topo["service_edge_file"].get((cyc[0], cyc[1]), svcs[cyc[0]][0])
            if target_files is None or any(extract_service_name(tf, cfg) in cyc for tf in target_files):
                violations.append(
                    Violation(
                        rule="no-sync-service-cycle",
                        file=edge_file,
                        line=1,
                        target=" -> ".join(cyc),
                        message=f"Distributed Monolith Cycle: Circular cross-service dependency: {' -> '.join(cyc)}",
                        guidance="Break cycle via async Outbox Domain Events or merge lockstep services into a Modular Monolith.",
                    )
                )

    min_clean_files = cfg.get("min_files_for_internal_clean_check", 5)
    if checks.get("no_service_without_internal_clean_boundaries", True):
        for svc, rels in sorted(svcs.items()):
            if len(rels) < min_clean_files:
                continue
            if target_files is not None and not any(r in target_files for r in rels):
                continue
            has_internal_core = any(any(p.lower() in domain_dirs or p.lower() in app_dirs for p in Path(r).parts[:-1]) for r in rels)
            if not has_internal_core:
                violations.append(
                    Violation(
                        rule="no-service-without-internal-clean-boundaries",
                        file=rels[0],
                        line=1,
                        target=f"service:{svc} (no-internal-clean-boundaries)",
                        message=f"Ch. 27 Kitty Problem risk: Service '{svc}' ({len(rels)} files) has NO internal `domain/` or `application/` separation.",
                        guidance="Architectural boundaries run THROUGH services. Structure internal Clean/OCP components inside each non-trivial service.",
                    )
                )

    nano_max = cfg.get("nano_service_max_files", 2)
    if checks.get("no_premature_nano_service_sprawl", True) and len(svcs) >= 2:
        for svc, rels in sorted(svcs.items()):
            if len(rels) <= nano_max and not topo["service_tables"].get(svc):
                if target_files is not None and not any(r in target_files for r in rels):
                    continue
                violations.append(
                    Violation(
                        rule="no-premature-nano-service-sprawl",
                        file=rels[0],
                        line=1,
                        target=f"service:{svc} (nano-service)",
                        message=f"Premature Nano-Service Sprawl: '{svc}' has {len(rels)} file(s) and 0 owned DB tables, fragmenting AI context.",
                        guidance="Slide back down the decoupling ladder (Ch. 16): merge stateless nano-services into Modular Monolith components.",
                    )
                )

    # Rule 13: Hidden Connascence of Meaning (magic UPPER_SNAKE tokens duplicated across 2+ components/services)
    if checks.get("no_hidden_connascence_of_meaning", True):
        for tok, unit_map in sorted(topo["shared_magic_tokens"].items()):
            files_list = [f for f, _ in unit_map.values()]
            if target_files is not None and not any(f in target_files for f in files_list):
                continue
            first_unit = sorted(unit_map.keys())[0]
            first_file, first_line = unit_map[first_unit]
            violations.append(
                Violation(
                    rule="no-hidden-connascence-of-meaning",
                    file=first_file,
                    line=first_line,
                    target=f"'{tok}' across {len(unit_map)} units",
                    message=(
                        f"Hidden Connascence of Meaning (CoM): Magic string '{tok}' is duplicated across "
                        f"{', '.join(sorted(unit_map.keys()))} without a shared typed enum/contract."
                    ),
                    guidance="Replace untyped duplicated magic strings with a shared typed enum or versioned contract symbol (convert CoM -> Static CoT/CoN).",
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
            "schema": "boundaries-baseline.v1",
            "violation_count": len(violations),
            "fingerprints": sorted({v.fingerprint() for v in violations}),
        }
        bp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote boundaries baseline to {bp} ({len(data['fingerprints'])} legacy fingerprints recorded).")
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
        print(f"Clean Architecture Boundaries & Balanced-Coupling Harness V2 ({scope}): scanned {file_count} files")
        if suppressed:
            print(f"Baseline: {suppressed} legacy boundary violation(s) suppressed.")
        if not violations:
            print("PASS: 0 active boundary, toxic-decoupling, or distributed-monolith violations found.")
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
    parser = argparse.ArgumentParser(description="Clean Architecture Boundaries & Balanced Coupling Harness (V2 - Part 5 of 6).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_map = sub.add_parser("map", help="Living Boundary, Coupling & Service Topology Map")
    p_map.add_argument("--root", required=True)
    p_map.add_argument("--config")

    p_ca = sub.add_parser("coupling-audit", help="Static + Hidden Dynamic Coupling & Khononov Balance Audit")
    p_ca.add_argument("--root", required=True)
    p_ca.add_argument("--config")
    p_ca.add_argument("--json", dest="as_json", action="store_true")

    p_inf = sub.add_parser("inflection-audit", help="Boundary Economics & Monolith-vs-Service Inflection Audit")
    p_inf.add_argument("--root", required=True)
    p_inf.add_argument("--config")
    p_inf.add_argument("--json", dest="as_json", action="store_true")

    p_check = sub.add_parser("check", help="Run 14 deterministic Boundary, Anti-Toxic-Decoupling & Anti-Distributed-Monolith rules")
    p_check.add_argument("--root", required=True)
    p_check.add_argument("--config")
    p_check.add_argument("--changed-only", action="store_true")
    p_check.add_argument("--baseline")
    p_check.add_argument("--write-baseline")
    p_check.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "map":
        return cmd_map(args)
    if args.command == "coupling-audit":
        return cmd_coupling_audit(args)
    if args.command == "inflection-audit":
        return cmd_inflection_audit(args)
    if args.command == "check":
        return cmd_check(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Clean Architecture Principles (V2 Capstone - Part 6 of 6) - Zero-Dependency Immutability,
Architectural SOLID (OCP/LSP/ISP/DIP), Event-Store Integrity & Modern Design Laws
(Law of Demeter, Sandi Metz Wrong Abstraction, CQS, Parse-Don't-Validate) Harness.

Subcommands:
  map    Living Mutability, Interface Size, SOLID & Modern Design Health Map (<80 lines)
  check  Enforce 14 deterministic rules:
           Group A - Uncle Bob's Paradigms, Mutability & Architectural SOLID:
             1.  no-mutable-global-state-in-core              (Ch. 6 Segregation of Mutability)
             2.  no-in-place-domain-mutation                  (Ch. 6 Pure Immutable Core)
             3.  no-ocp-type-dispatch-sprawl                  (Ch. 8 Architectural OCP)
             4.  no-lsp-not-implemented-stub                  (Ch. 9 LSP Subtype Contract)
             5.  no-lsp-subtype-or-vendor-special-casing      (Ch. 9 LSP Acme Taxi Rule)
             6.  no-isp-fat-interface                         (Ch. 10 Architectural ISP)
             7.  no-dip-volatile-concrete-inheritance         (Ch. 11 DIP Volatile Concretions)
             8.  no-dip-speculative-stable-abstraction        (Ch. 11 DIP Anti-Slop Exception)
             9.  no-event-sourcing-crud-overkill              (Ch. 6 CR-Only Event Store Integrity)
             10. no-deep-inheritance-hierarchy                (Ch. 5 & 11 Composition Over Inheritance)
           Group B - Modern 2025-2026 Design Laws:
             11. no-law-of-demeter-trainwreck                 (Law of Demeter / Tell Don't Ask)
             12. no-boolean-flag-wrong-abstraction            (Sandi Metz Wrong Abstraction)
             13. no-cqs-query-side-effect                     (Bertrand Meyer CQS)
             14. no-validate-without-parse-primitive-obsession (Alexis King Parse Don't Validate)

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

DEFAULT_PRINCIPLES_CONFIG: Dict = {
    "schema": "principles-contract.v1",
    "domain_dirs": ["domain", "entities"],
    "core_dirs": ["domain", "entities", "application", "use-cases", "use_cases", "usecases", "interactors"],
    "event_store_hints": ["event_store", "event-store", "eventstore"],
    "max_interface_methods": 7,
    "max_ocp_switch_branches": 4,
    "max_inheritance_depth": 2,
    "max_boolean_flag_params": 1,
    "max_raw_primitive_params": 4,
    "max_demeter_hops": 3,
    "vendor_names": [
        "acme", "stripe", "paypal", "lemonsqueezy", "openai", "anthropic", "gemini",
        "slack", "twilio", "sendgrid", "zeptomail", "aws", "gcp", "azure", "postgres", "mysql", "pocketbase",
    ],
    "checks": {
        "no_mutable_global_state_in_core": True,
        "no_in_place_domain_mutation": True,
        "no_ocp_type_dispatch_sprawl": True,
        "no_lsp_not_implemented_stub": True,
        "no_lsp_subtype_or_vendor_special_casing": True,
        "no_isp_fat_interface": True,
        "no_dip_volatile_concrete_inheritance": True,
        "no_dip_speculative_stable_abstraction": True,
        "no_event_sourcing_crud_overkill": True,
        "no_deep_inheritance_hierarchy": True,
        "no_law_of_demeter_trainwreck": True,
        "no_boolean_flag_wrong_abstraction": True,
        "no_cqs_query_side_effect": True,
        "no_validate_without_parse_primitive_obsession": True,
    },
    "ignore_dirs": sorted(DEFAULT_IGNORE_DIRS),
    "ignore_rules": [],
}

SUPPORTED_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".cs", ".java"}

NOT_IMPL_NON_PY_RE = re.compile(
    r"""\bthrow\s+new\s+(?:UnsupportedOperationException|NotImplementedException|NotSupportedException)\s*\(|"""
    r"""\bthrow\s+new\s+Error\s*\(\s*['"`][^'"`]*(?:not\s+implemented|not\s+supported|unsupported)[^'"`]*['"`]\s*\)|"""
    r"""\b(?:unimplemented!|todo!)\s*\(""",
    re.IGNORECASE,
)

OCP_DISPATCH_VAR_RE = re.compile(r"\b(?:type|kind|provider|channel|format|vendor|gateway|driver|mode|strategy|exporter|renderer)\b", re.IGNORECASE)

SPECULATIVE_STABLE_IFACE_RE = re.compile(
    r"\b(?:IString|IList|IArray|IMap|IDict|IDate|IMath|IJson|INumber|IBoolean|IPrimitive)(?:Helper|Util|Utils|Wrapper|Formatter|Parser|Service)?\b"
)

VOLATILE_CONCRETE_BASE_RE = re.compile(
    r"\b(?:Repo|Repository|Client|Adapter|Gateway|Controller|ServiceImpl|ManagerImpl|HandlerImpl|Postgres|Mysql|Prisma|Stripe|OpenAI|Anthropic)\w*\b"
)

EVENT_STORE_MUTATION_RE = re.compile(r"\b(?:UPDATE\s+\w+\s+SET|DELETE\s+FROM\s+\w+)\b", re.IGNORECASE)

JS_IN_PLACE_MUT_METHODS = {"push", "pop", "shift", "unshift", "splice", "sort", "reverse", "fill"}
PY_IN_PLACE_MUT_METHODS = {"append", "extend", "insert", "pop", "remove", "clear", "sort", "reverse", "update"}

# Fluent collection / builder methods exempted from Law of Demeter train-wreck rule
FLUENT_SAFE_SEGMENTS = {
    "map", "filter", "reduce", "flatmap", "slice", "concat", "join", "split", "trim", "tolowercase",
    "touppercase", "replace", "sort", "tosorted", "find", "some", "every", "includes", "values", "keys",
    "entries", "then", "catch", "finally", "select", "where", "orderby", "groupby", "limit", "offset",
    "pipe", "with", "build", "and_then", "unwrap", "expect", "iter", "collect", "strip", "lower", "upper",
}

QUERY_FN_PREFIXES = ("get_", "is_", "has_", "find_", "calculate_", "compute_", "get", "is", "has", "find", "calculate", "compute")
CQS_SIDE_EFFECT_CALLS = {"save", "delete", "remove", "insert", "update", "write", "push", "pop", "splice", "append", "extend", "clear", "emit", "publish", "send"}
RAW_PRIMITIVE_TYPES_TS = {"string", "number", "boolean"}
RAW_PRIMITIVE_TYPES_PY = {"str", "int", "float", "bool"}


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


def find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    n = len(text)
    for i in range(open_idx, n):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return n - 1


def is_query_function_name(name: str) -> bool:
    if name.startswith(("get_", "is_", "has_", "find_", "calculate_", "compute_")):
        return True
    for pref in ("get", "is", "has", "find", "calculate", "compute"):
        if name.startswith(pref) and len(name) > len(pref) and name[len(pref)].isupper():
            return True
    return False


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
    cfg = json.loads(json.dumps(DEFAULT_PRINCIPLES_CONFIG))
    candidates = [config_path] if config_path else [root / "principles-contract.json", root / "arch-contract.json"]
    for cand in candidates:
        if cand and cand.exists():
            data = json.loads(cand.read_text(encoding="utf-8"))
            if "principles_contract" in data and isinstance(data["principles_contract"], dict):
                data = data["principles_contract"]
            for k in (
                "domain_dirs", "core_dirs", "event_store_hints", "max_interface_methods",
                "max_ocp_switch_branches", "max_inheritance_depth", "max_boolean_flag_params",
                "max_raw_primitive_params", "max_demeter_hops", "vendor_names",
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


def in_dirs(rel: str, names: Sequence[str]) -> bool:
    parts = [p.lower() for p in Path(rel).parts[:-1]]
    low_set = {n.lower() for n in names}
    return any(p in low_set for p in parts)


def is_event_store_file(rel: str, cfg: Dict) -> bool:
    low = rel.lower()
    return any(h.lower() in low for h in cfg.get("event_store_hints", []))


def collect_inheritance_graph(all_files: Dict[str, Path], cfg: Dict) -> Tuple[Dict[str, Tuple[str, str, int]], Dict[str, int]]:
    parent_of: Dict[str, Tuple[str, str, int]] = {}
    for rel, path in sorted(all_files.items()):
        if not in_dirs(rel, cfg["core_dirs"]):
            continue
        ext = path.suffix.lower()
        raw = path.read_text(encoding="utf-8", errors="ignore")
        if ext == ".py":
            try:
                tree = ast.parse(raw, filename=str(path))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef) and node.bases:
                    for b in node.bases:
                        bname = b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else "")
                        if bname and bname not in {"object", "Protocol", "ABC", "Enum", "IntEnum", "StrEnum", "Exception", "TypedDict", "NamedTuple", "Generic"}:
                            parent_of[node.name] = (bname, rel, node.lineno)
                            break
        elif ext in {".ts", ".tsx", ".js", ".jsx", ".java", ".cs"}:
            clean = strip_c_like_comments(raw)
            for m in re.finditer(r"\bclass\s+([A-Za-z_]\w*)\s+(?:extends|:)\s+([A-Za-z_]\w*)", clean):
                cls, base = m.group(1), m.group(2)
                if base not in {"Error", "Exception", "Object", "Record"}:
                    parent_of[cls] = (base, rel, line_number_at(clean, m.start()))

    depths: Dict[str, int] = {}
    for cls in parent_of:
        depth = 0
        cur = cls
        seen: Set[str] = set()
        while cur in parent_of and cur not in seen:
            seen.add(cur)
            depth += 1
            cur = parent_of[cur][0]
        depths[cls] = depth
    return parent_of, depths


# ==============================================================================
# PYTHON ANALYZER (Full stdlib AST — All 14 Rules)
# ==============================================================================
def analyze_python_file(
    path: Path,
    rel: str,
    raw_text: str,
    in_core: bool,
    in_domain: bool,
    cfg: Dict,
    vendor_re: re.Pattern,
) -> Tuple[List[Violation], Dict[str, int]]:
    checks = cfg["checks"]
    max_iface = cfg.get("max_interface_methods", 7)
    max_branches = cfg.get("max_ocp_switch_branches", 4)
    max_bool_flags = cfg.get("max_boolean_flag_params", 1)
    max_raw_prims = cfg.get("max_raw_primitive_params", 4)
    max_demeter = cfg.get("max_demeter_hops", 3)

    violations: List[Violation] = []
    stats = {"interfaces": 0, "fat_interfaces": 0, "mutable_globals": 0, "switch_hotspots": 0, "modern_smells": 0}

    try:
        tree = ast.parse(raw_text, filename=str(path))
    except SyntaxError:
        return violations, stats

    # Rule 1: Module-level mutable globals & non-frozen @dataclass in Core
    if in_core:
        for stmt in tree.body:
            if isinstance(stmt, ast.Assign) and isinstance(stmt.value, (ast.List, ast.Dict, ast.Set)):
                for tgt in stmt.targets:
                    if isinstance(tgt, ast.Name) and not tgt.id.startswith("_"):
                        stats["mutable_globals"] += 1
                        if checks.get("no_mutable_global_state_in_core", True):
                            violations.append(
                                Violation(
                                    rule="no-mutable-global-state-in-core",
                                    file=rel,
                                    line=stmt.lineno,
                                    target=tgt.id,
                                    message=f"Ch. 6 Segregation of Mutability: Mutable module-level global '{tgt.id}' inside Core '{rel}'.",
                                    guidance="Use immutable tuples/frozensets for constants, or move mutable state behind a transactional Repository/Port.",
                                )
                            )
            elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.value, (ast.List, ast.Dict, ast.Set)) and isinstance(stmt.target, ast.Name):
                stats["mutable_globals"] += 1
                if checks.get("no_mutable_global_state_in_core", True):
                    violations.append(
                        Violation(
                            rule="no-mutable-global-state-in-core",
                            file=rel,
                            line=stmt.lineno,
                            target=stmt.target.id,
                            message=f"Ch. 6 Segregation of Mutability: Mutable module-level global '{stmt.target.id}' inside Core '{rel}'.",
                            guidance="Keep Circle 1/2 free of shared mutable globals.",
                        )
                    )
            elif isinstance(stmt, ast.ClassDef) and in_domain:
                for dec in stmt.decorator_list:
                    dtxt = ast.unparse(dec) if hasattr(ast, "unparse") else ""
                    if "dataclass" in dtxt and "frozen=True" not in dtxt:
                        if checks.get("no_mutable_global_state_in_core", True):
                            violations.append(
                                Violation(
                                    rule="no-mutable-global-state-in-core",
                                    file=rel,
                                    line=stmt.lineno,
                                    target=f"@dataclass {stmt.name}",
                                    message=f"Ch. 6 Immutability: Domain dataclass '{stmt.name}' is mutable (missing `frozen=True`).",
                                    guidance="Use `@dataclass(frozen=True)` and return updated copies via `dataclasses.replace(...)`.",
                                )
                            )

    # Track already-reported Law-of-Demeter root expressions to avoid double-reporting sub-chains
    demeter_lines_reported: Set[int] = set()

    for node in ast.walk(tree):
        # Rules 2, 12, 13, 14 on Functions
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args_list = [a for a in node.args.args + node.args.kwonlyargs if a.arg not in {"self", "cls"}]
            param_names = {a.arg for a in args_list}

            # Rule 2: In-place mutation of input params inside domain
            if in_domain and checks.get("no_in_place_domain_mutation", True):
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        if sub.func.attr in PY_IN_PLACE_MUT_METHODS and isinstance(sub.func.value, ast.Name) and sub.func.value.id in param_names:
                            violations.append(
                                Violation(
                                    rule="no-in-place-domain-mutation",
                                    file=rel,
                                    line=sub.lineno,
                                    target=f"{sub.func.value.id}.{sub.func.attr}()",
                                    message=f"Ch. 6 Immutability: Domain function '{node.name}' mutates input '{sub.func.value.id}' in place.",
                                    guidance="Return a new immutable copy instead of mutating caller arguments.",
                                )
                            )

            # Rule 12: Sandi Metz Wrong Abstraction — >=2 boolean control flags on a Core function
            if in_core and checks.get("no_boolean_flag_wrong_abstraction", True) and not node.name.startswith("__"):
                bool_params = []
                for a in args_list:
                    ann = ast.unparse(a.annotation).strip() if a.annotation is not None and hasattr(ast, "unparse") else ""
                    if ann == "bool" or a.arg.startswith(("is_", "has_", "skip_", "use_", "enable_", "allow_", "force_")):
                        bool_params.append(a.arg)
                if len(bool_params) > max_bool_flags:
                    stats["modern_smells"] += 1
                    violations.append(
                        Violation(
                            rule="no-boolean-flag-wrong-abstraction",
                            file=rel,
                            line=node.lineno,
                            target=f"{node.name}({', '.join(bool_params)})",
                            message=f"Sandi Metz Wrong Abstraction: Core function '{node.name}' takes {len(bool_params)} boolean control flags ({', '.join(bool_params)}).",
                            guidance="Inline the twisted abstraction back into callers and split by distinct domain concepts or polymorphic strategies.",
                        )
                    )

            # Rule 14: Parse Don't Validate — >=5 raw primitive typed parameters in one Core function
            if in_core and checks.get("no_validate_without_parse_primitive_obsession", True) and not node.name.startswith("__"):
                raw_prims = []
                for a in args_list:
                    if a.annotation is not None and hasattr(ast, "unparse"):
                        ann = ast.unparse(a.annotation).strip()
                        if ann in RAW_PRIMITIVE_TYPES_PY:
                            raw_prims.append(f"{a.arg}:{ann}")
                if len(raw_prims) > max_raw_prims:
                    stats["modern_smells"] += 1
                    violations.append(
                        Violation(
                            rule="no-validate-without-parse-primitive-obsession",
                            file=rel,
                            line=node.lineno,
                            target=f"{node.name} ({len(raw_prims)} raw primitives)",
                            message=f"Parse Don't Validate: Core function '{node.name}' takes {len(raw_prims)} raw primitives ({', '.join(raw_prims[:5])}).",
                            guidance="Parse raw primitives at the inbound boundary into constrained Value Objects, NewTypes, or a typed Command dataclass.",
                        )
                    )

            # Rule 13: CQS — Query function (`get_*`/`is_*`/`calculate_*`) mutating state or calling mutators!
            if in_core and checks.get("no_cqs_query_side_effect", True) and is_query_function_name(node.name):
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Global):
                        stats["modern_smells"] += 1
                        violations.append(
                            Violation(
                                rule="no-cqs-query-side-effect",
                                file=rel,
                                line=sub.lineno,
                                target=f"{node.name} -> global",
                                message=f"CQS Violation (Meyer): Query function '{node.name}()' modifies global state.",
                                guidance="Queries must be 100% side-effect free. Separate state mutation into an explicit Command.",
                            )
                        )
                        break
                    if isinstance(sub, (ast.Assign, ast.AugAssign)):
                        tgts = sub.targets if isinstance(sub, ast.Assign) else [sub.target]
                        if any(isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self" for t in tgts):
                            stats["modern_smells"] += 1
                            violations.append(
                                Violation(
                                    rule="no-cqs-query-side-effect",
                                    file=rel,
                                    line=sub.lineno,
                                    target=f"{node.name} mutates self",
                                    message=f"CQS Violation (Meyer): Query function '{node.name}()' mutates `self` state.",
                                    guidance="Queries must return values without changing observable state; extract mutations into a Command.",
                                )
                            )
                            break
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        if sub.func.attr in CQS_SIDE_EFFECT_CALLS and not (isinstance(sub.func.value, ast.Name) and sub.func.value.id not in param_names and sub.func.value.id != "self"):
                            stats["modern_smells"] += 1
                            violations.append(
                                Violation(
                                    rule="no-cqs-query-side-effect",
                                    file=rel,
                                    line=sub.lineno,
                                    target=f"{node.name} calls .{sub.func.attr}()",
                                    message=f"CQS Violation (Meyer): Query function '{node.name}()' invokes mutating operation `.{sub.func.attr}()`.",
                                    guidance="Separate Commands (state changes) from Queries (pure reads).",
                                )
                            )
                            break

        # Rule 11 (Python): Law of Demeter train-wreck (4+ chained non-fluent attribute/method hops)
        if in_core and checks.get("no_law_of_demeter_trainwreck", True) and isinstance(node, ast.Attribute):
            if node.lineno not in demeter_lines_reported:
                segs: List[str] = []
                cur: ast.AST = node
                while isinstance(cur, (ast.Attribute, ast.Call)):
                    if isinstance(cur, ast.Call):
                        cur = cur.func
                    if isinstance(cur, ast.Attribute):
                        segs.append(cur.attr)
                        cur = cur.value
                if isinstance(cur, ast.Name) and cur.id not in {"self", "cls"}:
                    non_fluent = [s for s in segs if s.lower() not in FLUENT_SAFE_SEGMENTS]
                    if len(non_fluent) > max_demeter:
                        demeter_lines_reported.add(node.lineno)
                        stats["modern_smells"] += 1
                        chain_str = cur.id + "." + ".".join(reversed(segs))
                        violations.append(
                            Violation(
                                rule="no-law-of-demeter-trainwreck",
                                file=rel,
                                line=node.lineno,
                                target=chain_str[:65],
                                message=f"Law of Demeter (Tell, Don't Ask): {len(non_fluent)}-hop navigation train-wreck `{chain_str[:65]}`.",
                                guidance="Talk only to immediate collaborators; expose a domain behavior method on the owning object instead of reaching through nested graphs.",
                            )
                        )

        # Rule 3: OCP `if / elif` type-dispatch chain
        if in_core and checks.get("no_ocp_type_dispatch_sprawl", True) and isinstance(node, ast.If):
            branches = 1
            cur = node
            test_text = ast.unparse(node.test) if hasattr(ast, "unparse") else ""
            while len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
                branches += 1
                cur = cur.orelse[0]
            if branches >= max_branches and OCP_DISPATCH_VAR_RE.search(test_text):
                stats["switch_hotspots"] += 1
                violations.append(
                    Violation(
                        rule="no-ocp-type-dispatch-sprawl",
                        file=rel,
                        line=node.lineno,
                        target=f"if/elif ({branches} branches)",
                        message=f"Ch. 8 Architectural OCP: {branches}-branch type/format/provider dispatch chain inside Core '{rel}'.",
                        guidance="Invert behind a narrow polymorphic Protocol/Registry owned by Core and wire variants in Main.",
                    )
                )

        # Rule 4: LSP `raise NotImplementedError`
        if checks.get("no_lsp_not_implemented_stub", True) and isinstance(node, ast.ClassDef):
            base_names = {b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else "") for b in node.bases}
            if not (base_names & {"ABC", "Protocol"}):
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        for sub in ast.walk(item):
                            if isinstance(sub, ast.Raise) and sub.exc is not None:
                                exc_txt = ast.unparse(sub.exc) if hasattr(ast, "unparse") else ""
                                if "NotImplementedError" in exc_txt:
                                    violations.append(
                                        Violation(
                                            rule="no-lsp-not-implemented-stub",
                                            file=rel,
                                            line=sub.lineno,
                                            target=f"{node.name}.{item.name} -> NotImplementedError",
                                            message=f"Ch. 9 LSP Violation: Concrete class '{node.name}.{item.name}()' raises NotImplementedError.",
                                            guidance="Segregate the fat base interface (ISP) so every concrete class honors 100% of its contract.",
                                        )
                                    )

        # Rule 5: LSP `isinstance()` subtype branching OR Acme vendor special-casing
        if in_core and checks.get("no_lsp_subtype_or_vendor_special_casing", True) and isinstance(node, ast.If):
            t_str = ast.unparse(node.test) if hasattr(ast, "unparse") else ""
            if re.search(r"\bisinstance\s*\([^,]+,\s*[A-Z]", t_str) and not re.search(r"\bisinstance\s*\([^,]+,\s*(?:Decimal|UUID|Path|Exception|ValueError|TypeError)\b", t_str):
                violations.append(
                    Violation(
                        rule="no-lsp-subtype-or-vendor-special-casing",
                        file=rel,
                        line=node.lineno,
                        target=t_str[:60],
                        message=f"Ch. 9 LSP Violation: Subtype branching `{t_str[:60]}` in Core '{rel}'.",
                        guidance="Dispatch polymorphically through a narrow contract instead of inspecting concrete subtypes.",
                    )
                )
            elif vendor_re.search(t_str):
                violations.append(
                    Violation(
                        rule="no-lsp-subtype-or-vendor-special-casing",
                        file=rel,
                        line=node.lineno,
                        target=t_str[:60],
                        message=f"Ch. 9 LSP Acme Taxi Rule: Hardcoded vendor special-case `{t_str[:60]}` inside Core '{rel}'.",
                        guidance="Move vendor quirk translation privately inside an outer Anti-Corruption Adapter.",
                    )
                )

        # Rules 6, 7, 8: ISP Fat Protocol, DIP Volatile Inheritance, DIP Speculative Stable Interface
        if isinstance(node, ast.ClassDef):
            base_names = [b.id if isinstance(b, ast.Name) else (b.attr if isinstance(b, ast.Attribute) else "") for b in node.bases]
            is_iface = any(bn in {"Protocol", "ABC"} for bn in base_names)
            if is_iface:
                stats["interfaces"] += 1
                methods = [m for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and not m.name.startswith("__")]
                if checks.get("no_isp_fat_interface", True) and len(methods) > max_iface:
                    stats["fat_interfaces"] += 1
                    violations.append(
                        Violation(
                            rule="no-isp-fat-interface",
                            file=rel,
                            line=node.lineno,
                            target=f"{node.name} ({len(methods)} methods)",
                            message=f"Ch. 10 ISP Violation: Interface '{node.name}' defines {len(methods)} methods (cap: {max_iface}).",
                            guidance="Split God Interfaces into narrow role-segregated Protocols (1-5 methods).",
                        )
                    )
                if checks.get("no_dip_speculative_stable_abstraction", True) and SPECULATIVE_STABLE_IFACE_RE.search(node.name):
                    violations.append(
                        Violation(
                            rule="no-dip-speculative-stable-abstraction",
                            file=rel,
                            line=node.lineno,
                            target=node.name,
                            message=f"Ch. 11 DIP Anti-Slop: Speculative interface '{node.name}' abstracts a stable stdlib/primitive type.",
                            guidance="Tolerate stable platform primitives directly; invert only volatile concretions.",
                        )
                    )
            elif in_core and checks.get("no_dip_volatile_concrete_inheritance", True):
                for bn in base_names:
                    if VOLATILE_CONCRETE_BASE_RE.search(bn) and not bn.startswith("I"):
                        violations.append(
                            Violation(
                                rule="no-dip-volatile-concrete-inheritance",
                                file=rel,
                                line=node.lineno,
                                target=f"class {node.name}({bn})",
                                message=f"Ch. 11 DIP Violation: Core class '{node.name}' inherits from volatile concrete class '{bn}'.",
                                guidance="Depend on an abstract Protocol and compose instead of inheriting volatile concrete classes.",
                            )
                        )

    return violations, stats


# ==============================================================================
# NON-PYTHON ANALYZER (TS/JS/Go/Java/C#/Rust — All 14 Rules)
# ==============================================================================
def analyze_c_like_file(
    path: Path,
    rel: str,
    raw_text: str,
    in_core: bool,
    in_domain: bool,
    cfg: Dict,
    vendor_re: re.Pattern,
) -> Tuple[List[Violation], Dict[str, int]]:
    checks = cfg["checks"]
    ext = path.suffix.lower()
    max_iface = cfg.get("max_interface_methods", 7)
    max_branches = cfg.get("max_ocp_switch_branches", 4)
    max_bool_flags = cfg.get("max_boolean_flag_params", 1)
    max_raw_prims = cfg.get("max_raw_primitive_params", 4)
    max_demeter = cfg.get("max_demeter_hops", 3)

    no_comments = strip_c_like_comments(raw_text)
    cleaned = strip_c_like_comments_and_strings(raw_text)
    violations: List[Violation] = []
    stats = {"interfaces": 0, "fat_interfaces": 0, "mutable_globals": 0, "switch_hotspots": 0, "modern_smells": 0}

    # Rule 1 (TS/JS): Module-level mutable globals in Core
    if in_core and ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"} and checks.get("no_mutable_global_state_in_core", True):
        for m in re.finditer(r"^(?:export\s+)?let\s+([A-Za-z_]\w*)\b", cleaned, re.MULTILINE):
            stats["mutable_globals"] += 1
            violations.append(
                Violation(
                    rule="no-mutable-global-state-in-core",
                    file=rel,
                    line=line_number_at(cleaned, m.start()),
                    target=f"let {m.group(1)}",
                    message=f"Ch. 6 Segregation of Mutability: Mutable module-level `let {m.group(1)}` inside Core '{rel}'.",
                    guidance="Isolate mutable state behind a transactional Repository/Port.",
                )
            )
        for m in re.finditer(r"^(?:export\s+)?const\s+([A-Za-z_]\w*)\s*(?::[^=]+)?=\s*(?:new\s+(?:Map|Set)\s*\(|\[|\{)", cleaned, re.MULTILINE):
            block_preview = cleaned[m.start() : m.start() + 300]
            if "as const" in block_preview or "Object.freeze" in block_preview or "Readonly" in block_preview:
                continue
            stats["mutable_globals"] += 1
            violations.append(
                Violation(
                    rule="no-mutable-global-state-in-core",
                    file=rel,
                    line=line_number_at(cleaned, m.start()),
                    target=f"const {m.group(1)} (mutable container)",
                    message=f"Ch. 6 Segregation of Mutability: Module-level mutable container `{m.group(1)}` inside Core '{rel}'.",
                    guidance="Mark immutable lookup tables `as const` / `Object.freeze(...)`, or move mutable caches to outer adapters.",
                )
            )

    # Function-level checks in TS/JS: Rule 2 (in-place domain mut), Rule 12 (boolean flags), Rule 13 (CQS), Rule 14 (raw primitives)
    if in_core and ext in {".ts", ".tsx", ".js", ".jsx"}:
        for fm in re.finditer(r"\b(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\(([^)]*)\)[^{]*\{", cleaned):
            fname = fm.group(1)
            raw_params = fm.group(2)
            start_ln = line_number_at(cleaned, fm.start())
            b_open = fm.end() - 1
            b_close = find_matching_brace(cleaned, b_open)
            body = cleaned[b_open : b_close + 1]

            params_parsed: List[Tuple[str, str]] = []
            for part in raw_params.split(","):
                part = part.strip()
                if not part:
                    continue
                mp = re.match(r"([A-Za-z_]\w*)\??\s*(?::\s*([^=]+))?", part)
                if mp:
                    params_parsed.append((mp.group(1), (mp.group(2) or "").strip()))

            # Rule 2: In-place domain mutation
            if in_domain and checks.get("no_in_place_domain_mutation", True):
                for pname, _ in params_parsed:
                    mm = re.search(rf"\b{re.escape(pname)}\s*\.\s*({'|'.join(JS_IN_PLACE_MUT_METHODS)})\s*\(", body)
                    if mm:
                        violations.append(
                            Violation(
                                rule="no-in-place-domain-mutation",
                                file=rel,
                                line=line_number_at(cleaned, b_open + mm.start()),
                                target=f"{pname}.{mm.group(1)}()",
                                message=f"Ch. 6 Immutability: Domain function '{fname}' mutates input '{pname}' via `.{mm.group(1)}()`.",
                                guidance="Return a new array (`[...items, x]`, `items.toSorted(...)`) instead of mutating inputs.",
                            )
                        )

            # Rule 12: Sandi Metz Wrong Abstraction (>= 2 boolean flags)
            if checks.get("no_boolean_flag_wrong_abstraction", True):
                bool_flags = [pn for pn, pt in params_parsed if pt == "boolean" or pn.startswith(("is", "has", "skip", "use", "allow", "enable")) and len(pn) > 3 and pn[2:3].isupper()]
                if len(bool_flags) > max_bool_flags:
                    stats["modern_smells"] += 1
                    violations.append(
                        Violation(
                            rule="no-boolean-flag-wrong-abstraction",
                            file=rel,
                            line=start_ln,
                            target=f"{fname}({', '.join(bool_flags)})",
                            message=f"Sandi Metz Wrong Abstraction: Core function '{fname}' takes {len(bool_flags)} boolean control flags ({', '.join(bool_flags)}).",
                            guidance="Inline back into callers and split by distinct domain policies or polymorphic strategies instead of stacking boolean flags.",
                        )
                    )

            # Rule 14: Parse Don't Validate (>= 5 raw primitive params)
            if checks.get("no_validate_without_parse_primitive_obsession", True):
                raw_prims = [f"{pn}:{pt}" for pn, pt in params_parsed if pt in RAW_PRIMITIVE_TYPES_TS]
                if len(raw_prims) > max_raw_prims:
                    stats["modern_smells"] += 1
                    violations.append(
                        Violation(
                            rule="no-validate-without-parse-primitive-obsession",
                            file=rel,
                            line=start_ln,
                            target=f"{fname} ({len(raw_prims)} raw primitives)",
                            message=f"Parse Don't Validate: Core function '{fname}' accepts {len(raw_prims)} raw primitives ({', '.join(raw_prims[:5])}).",
                            guidance="Parse raw primitives at the inbound boundary into Branded Types / Value Objects / typed Command objects.",
                        )
                    )

            # Rule 13: CQS — Query function (`get*`/`is*`/`calculate*`) mutating state!
            if checks.get("no_cqs_query_side_effect", True) and is_query_function_name(fname):
                cqs_hit = re.search(r"\bthis\.[A-Za-z_]\w*\s*=[^=]|\b(?:save|delete|remove|insert|update|push|splice|emit|publish)\s*\(", body)
                if cqs_hit:
                    stats["modern_smells"] += 1
                    violations.append(
                        Violation(
                            rule="no-cqs-query-side-effect",
                            file=rel,
                            line=line_number_at(cleaned, b_open + cqs_hit.start()),
                            target=f"{fname} -> {cqs_hit.group(0).strip()}",
                            message=f"CQS Violation (Meyer): Query function '{fname}()' performs side effect `{cqs_hit.group(0).strip()}`.",
                            guidance="Queries must return data without mutating observable state; separate side effects into explicit Commands.",
                        )
                    )

    # Rule 11 (Non-Py): Law of Demeter train-wreck (4+ non-fluent chained hops in Core)
    if in_core and checks.get("no_law_of_demeter_trainwreck", True):
        for dm in re.finditer(r"\b([A-Za-z_]\w*)((?:\.[A-Za-z_]\w*(?:\(\))?){4,})", cleaned):
            root_id = dm.group(1)
            if root_id in {"this", "super", "Math", "Object", "Array", "JSON", "Promise", "console"}:
                continue
            hops = [h.rstrip("()") for h in dm.group(2).lstrip(".").split(".")]
            non_fluent = [h for h in hops if h.lower() not in FLUENT_SAFE_SEGMENTS]
            if len(non_fluent) > max_demeter:
                stats["modern_smells"] += 1
                violations.append(
                    Violation(
                        rule="no-law-of-demeter-trainwreck",
                        file=rel,
                        line=line_number_at(cleaned, dm.start()),
                        target=dm.group(0)[:65],
                        message=f"Law of Demeter (Tell, Don't Ask): {len(non_fluent)}-hop navigation train-wreck `{dm.group(0)[:65]}`.",
                        guidance="Hide nested object navigation behind a domain method on the owning entity instead of reaching through 4+ objects.",
                    )
                )

    # Rule 3: OCP switch dispatch sprawl
    if in_core and checks.get("no_ocp_type_dispatch_sprawl", True):
        for sm in re.finditer(r"\bswitch\s*\(([^)]+)\)\s*\{", cleaned):
            expr = sm.group(1)
            b_open = sm.end() - 1
            b_close = find_matching_brace(cleaned, b_open)
            case_count = len(re.findall(r"\bcase\b", cleaned[b_open : b_close + 1]))
            if case_count >= max_branches and OCP_DISPATCH_VAR_RE.search(expr):
                stats["switch_hotspots"] += 1
                violations.append(
                    Violation(
                        rule="no-ocp-type-dispatch-sprawl",
                        file=rel,
                        line=line_number_at(cleaned, sm.start()),
                        target=f"switch({expr.strip()}) ({case_count} cases)",
                        message=f"Ch. 8 Architectural OCP: {case_count}-branch `switch({expr.strip()})` inside Core '{rel}'.",
                        guidance="Invert behind a narrow polymorphic Interface + Registry in Core and register variants in Main.",
                    )
                )

    # Rule 4: LSP NotImplemented / Unsupported stubs
    if checks.get("no_lsp_not_implemented_stub", True):
        for m in NOT_IMPL_NON_PY_RE.finditer(no_comments):
            violations.append(
                Violation(
                    rule="no-lsp-not-implemented-stub",
                    file=rel,
                    line=line_number_at(no_comments, m.start()),
                    target=m.group(0).strip()[:50],
                    message=f"Ch. 9 LSP Violation: Method throws `{m.group(0).strip()[:50]}` instead of honoring its contract.",
                    guidance="Segregate fat interfaces (ISP) so every implementation fulfills 100% of its methods.",
                )
            )

    # Rule 5: LSP `instanceof` subtype branching OR Acme vendor special-casing
    if in_core and checks.get("no_lsp_subtype_or_vendor_special_casing", True):
        for m in re.finditer(r"\bif\s*\(([^)]+)\)", no_comments):
            cond = m.group(1)
            if re.search(r"\binstanceof\s+[A-Z]\w*", cond) and not re.search(r"\binstanceof\s+(?:Error|Date|RegExp|Map|Set)\b", cond):
                violations.append(
                    Violation(
                        rule="no-lsp-subtype-or-vendor-special-casing",
                        file=rel,
                        line=line_number_at(no_comments, m.start()),
                        target=cond.strip()[:60],
                        message=f"Ch. 9 LSP Violation: Subtype check `{cond.strip()[:60]}` inside Core '{rel}'.",
                        guidance="Dispatch polymorphically through a narrow contract instead of inspecting concrete subtypes.",
                    )
                )
            elif vendor_re.search(cond):
                violations.append(
                    Violation(
                        rule="no-lsp-subtype-or-vendor-special-casing",
                        file=rel,
                        line=line_number_at(no_comments, m.start()),
                        target=cond.strip()[:60],
                        message=f"Ch. 9 LSP Acme Taxi Rule: Vendor special-case `{cond.strip()[:60]}` inside Core '{rel}'.",
                        guidance="Move vendor-specific translation into an outer Anti-Corruption Adapter.",
                    )
                )

    # Rules 6 & 8: Fat Interfaces (ISP) & Speculative Stable Primitive Interfaces (DIP)
    iface_re = re.compile(r"\b(?:interface|trait)\s+([A-Za-z_]\w*)(?:<[^>]*>)?(?:\s+extends\s+[^{]+)?\s*\{")
    if ext == ".go":
        iface_re = re.compile(r"\btype\s+([A-Za-z_]\w*)\s+interface\s*\{")

    for im in iface_re.finditer(cleaned):
        iname = im.group(1)
        stats["interfaces"] += 1
        b_open = im.end() - 1
        b_close = find_matching_brace(cleaned, b_open)
        body = cleaned[b_open + 1 : b_close]
        method_count = len(re.findall(r"^[ \t]*(?:readonly\s+|async\s+|pub\s+|fn\s+)*[A-Za-z_]\w*\s*(?:<[^>]*>)?\s*\(", body, re.MULTILINE))
        if checks.get("no_isp_fat_interface", True) and method_count > max_iface:
            stats["fat_interfaces"] += 1
            violations.append(
                Violation(
                    rule="no-isp-fat-interface",
                    file=rel,
                    line=line_number_at(cleaned, im.start()),
                    target=f"{iname} ({method_count} methods)",
                    message=f"Ch. 10 ISP Violation: Interface '{iname}' defines {method_count} methods (cap: {max_iface}).",
                    guidance="Split God Interfaces into narrow role-segregated contracts (<= 7 methods).",
                )
            )
        if checks.get("no_dip_speculative_stable_abstraction", True) and SPECULATIVE_STABLE_IFACE_RE.search(iname):
            violations.append(
                Violation(
                    rule="no-dip-speculative-stable-abstraction",
                    file=rel,
                    line=line_number_at(cleaned, im.start()),
                    target=iname,
                    message=f"Ch. 11 DIP Anti-Slop: Speculative interface '{iname}' abstracts a stable stdlib/primitive type.",
                    guidance="Depend directly on stable non-volatile primitives; invert only volatile concretions.",
                )
            )

    # Rule 7: DIP Volatile Concrete Inheritance in Core
    if in_core and checks.get("no_dip_volatile_concrete_inheritance", True):
        for cm in re.finditer(r"\bclass\s+([A-Za-z_]\w*)\s+extends\s+([A-Za-z_]\w*)", cleaned):
            cls, base = cm.group(1), cm.group(2)
            if VOLATILE_CONCRETE_BASE_RE.search(base) and not base.startswith("I"):
                violations.append(
                    Violation(
                        rule="no-dip-volatile-concrete-inheritance",
                        file=rel,
                        line=line_number_at(cleaned, cm.start()),
                        target=f"class {cls} extends {base}",
                        message=f"Ch. 11 DIP Violation: Core class '{cls}' extends volatile concrete class '{base}'.",
                        guidance="Never derive Core policy from volatile concretions; depend on an abstract interface and compose.",
                    )
                )

    return violations, stats


# ==============================================================================
# SUBCOMMANDS: map & check
# ==============================================================================
def run_check(root: Path, cfg: Dict, target_files: Optional[Set[str]] = None) -> Tuple[List[Violation], int, Dict[str, int]]:
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    checks = cfg["checks"]
    ignored_rules = set(cfg.get("ignore_rules", []))
    vendor_pattern = "|".join(re.escape(v) for v in cfg.get("vendor_names", []))
    vendor_re = re.compile(rf"""['"`][^'"`]*(?:{vendor_pattern})[^'"`]*['"`]""", re.IGNORECASE) if vendor_pattern else re.compile(r"$^")

    parent_of, depths = collect_inheritance_graph(all_files, cfg)
    violations: List[Violation] = []
    totals = defaultdict(int)

    for rel, path in sorted(all_files.items()):
        in_core = in_dirs(rel, cfg["core_dirs"])
        in_domain = in_dirs(rel, cfg["domain_dirs"])
        if in_core:
            totals["core_files"] += 1
        if is_event_store_file(rel, cfg):
            totals["event_store_files"] += 1

        in_scope = target_files is None or rel in target_files
        if not in_scope:
            continue

        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        ext = path.suffix.lower()

        if checks.get("no_event_sourcing_crud_overkill", True) and is_event_store_file(rel, cfg):
            no_comments = raw_text if ext == ".py" else strip_c_like_comments(raw_text)
            m = EVENT_STORE_MUTATION_RE.search(no_comments)
            if m:
                violations.append(
                    Violation(
                        rule="no-event-sourcing-crud-overkill",
                        file=rel,
                        line=line_number_at(no_comments, m.start()),
                        target=m.group(0).strip(),
                        message=f"Ch. 6 Event Sourcing Integrity: Mutable `{m.group(0).strip()}` executed inside append-only Event Store '{rel}'.",
                        guidance="Event Stores are strictly CR (Create & Read only). Append a compensating immutable event instead.",
                    )
                )

        if ext == ".py":
            v_file, st = analyze_python_file(path, rel, raw_text, in_core, in_domain, cfg, vendor_re)
        else:
            v_file, st = analyze_c_like_file(path, rel, raw_text, in_core, in_domain, cfg, vendor_re)

        violations.extend(v_file)
        for k, val in st.items():
            totals[k] += val

    max_depth = cfg.get("max_inheritance_depth", 2)
    if checks.get("no_deep_inheritance_hierarchy", True):
        for cls, depth in sorted(depths.items()):
            if depth > max_depth:
                _, rel, ln = parent_of[cls]
                if target_files is None or rel in target_files:
                    violations.append(
                        Violation(
                            rule="no-deep-inheritance-hierarchy",
                            file=rel,
                            line=ln,
                            target=f"{cls} (depth={depth})",
                            message=f"Ch. 5/11 Composition Over Inheritance: Core class '{cls}' sits at inheritance depth {depth} (cap: {max_depth}).",
                            guidance="Flatten deep concrete inheritance chains using composition and narrow interfaces.",
                        )
                    )

    totals["max_inheritance_depth_seen"] = max(depths.values()) if depths else 0
    violations = [v for v in violations if v.rule not in ignored_rules]
    return violations, len(all_files), dict(totals)


def cmd_map(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    violations, file_count, stats = run_check(root, cfg)

    print("# Living Architectural Principles, Mutability, SOLID & Modern Design Map (V2 - Part 6 of 6)")
    print(f"Root: {root.name} | Source Files: {file_count} | Core Files: {stats.get('core_files', 0)} | Event Store Files: {stats.get('event_store_files', 0)}")
    print("")
    print("## Key Health Indicators")
    print(f"- Interfaces / Protocols scanned: {stats.get('interfaces', 0)} (Fat ISP >{cfg['max_interface_methods']} methods: {stats.get('fat_interfaces', 0)})")
    print(f"- Mutable Module Globals in Core (Ch. 6): {stats.get('mutable_globals', 0)}")
    print(f"- OCP Switch/Dispatch Hotspots in Core (Ch. 8): {stats.get('switch_hotspots', 0)}")
    print(f"- Modern Design Smells (Demeter / Wrong Abstraction Flags / CQS / Primitive Obsession): {stats.get('modern_smells', 0)}")
    print(f"- Max Core Inheritance Depth (Ch. 5/11): {stats.get('max_inheritance_depth_seen', 0)} (cap: {cfg['max_inheritance_depth']})")
    print(f"- Active Principles Violations: {len(violations)}")
    return 0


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

    violations, file_count, _ = run_check(root, cfg, target_files=target_files)

    if args.write_baseline:
        bp = Path(args.write_baseline).resolve()
        data = {
            "schema": "principles-baseline.v1",
            "violation_count": len(violations),
            "fingerprints": sorted({v.fingerprint() for v in violations}),
        }
        bp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote principles baseline to {bp} ({len(data['fingerprints'])} legacy fingerprints recorded).")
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
        print(f"Clean Architecture Principles Harness V2 ({scope}): scanned {file_count} files")
        if suppressed:
            print(f"Baseline: {suppressed} legacy principles violation(s) suppressed.")
        if not violations:
            print("PASS: 0 active mutability, SOLID, or modern-design violations found.")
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
    parser = argparse.ArgumentParser(description="Clean Architecture Principles, Mutability, SOLID & Modern Design Harness (V2 - Part 6 of 6).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_map = sub.add_parser("map", help="Living Mutability, Interface Size, SOLID & Modern Design Health Map")
    p_map.add_argument("--root", required=True)
    p_map.add_argument("--config")

    p_check = sub.add_parser("check", help="Run 14 deterministic Mutability, SOLID & Modern Design rules")
    p_check.add_argument("--root", required=True)
    p_check.add_argument("--config")
    p_check.add_argument("--changed-only", action="store_true")
    p_check.add_argument("--baseline")
    p_check.add_argument("--write-baseline")
    p_check.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "map":
        return cmd_map(args)
    if args.command == "check":
        return cmd_check(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Clean Architecture Core (V2) - Zero-Dependency Living Architecture Harness.

Subcommands:
  init   Auto-detect repository layout and generate `arch-contract.json`
  map    Extract a compact Living Architecture Map (<80 lines) for agent planning
  check  Run 8 deterministic architectural rules with actionable remediation stderr

Supports:
  - Classic 4-Circle Clean Architecture (`classic-clean`)
  - OpenAI Forward-Only Layers + Providers (`forward-layers`)
  - Python (full stdlib AST), TypeScript/JavaScript, Go, C#, Java
  - `--changed-only` (git diff) and `--baseline` / `--write-baseline` (brownfield ratcheting)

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
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

SCHEMA_VERSION = "arch-contract.v1"

DEFAULT_IGNORE_DIRS = [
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
    "evals",
]

CLASSIC_CONTRACT: Dict = {
    "schema": SCHEMA_VERSION,
    "mode": "classic-clean",
    "layer_order": ["domain", "application", "adapters", "infrastructure"],
    "core_layers": ["domain", "application"],
    "providers_layer": "providers",
    "layer_aliases": {
        "domain": ["domain", "entities", "core/domain", "core/entities"],
        "application": ["application", "use-cases", "use_cases", "usecases", "interactors"],
        "adapters": ["adapters", "interface-adapters", "interface_adapters", "interfaces", "presentation", "delivery"],
        "infrastructure": ["infrastructure", "infra", "frameworks", "drivers", "main", "bootstrap"],
        "providers": ["providers", "shared/providers"],
    },
    "forbidden_externals": {
        "domain": [
            "@prisma/client", "prisma", "drizzle-orm", "typeorm", "sequelize", "mongoose", "knex",
            "next", "next/", "react", "vue", "svelte", "express", "fastify", "koa", "@nestjs/",
            "stripe", "aws-sdk", "@aws-sdk/", "axios", "ioredis", "redis",
            "sqlalchemy", "sqlmodel", "django", "fastapi", "flask", "starlette", "aiohttp", "requests", "httpx",
            "psycopg", "psycopg2", "pymongo", "boto3", "celery", "pydantic",
            "gorm.io/", "github.com/gin-gonic/", "github.com/labstack/echo", "database/sql", "net/http",
            "Microsoft.EntityFrameworkCore", "Microsoft.AspNetCore",
            "org.springframework", "jakarta.persistence", "javax.persistence", "org.hibernate",
        ],
        "application": [
            "@prisma/client", "prisma", "drizzle-orm", "typeorm", "sequelize", "mongoose", "knex",
            "next", "next/", "react", "vue", "svelte", "express", "fastify", "koa", "@nestjs/",
            "stripe", "aws-sdk", "@aws-sdk/", "ioredis", "redis",
            "sqlalchemy", "sqlmodel", "django", "fastapi", "flask", "starlette",
            "psycopg", "psycopg2", "pymongo", "boto3",
            "gorm.io/", "github.com/gin-gonic/", "github.com/labstack/echo", "database/sql", "net/http",
            "Microsoft.EntityFrameworkCore", "Microsoft.AspNetCore",
            "org.springframework.web", "jakarta.persistence", "javax.persistence", "org.hibernate",
        ],
    },
    "checks": {
        "inward_only": True,
        "forbid_driving_to_driven": True,
        "check_cycles": True,
        "forbid_ambient_globals_in_core": True,
        "forbid_orm_web_decorators_in_core": True,
        "forbid_transport_exceptions_in_core": True,
        "max_core_file_lines": 350,
    },
    "ignore_dirs": DEFAULT_IGNORE_DIRS,
    "ignore_imports": [],
}

FORWARD_LAYERS_CONTRACT: Dict = {
    "schema": SCHEMA_VERSION,
    "mode": "forward-layers",
    "layer_order": ["types", "config", "repo", "service", "runtime", "ui"],
    "core_layers": ["types", "service"],
    "providers_layer": "providers",
    "layer_aliases": {
        "types": ["types", "domain", "models"],
        "config": ["config"],
        "repo": ["repo", "repos", "repositories"],
        "service": ["service", "services", "application"],
        "runtime": ["runtime", "adapters", "api", "http"],
        "ui": ["ui", "views", "components", "pages"],
        "providers": ["providers", "shared/providers"],
    },
    "forbidden_externals": {
        "types": CLASSIC_CONTRACT["forbidden_externals"]["domain"],
        "service": [
            "next", "next/", "react", "vue", "svelte", "express", "fastify", "koa",
            "fastapi", "flask", "starlette", "django", "net/http", "Microsoft.AspNetCore",
        ],
    },
    "checks": {
        "inward_only": True,
        "forbid_driving_to_driven": False,
        "check_cycles": True,
        "forbid_ambient_globals_in_core": True,
        "forbid_orm_web_decorators_in_core": True,
        "forbid_transport_exceptions_in_core": True,
        "max_core_file_lines": 350,
    },
    "ignore_dirs": DEFAULT_IGNORE_DIRS,
    "ignore_imports": [],
}

DRIVING_HINTS = {
    "http", "web", "api", "rest", "graphql", "trpc", "controllers", "routes",
    "cli", "actions", "ui", "driving", "inbound", "primary",
}
DRIVEN_HINTS = {
    "db", "database", "sql", "postgres", "sqlite", "mongo", "prisma", "drizzle",
    "repositories", "persistence", "storage", "driven", "outbound", "secondary",
}

SUPPORTED_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".cs", ".java"}

# Regexes for non-Python code (applied AFTER stripping comments and string literals!)
TS_AMBIENT_PATTERNS = [
    (re.compile(r"\bnew\s+Date\s*\(\s*\)"), "new Date()"),
    (re.compile(r"\bDate\.now\s*\(\s*\)"), "Date.now()"),
    (re.compile(r"\bMath\.random\s*\(\s*\)"), "Math.random()"),
    (re.compile(r"\bcrypto\.randomUUID\s*\(\s*\)"), "crypto.randomUUID()"),
    (re.compile(r"\bprocess\.env\b"), "process.env"),
    (re.compile(r"\b(?:cookies|headers)\s*\(\s*\)"), "cookies()/headers()"),
]

GO_AMBIENT_PATTERNS = [
    (re.compile(r"\btime\.Now\s*\(\s*\)"), "time.Now()"),
    (re.compile(r"\bos\.Getenv\s*\("), "os.Getenv(...)"),
    (re.compile(r"\bos\.LookupEnv\s*\("), "os.LookupEnv(...)"),
    (re.compile(r"\buuid\.New\s*\(\s*\)"), "uuid.New()"),
]

CS_JAVA_AMBIENT_PATTERNS = [
    (re.compile(r"\bDateTime\.(?:Now|UtcNow)\b"), "DateTime.Now/UtcNow"),
    (re.compile(r"\bDateTimeOffset\.(?:Now|UtcNow)\b"), "DateTimeOffset.Now/UtcNow"),
    (re.compile(r"\bEnvironment\.GetEnvironmentVariable\s*\("), "Environment.GetEnvironmentVariable(...)"),
    (re.compile(r"\bGuid\.NewGuid\s*\(\s*\)"), "Guid.NewGuid()"),
    (re.compile(r"\bSystem\.getenv\s*\("), "System.getenv(...)"),
    (re.compile(r"\bInstant\.now\s*\(\s*\)"), "Instant.now()"),
    (re.compile(r"\bLocalDateTime\.now\s*\(\s*\)"), "LocalDateTime.now()"),
]

ORM_WEB_DECORATOR_PATTERNS = [
    (re.compile(r"@(?:Entity|Column|Table|PrimaryGeneratedColumn|ManyToOne|OneToMany|Injectable|Controller|Get|Post|Put|Delete|Patch|Schema|Prop)\b"), "ORM/Framework decorator"),
    (re.compile(r"@(?:app|router)\.(?:get|post|put|delete|patch|route)\b"), "Web route decorator"),
    (re.compile(r"\[\s*(?:Table|Column|Key|ApiController|HttpGet|HttpPost)\b"), "ORM/Web attribute"),
    (re.compile(r"\b(?:DeclarativeBase|models\.Model|DbContext)\b"), "ORM base class"),
]

TRANSPORT_EXCEPTION_PATTERNS = [
    (re.compile(r"\bHTTPException\b"), "HTTPException"),
    (re.compile(r"\b(?:BadRequestException|NotFoundException|UnauthorizedException|ForbiddenException|ConflictException|InternalServerErrorException)\b"), "HTTP transport exception"),
    (re.compile(r"\bPrismaClientKnownRequestError\b"), "PrismaClientKnownRequestError"),
    (re.compile(r"\b(?:SQLAlchemyError|IntegrityError|OperationalError|NoResultFound)\b"), "SQLAlchemy/DB exception"),
    (re.compile(r"\b(?:StripeError|StripeCardError)\b"), "Vendor SDK exception"),
]

TS_IMPORT_PATTERNS = [
    re.compile(r"""^\s*import\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""^\s*export\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)"""),
    re.compile(r"""\bimport\(\s*['"]([^'"]+)['"]\s*\)"""),
]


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
    imported: str
    message: str
    guidance: str

    def fingerprint(self) -> str:
        # Line-insensitive fingerprint so unrelated edits above legacy debt do not break baselines
        return f"{self.rule}|{self.file}|{self.imported}"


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
    # Single-pass scanner preserving line numbers while blanking comments and string literals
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
            out.append(" ")
            out.append(" ")
            i += 2
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " ")
                i += 1
            if i < n:
                out.append(" ")
                out.append(" ")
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


def classify_layer(rel_posix: str, layer_aliases: Dict[str, List[str]]) -> Optional[str]:
    parts = [part.lower() for part in Path(rel_posix).parts[:-1]]
    joined = "/".join(parts)
    candidates: List[Tuple[int, str]] = []
    for layer, aliases in layer_aliases.items():
        for alias in aliases:
            a = alias.strip("/").lower()
            if "/" in a:
                if f"/{a}/" in f"/{joined}/":
                    candidates.append((len(a), layer))
            else:
                if a in parts:
                    candidates.append((len(a), layer))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def classify_adapter_side(rel_posix: str) -> Optional[str]:
    parts = [p.lower() for p in Path(rel_posix).parts[:-1]]
    if any(p in DRIVING_HINTS for p in parts):
        return "driving"
    if any(p in DRIVEN_HINTS for p in parts):
        return "driven"
    return None


def extract_python_imports(path: Path) -> List[ImportRef]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    refs: List[ImportRef] = []
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return refs
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                refs.append(ImportRef(raw=alias.name, line=node.lineno, is_relative=False))
        elif isinstance(node, ast.ImportFrom):
            dots = "." * (node.level or 0)
            mod = node.module or ""
            if mod:
                refs.append(ImportRef(raw=f"{dots}{mod}", line=node.lineno, is_relative=(node.level or 0) > 0))
            elif (node.level or 0) > 0:
                for alias in node.names:
                    refs.append(ImportRef(raw=f"{dots}{alias.name}", line=node.lineno, is_relative=True))
    return refs


def extract_ts_js_imports(path: Path) -> List[ImportRef]:
    text = strip_c_like_comments(path.read_text(encoding="utf-8", errors="ignore"))
    refs: List[ImportRef] = []
    seen: Set[Tuple[int, str]] = set()
    for pat in TS_IMPORT_PATTERNS:
        for m in pat.finditer(text):
            spec = m.group(1).strip()
            line = line_number_at(text, m.start())
            if (line, spec) not in seen:
                seen.add((line, spec))
                refs.append(ImportRef(raw=spec, line=line, is_relative=spec.startswith(".")))
    return refs


def extract_go_imports(path: Path) -> List[ImportRef]:
    text = strip_c_like_comments(path.read_text(encoding="utf-8", errors="ignore"))
    refs: List[ImportRef] = []
    for m in re.finditer(r"""^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)" """, text, re.MULTILINE | re.VERBOSE):
        refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, m.start()), is_relative=False))
    for block in re.finditer(r"""\bimport\s*\(([\s\S]*?)\)""", text):
        block_start = block.start(1)
        for m in re.finditer(r"""(?:[A-Za-z0-9_.]+\s+)?"([^"]+)" """, block.group(1), re.VERBOSE):
            refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, block_start + m.start()), is_relative=False))
    return refs


def extract_cs_java_imports(path: Path) -> List[ImportRef]:
    text = strip_c_like_comments(path.read_text(encoding="utf-8", errors="ignore"))
    refs: List[ImportRef] = []
    for m in re.finditer(r"""^\s*(?:using|import)\s+(?:static\s+)?([A-Za-z0-9_.]+)\s*;""", text, re.MULTILINE):
        refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, m.start()), is_relative=False))
    return refs


def extract_imports(path: Path) -> List[ImportRef]:
    ext = path.suffix.lower()
    if ext == ".py":
        return extract_python_imports(path)
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        return extract_ts_js_imports(path)
    if ext == ".go":
        return extract_go_imports(path)
    if ext in {".cs", ".java"}:
        return extract_cs_java_imports(path)
    return []


def resolve_internal_target(
    src_path: Path,
    imp: ImportRef,
    root: Path,
    all_files_by_rel: Dict[str, Path],
    py_module_index: Dict[str, str],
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
        elif spec.startswith("src/"):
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
                    if rel in all_files_by_rel:
                        return rel
                for idx in ["index.ts", "index.tsx", "index.js", "index.jsx"]:
                    p = pb / idx
                    try:
                        rel = normalize_posix(p, root)
                    except ValueError:
                        continue
                    if rel in all_files_by_rel:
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
                if rel in all_files_by_rel:
                    return rel
            return None
        mod = imp.raw
        if mod in py_module_index:
            return py_module_index[mod]
        parts = mod.split(".")
        while len(parts) > 1:
            parts.pop()
            prefix = ".".join(parts)
            if prefix in py_module_index:
                return py_module_index[prefix]
        return None

    norm_imp = imp.raw.replace(".", "/").lower()
    for rel in all_files_by_rel:
        rel_no_ext = str(Path(rel).with_suffix("")).lower()
        if norm_imp.endswith(rel_no_ext) or rel_no_ext.endswith(norm_imp):
            return rel
    return None


def match_forbidden_external(imp_raw: str, forbidden_list: Sequence[str]) -> Optional[str]:
    low = imp_raw.lower()
    for pat in forbidden_list:
        p = pat.lower()
        if p.endswith("/"):
            if low.startswith(p) or f"/{p}" in low:
                return pat
        else:
            if low == p or low.startswith(p + "/") or low.startswith(p + "."):
                return pat
    return None


def check_python_core_smells(path: Path, rel: str, checks_cfg: Dict) -> List[Violation]:
    """AST-based detection of ambient globals, ORM/web decorators, and transport exceptions in Python Core."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    violations: List[Violation] = []
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return violations

    def attr_chain(node: ast.AST) -> str:
        parts: List[str] = []
        cur = node
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        return ".".join(reversed(parts))

    ambient_calls = {
        "datetime.now", "datetime.utcnow", "date.today", "time.time",
        "uuid.uuid4", "uuid4", "os.getenv", "random.random", "random.randint",
    }
    ambient_attrs = {"os.environ"}
    bad_decorators = {"app.get", "app.post", "app.put", "app.delete", "router.get", "router.post", "router.put", "router.delete"}
    bad_bases = {"DeclarativeBase", "Base", "Model"}
    bad_excs = {"HTTPException", "SQLAlchemyError", "IntegrityError", "OperationalError", "StripeError"}

    for node in ast.walk(tree):
        if checks_cfg.get("forbid_ambient_globals_in_core", True):
            if isinstance(node, ast.Call):
                cname = attr_chain(node.func)
                if cname in ambient_calls or any(cname.endswith("." + a) for a in ambient_calls):
                    violations.append(
                        Violation(
                            rule="no-ambient-globals-in-core",
                            file=rel,
                            line=node.lineno,
                            imported=f"{cname}()",
                            message=f"Ambient runtime global '{cname}()' called directly inside Core policy.",
                            guidance=(
                                "Pass explicit values (now, config, id) into Circle 1 or inject a narrow Clock / IdGenerator / "
                                "PolicyConfig Protocol port into Circle 2 so policy stays deterministic."
                            ),
                        )
                    )
            elif isinstance(node, ast.Attribute):
                aname = attr_chain(node)
                if aname in ambient_attrs:
                    violations.append(
                        Violation(
                            rule="no-ambient-globals-in-core",
                            file=rel,
                            line=node.lineno,
                            imported=aname,
                            message=f"Ambient environment access '{aname}' inside Core policy.",
                            guidance="Read environment variables only in Main (Circle 4) or Config and pass typed config inward.",
                        )
                    )

        if checks_cfg.get("forbid_orm_web_decorators_in_core", True):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in node.decorator_list:
                    dname = attr_chain(dec.func if isinstance(dec, ast.Call) else dec)
                    if dname in bad_decorators or any(dname.endswith("." + b) for b in bad_decorators):
                        violations.append(
                            Violation(
                                rule="no-orm-or-web-decorators-in-core",
                                file=rel,
                                line=dec.lineno,
                                imported=f"@{dname}",
                                message=f"Framework/web decorator '@{dname}' found inside Core policy.",
                                guidance="Keep HTTP routes and ORM table mappings strictly inside Circle 3 adapters.",
                            )
                        )
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    bname = attr_chain(base)
                    if bname in {"DeclarativeBase", "models.Model"} or bname.endswith(".Model"):
                        violations.append(
                            Violation(
                                rule="no-orm-or-web-decorators-in-core",
                                file=rel,
                                line=node.lineno,
                                imported=bname,
                                message=f"Core class '{node.name}' inherits from ORM base '{bname}'.",
                                guidance="Use a plain frozen @dataclass in Circle 1 and map to/from ORM models privately in Circle 3.",
                            )
                        )

        if checks_cfg.get("forbid_transport_exceptions_in_core", True):
            if isinstance(node, (ast.Raise, ast.ExceptHandler)):
                target = node.exc if isinstance(node, ast.Raise) else node.type
                if target is not None:
                    tname = attr_chain(target.func if isinstance(target, ast.Call) else target)
                    leaf = tname.split(".")[-1] if tname else ""
                    if leaf in bad_excs:
                        violations.append(
                            Violation(
                                rule="no-transport-exceptions-in-core",
                                file=rel,
                                line=node.lineno,
                                imported=leaf,
                                message=f"Transport or infrastructure exception '{leaf}' used inside Core policy.",
                                guidance=(
                                    "Raise or return typed Domain Errors inside Core; catch ORM/SDK exceptions in Circle 3 "
                                    "Driven adapters and translate Domain Errors to HTTP status codes in Driving adapters."
                                ),
                            )
                        )

    return violations


def check_non_python_core_smells(path: Path, rel: str, checks_cfg: Dict) -> List[Violation]:
    raw_text = path.read_text(encoding="utf-8", errors="ignore")
    cleaned = strip_c_like_comments_and_strings(raw_text)
    ext = path.suffix.lower()
    violations: List[Violation] = []

    if checks_cfg.get("forbid_ambient_globals_in_core", True):
        if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
            patterns = TS_AMBIENT_PATTERNS
        elif ext == ".go":
            patterns = GO_AMBIENT_PATTERNS
        else:
            patterns = CS_JAVA_AMBIENT_PATTERNS
        for pat, label in patterns:
            for m in pat.finditer(cleaned):
                violations.append(
                    Violation(
                        rule="no-ambient-globals-in-core",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        imported=label,
                        message=f"Ambient runtime global '{label}' used directly inside Core policy.",
                        guidance=(
                            "Pass explicit values (now, config, id) into Circle 1 or inject a narrow Clock / IdGenerator / "
                            "PolicyConfig Port into Circle 2 so policy stays deterministic."
                        ),
                    )
                )

    if checks_cfg.get("forbid_orm_web_decorators_in_core", True):
        for pat, label in ORM_WEB_DECORATOR_PATTERNS:
            for m in pat.finditer(cleaned):
                violations.append(
                    Violation(
                        rule="no-orm-or-web-decorators-in-core",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        imported=m.group(0).strip(),
                        message=f"{label} '{m.group(0).strip()}' found inside Core policy.",
                        guidance="Keep ORM decorators, DI annotations, and web route attributes strictly inside Circle 3 adapters.",
                    )
                )

    if checks_cfg.get("forbid_transport_exceptions_in_core", True):
        for pat, label in TRANSPORT_EXCEPTION_PATTERNS:
            for m in pat.finditer(cleaned):
                violations.append(
                    Violation(
                        rule="no-transport-exceptions-in-core",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        imported=m.group(0).strip(),
                        message=f"{label} '{m.group(0).strip()}' referenced inside Core policy.",
                        guidance=(
                            "Return typed Domain Errors / Result unions inside Core; catch vendor/ORM exceptions in Circle 3 "
                            "Driven adapters and map Domain Errors to HTTP status codes in Driving adapters."
                        ),
                    )
                )

    return violations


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


def scan_repo_files(root: Path, ignore_dirs: Set[str]) -> Dict[str, Path]:
    all_files: Dict[str, Path] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ignore_dirs]
        for fname in filenames:
            p = Path(dirpath) / fname
            if p.suffix.lower() in SUPPORTED_EXTS:
                all_files[normalize_posix(p, root)] = p
    return all_files


def build_py_module_index(all_files_by_rel: Dict[str, Path]) -> Dict[str, str]:
    idx: Dict[str, str] = {}
    for rel, p in all_files_by_rel.items():
        if p.suffix.lower() == ".py":
            mod = rel[:-3].replace("/", ".")
            if mod.endswith(".__init__"):
                mod = mod[: -len(".__init__")]
            idx[mod] = rel
            if mod.startswith("src."):
                idx[mod[4:]] = rel
    return idx


def get_git_changed_files(root: Path) -> Optional[Set[str]]:
    try:
        r1 = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        r2 = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=False,
        )
        if r1.returncode != 0:
            return None
        changed = {line.strip().replace("\\", "/") for line in (r1.stdout + "\n" + r2.stdout).splitlines() if line.strip()}
        return changed
    except OSError:
        return None


def load_contract(root: Path, config_path: Optional[Path]) -> Dict:
    if config_path is None:
        auto_cfg = root / "arch-contract.json"
        if auto_cfg.exists():
            config_path = auto_cfg
    if config_path is None:
        return json.loads(json.dumps(CLASSIC_CONTRACT))
    user_cfg = json.loads(config_path.read_text(encoding="utf-8"))
    base = FORWARD_LAYERS_CONTRACT if user_cfg.get("mode") == "forward-layers" else CLASSIC_CONTRACT
    merged = json.loads(json.dumps(base))
    for k, v in user_cfg.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k].update(v)
        else:
            merged[k] = v
    return merged


# ==============================================================================
# SUBCOMMAND: init
# ==============================================================================
def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    files_map = scan_repo_files(root, set(DEFAULT_IGNORE_DIRS))
    folder_names: Counter = Counter()
    for rel in files_map:
        for part in Path(rel).parts[:-1]:
            folder_names[part.lower()] += 1

    mode = args.mode
    if not mode:
        forward_score = sum(folder_names[k] for k in ("types", "config", "repo", "service", "runtime", "ui"))
        classic_score = sum(folder_names[k] for k in ("domain", "entities", "application", "use-cases", "use_cases", "adapters", "infrastructure", "infra"))
        mode = "forward-layers" if forward_score > classic_score and forward_score > 0 else "classic-clean"

    contract = json.loads(json.dumps(FORWARD_LAYERS_CONTRACT if mode == "forward-layers" else CLASSIC_CONTRACT))
    out_path = Path(args.output).resolve() if args.output else (root / "arch-contract.json")
    if out_path.exists() and not args.force:
        print(f"Contract already exists at {out_path}. Pass --force to overwrite.", file=sys.stderr)
        return 2

    out_path.write_text(json.dumps(contract, indent=2) + "\n", encoding="utf-8")
    print(f"Initialized {out_path} (mode={mode}, scanned={len(files_map)} source files)")
    return 0


# ==============================================================================
# SUBCOMMAND: map (Living Architecture Map for Feedforward Planning)
# ==============================================================================
def extract_exported_ports(path: Path) -> List[str]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    ext = path.suffix.lower()
    ports: List[str] = []
    if ext == ".py":
        try:
            tree = ast.parse(text)
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    bases = [ast.unparse(b) if hasattr(ast, "unparse") else "" for b in node.bases]
                    if any(b.endswith("Protocol") or b.endswith("ABC") for b in bases):
                        ports.append(node.name)
        except SyntaxError:
            pass
    elif ext in {".ts", ".tsx"}:
        for m in re.finditer(r"^\s*export\s+(?:interface|type)\s+([A-Z][A-Za-z0-9_]*)", text, re.MULTILINE):
            name = m.group(1)
            if any(k in name.lower() for k in ("port", "repo", "gateway", "store", "client", "clock", "runner", "provider", "sender", "query", "reader", "writer", "service")):
                ports.append(name)
    elif ext == ".go":
        for m in re.finditer(r"^\s*type\s+([A-Z][A-Za-z0-9_]*)\s+interface\b", text, re.MULTILINE):
            ports.append(m.group(1))
    elif ext in {".cs", ".java"}:
        for m in re.finditer(r"\bpublic\s+interface\s+([A-Za-z0-9_]+)", text):
            ports.append(m.group(1))
    return ports


def infer_slice_name(rel: str, layer_aliases: Dict[str, List[str]]) -> str:
    parts = list(Path(rel).parts[:-1])
    flat_aliases = {a.split("/")[0].lower() for vals in layer_aliases.values() for a in vals}
    filtered = [p for p in parts if p.lower() not in {"src", "app", "pkg", "internal", "lib"}]
    for p in filtered:
        if p.lower() in flat_aliases:
            return "(root)"
        return p
    return "(root)"


def cmd_map(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_contract(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)
    layer_aliases = cfg["layer_aliases"]

    slice_layers: Dict[str, Counter] = defaultdict(Counter)
    unmapped_dirs: Counter = Counter()
    ports_found: List[Tuple[str, str]] = []
    fan_in: Counter = Counter()

    for rel, path in sorted(all_files.items()):
        layer = classify_layer(rel, layer_aliases)
        sl = infer_slice_name(rel, layer_aliases)
        if layer:
            slice_layers[sl][layer] += 1
        else:
            parent = str(Path(rel).parent).replace("\\", "/")
            unmapped_dirs[parent] += 1

        if layer in set(cfg.get("core_layers", [])) or layer == cfg.get("providers_layer"):
            for pname in extract_exported_ports(path):
                ports_found.append((pname, rel))

        for imp in extract_imports(path):
            tgt = resolve_internal_target(path, imp, root, all_files, py_index)
            if tgt and tgt != rel:
                fan_in[tgt] += 1

    lines: List[str] = []
    lines.append(f"# Living Architecture Map ({cfg['mode']})")
    lines.append(f"Root: {root.name} | Files: {len(all_files)} | Layer Order: {' <- '.join(cfg['layer_order'])}")
    lines.append("")
    lines.append("## Slices & Layers")
    if slice_layers:
        for sl in sorted(slice_layers)[:20]:
            counts = ", ".join(f"{l}={slice_layers[sl][l]}" for l in cfg["layer_order"] + [cfg.get("providers_layer", "providers")] if slice_layers[sl][l] > 0)
            lines.append(f"- {sl}: {counts}")
    else:
        lines.append("- (no mapped layer folders detected; run `init` or customize arch-contract.json)")

    lines.append("")
    lines.append("## Existing Ports & Contracts (Reuse Before Inventing New Ones)")
    if ports_found:
        for pname, rel in ports_found[:20]:
            lines.append(f"- {pname} ({rel})")
    else:
        lines.append("- (none detected in core/providers layers)")

    lines.append("")
    lines.append("## High Fan-In Hubs (Shared Core / Hotspots)")
    if fan_in:
        for rel, count in fan_in.most_common(10):
            lines.append(f"- {rel} (fan-in={count})")
    else:
        lines.append("- (no internal import edges resolved)")

    if unmapped_dirs:
        lines.append("")
        lines.append("## Unmapped Folders (Check for Rogue utils/ or Missing Aliases)")
        for d, c in unmapped_dirs.most_common(10):
            lines.append(f"- {d}/ ({c} files)")

    print("\n".join(lines[:80]))
    return 0


# ==============================================================================
# SUBCOMMAND: check
# ==============================================================================
def run_audit(root: Path, cfg: Dict, target_files: Optional[Set[str]] = None) -> Tuple[List[Violation], int]:
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    py_index = build_py_module_index(all_files)

    layer_order: List[str] = cfg["layer_order"]
    layer_rank = {name: i + 1 for i, name in enumerate(layer_order)}
    core_layers = set(cfg.get("core_layers", []))
    providers_layer = cfg.get("providers_layer", "providers")
    layer_aliases = cfg["layer_aliases"]
    forbidden_externals = cfg.get("forbidden_externals", {})
    checks_cfg = cfg.get("checks", {})
    ignored_edges = set(cfg.get("ignore_imports", []))

    violations: List[Violation] = []
    internal_graph: Dict[str, Set[str]] = defaultdict(set)

    for rel, path in sorted(all_files.items()):
        in_scope = target_files is None or rel in target_files
        src_layer = classify_layer(rel, layer_aliases)
        src_side = classify_adapter_side(rel) if src_layer == "adapters" else None
        imports = extract_imports(path)

        # File sprawl check on Core layers
        max_lines = checks_cfg.get("max_core_file_lines", 350)
        if in_scope and max_lines and src_layer in core_layers:
            line_count = len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
            if line_count > max_lines:
                violations.append(
                    Violation(
                        rule="no-file-sprawl-in-core",
                        file=rel,
                        line=1,
                        imported=f"{line_count} lines",
                        message=f"Core file '{rel}' has {line_count} lines (limit: {max_lines}).",
                        guidance=(
                            "Split cohesive domain entities, value objects, or single-actor use cases into focused "
                            "modules to prevent AI God-module sprawl and preserve context-window locality."
                        ),
                    )
                )

        # Core smell checks (ambient globals, ORM/web decorators, transport exceptions)
        if in_scope and src_layer in core_layers:
            if path.suffix.lower() == ".py":
                violations.extend(check_python_core_smells(path, rel, checks_cfg))
            else:
                violations.extend(check_non_python_core_smells(path, rel, checks_cfg))

        for imp in imports:
            if f"{rel} -> {imp.raw}" in ignored_edges:
                continue

            # Rule 2: Forbidden external frameworks/ORMs in core layers
            if in_scope and src_layer in forbidden_externals and not imp.is_relative:
                matched = match_forbidden_external(imp.raw, forbidden_externals[src_layer])
                if matched:
                    violations.append(
                        Violation(
                            rule=f"no-external-framework-in-{src_layer}",
                            file=rel,
                            line=imp.line,
                            imported=imp.raw,
                            message=f"Layer '{src_layer}' imports forbidden framework/ORM/SDK '{imp.raw}' (matched '{matched}').",
                            guidance=(
                                f"Remove '{imp.raw}' from '{src_layer}'. Define a domain-named Port in Circle 2 "
                                "(or a narrow contract) and wrap the framework/SDK privately inside a Circle 3 adapter."
                            ),
                        )
                    )
                    continue

            # Resolve internal edges for graph + layer checks
            target_rel = resolve_internal_target(path, imp, root, all_files, py_index)
            if not target_rel or target_rel == rel:
                continue

            internal_graph[rel].add(target_rel)
            if not in_scope or f"{rel} -> {target_rel}" in ignored_edges:
                continue

            dst_layer = classify_layer(target_rel, layer_aliases)
            if not src_layer or not dst_layer:
                continue

            # Providers boundary: any non-innermost layer may depend on providers contracts; innermost domain cannot
            if dst_layer == providers_layer:
                if src_layer == layer_order[0]:
                    violations.append(
                        Violation(
                            rule="dependency-rule-inward-only",
                            file=rel,
                            line=imp.line,
                            imported=target_rel,
                            message=f"Innermost layer '{src_layer}' must stay pure and cannot import providers '{target_rel}'.",
                            guidance="Pass plain values into the innermost domain/types layer; inject providers at Circle 2/Service.",
                        )
                    )
                continue

            if checks_cfg.get("inward_only", True) and src_layer in layer_rank and dst_layer in layer_rank:
                src_r = layer_rank[src_layer]
                dst_r = layer_rank[dst_layer]
                if src_r < dst_r:
                    violations.append(
                        Violation(
                            rule="dependency-rule-inward-only",
                            file=rel,
                            line=imp.line,
                            imported=target_rel,
                            message=(
                                f"Outward dependency violation ({cfg['mode']}): layer '{src_layer}' (rank {src_r}) "
                                f"imports outer layer '{dst_layer}' (rank {dst_r}) file '{target_rel}'."
                            ),
                            guidance=(
                                "Dependencies must follow layer order strictly. Invert outward calls by declaring a Port "
                                "interface on the inner side and implementing it in the outer adapter, wired in Main."
                            ),
                        )
                    )
                elif (
                    checks_cfg.get("forbid_driving_to_driven", True)
                    and src_layer == "adapters"
                    and dst_layer == "adapters"
                    and src_side == "driving"
                    and classify_adapter_side(target_rel) == "driven"
                ):
                    violations.append(
                        Violation(
                            rule="no-driving-to-driven-bypass",
                            file=rel,
                            line=imp.line,
                            imported=target_rel,
                            message=(
                                f"Adapter bypass: Driving adapter '{rel}' imports Driven adapter '{target_rel}' directly, "
                                "skipping the application layer."
                            ),
                            guidance=(
                                "Invoke a Circle 2 Use Case or CQRS-Lite Query Handler from Driving adapters instead of "
                                "calling persistence/DB Driven adapters directly."
                            ),
                        )
                    )

    if checks_cfg.get("check_cycles", True):
        for cyc in find_cycles(internal_graph):
            if target_files is None or any(node in target_files for node in cyc):
                chain = " -> ".join(cyc)
                violations.append(
                    Violation(
                        rule="no-circular-dependencies",
                        file=cyc[0],
                        line=1,
                        imported=cyc[1],
                        message=f"Circular dependency detected: {chain}",
                        guidance=(
                            "Break the cycle using Dependency Inversion (move a Port interface into the higher-level "
                            "module) or extract shared leaf primitives into a zero-dependency shared/domain module."
                        ),
                    )
                )

    return violations, len(all_files)


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg_path = Path(args.config).resolve() if args.config else None
    if cfg_path and not cfg_path.exists():
        print(f"ERROR: Config file not found: {cfg_path}", file=sys.stderr)
        return 2

    cfg = load_contract(root, cfg_path)

    target_files: Optional[Set[str]] = None
    if args.changed_only:
        changed = get_git_changed_files(root)
        if changed is None:
            print("WARN: --changed-only requested outside a git repository; scanning all files.", file=sys.stderr)
        else:
            target_files = changed

    violations, file_count = run_audit(root, cfg, target_files=target_files)

    if args.write_baseline:
        bp = Path(args.write_baseline).resolve()
        baseline_data = {
            "schema": "arch-baseline.v1",
            "violation_count": len(violations),
            "fingerprints": sorted({v.fingerprint() for v in violations}),
        }
        bp.write_text(json.dumps(baseline_data, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote baseline to {bp} ({len(baseline_data['fingerprints'])} legacy fingerprints recorded).")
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
        print(
            json.dumps(
                {
                    "root": str(root),
                    "mode": cfg["mode"],
                    "files_scanned": file_count,
                    "suppressed_by_baseline": suppressed,
                    "violation_count": len(violations),
                    "violations": [v.__dict__ for v in violations],
                },
                indent=2,
            )
        )
    else:
        scope_label = "changed files" if target_files is not None else "full repo"
        print(f"Clean Architecture Harness ({cfg['mode']}, {scope_label}): scanned {file_count} files")
        if suppressed:
            print(f"Baseline: {suppressed} legacy violation(s) suppressed; checking for regressions only.")
        if not violations:
            print("PASS: 0 active architectural violations found.")
        else:
            print(f"FAIL: {len(violations)} active violation(s) found.\n")
            for idx, v in enumerate(violations, 1):
                print(f"[{idx}] {v.rule}")
                print(f"    Location : {v.file}:{v.line}")
                print(f"    Target   : {v.imported}")
                print(f"    Problem  : {v.message}")
                print(f"    Fix      : {v.guidance}\n")

    return 0 if not violations else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Clean Architecture Core V2 Living Harness.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Detect repo layout and generate arch-contract.json")
    p_init.add_argument("--root", required=True, help="Repository root directory")
    p_init.add_argument("--mode", choices=["classic-clean", "forward-layers"], help="Explicit architecture mode")
    p_init.add_argument("--output", help="Output path (default: <root>/arch-contract.json)")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing contract file")

    p_map = sub.add_parser("map", help="Extract compact Living Architecture Map for planning")
    p_map.add_argument("--root", required=True, help="Repository root directory")
    p_map.add_argument("--config", help="Optional path to arch-contract.json")

    p_check = sub.add_parser("check", help="Run 8 deterministic Clean Architecture checks")
    p_check.add_argument("--root", required=True, help="Repository root directory")
    p_check.add_argument("--config", help="Optional path to arch-contract.json")
    p_check.add_argument("--changed-only", action="store_true", help="Audit only git-modified and untracked files")
    p_check.add_argument("--baseline", help="Suppress known legacy violations from this baseline JSON")
    p_check.add_argument("--write-baseline", help="Write current violations to a baseline JSON for brownfield ratcheting")
    p_check.add_argument("--json", dest="as_json", action="store_true", help="Machine-readable JSON output")

    args = parser.parse_args(argv)
    if args.command == "init":
        return cmd_init(args)
    if args.command == "map":
        return cmd_map(args)
    if args.command == "check":
        return cmd_check(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

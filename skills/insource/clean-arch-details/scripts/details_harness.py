#!/usr/bin/env python3
"""
Clean Architecture Details (V2 - Part 4 of 6) - Zero-Dependency Volatile-Details Isolation,
Framework Marriage Audit, Bounded Safety Constraints (NASA Power of 10 + TigerStyle)
& Architectural Spike Hygiene Harness.

Subcommands:
  map             Living Details, Seams, Spikes & Constraint Risk Map (<80 lines)
  marriage-audit  Ch. 32 Asymmetric Marriage Auditor (DATED_CLEAN | DELIBERATE_MARRIAGE_ADR | ACCIDENTAL_MARRIAGE)
  check           Enforce 16 deterministic rules:
                    Group A - Detail Isolation (Ch. 26, 29, 30, 31, 32 + 2026 LLM SDKs):
                      1.  no-database-or-orm-in-core
                      2.  no-web-or-ui-delivery-in-core
                      3.  no-framework-inheritance-or-decorators-in-core
                      4.  no-accidental-framework-marriage
                      5.  no-service-locator-or-di-container-in-core
                      6.  no-scattered-composition-outside-main
                      7.  no-scattered-env-or-platform-conditionals
                      8.  no-embedded-hardware-or-os-leak-in-software
                      9.  no-raw-llm-or-vendor-sdk-sprawl
                      10. no-main-imported-by-app
                    Group B - NASA Power of 10 / TigerStyle Bounded Safety & Spike Hygiene:
                      11. no-unbounded-recursion
                      12. no-unbounded-loops
                      13. no-unbounded-dynamic-alloc-or-eval
                      14. no-unchecked-errors-or-warning-suppressions
                      15. no-oversized-unverifiable-function
                      16. no-spike-code-imported-by-production

Supports TypeScript/JavaScript, Python (full stdlib AST + tokenize), Go, Rust, C#, Java, and C/C++.

Exit codes:
  0 = Clean (0 active violations / 0 accidental marriages)
  1 = Violations or accidental marriages detected
  2 = Configuration / usage error
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import subprocess
import sys
import tokenize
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

DEFAULT_DETAILS_CONFIG: Dict = {
    "schema": "details-contract.v1",
    "core_dirs": ["domain", "entities", "application", "use-cases", "use_cases", "usecases", "software"],
    "adapter_dirs": ["adapters", "interface-adapters", "delivery", "plugins", "hal", "osal", "pal", "firmware"],
    "main_dirs": ["main", "bootstrap", "composition", "cmd"],
    "config_dirs": ["config", "settings"],
    "spike_dirs": ["spikes", "spike", "prototypes", "experiments"],
    "llm_adapter_dirs": ["adapters/llm", "adapters/ai", "ai-adapter", "llm-adapter"],
    "max_adapter_files_per_vendor": 2,
    "max_function_lines": 70,
    "deliberate_marriages": [],
    "checks": {
        "no_database_or_orm_in_core": True,
        "no_web_or_ui_delivery_in_core": True,
        "no_framework_inheritance_or_decorators_in_core": True,
        "no_accidental_framework_marriage": True,
        "no_service_locator_or_di_container_in_core": True,
        "no_scattered_composition_outside_main": True,
        "no_scattered_env_or_platform_conditionals": True,
        "no_embedded_hardware_or_os_leak_in_software": True,
        "no_raw_llm_or_vendor_sdk_sprawl": True,
        "no_main_imported_by_app": True,
        "no_unbounded_recursion": True,
        "no_unbounded_loops": True,
        "no_unbounded_dynamic_alloc_or_eval": True,
        "no_unchecked_errors_or_warning_suppressions": True,
        "no_oversized_unverifiable_function": True,
        "no_spike_code_imported_by_production": True,
    },
    "ignore_dirs": sorted(DEFAULT_IGNORE_DIRS),
    "ignore_rules": [],
}

SUPPORTED_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".go", ".rs", ".cs", ".java", ".c", ".h", ".cpp", ".hpp", ".cc",
}

SYSTEMS_EXTS = {".c", ".h", ".cpp", ".hpp", ".cc"}

VENDOR_CATALOG: Dict[str, List[str]] = {
    "database-orm": [
        "@prisma/client", "prisma", "drizzle-orm", "typeorm", "sequelize", "mongoose", "knex", "pg", "mysql2", "better-sqlite3",
        "pocketbase", "cassandra-driver", "cassandra", "scylladb", "@clickhouse/client", "clickhouse_connect",
        "sqlalchemy", "sqlmodel", "psycopg", "psycopg2", "pymongo", "motor", "peewee", "tortoise", "django.db",
        "gorm.io/", "database/sql", "github.com/jackc/pgx", "github.com/gocql/gocql",
        "Microsoft.EntityFrameworkCore", "Dapper", "org.hibernate", "jakarta.persistence", "javax.persistence", "sqlx", "diesel",
    ],
    "web-ui": [
        "next", "next/", "react", "react-dom", "vue", "svelte", "@angular/", "express", "fastify", "koa", "hono", "@nestjs/",
        "fastapi", "starlette", "flask", "django.http", "django.views", "aiohttp.web",
        "net/http", "github.com/gin-gonic/", "github.com/labstack/echo", "github.com/gofiber/",
        "Microsoft.AspNetCore", "org.springframework.web", "axum", "actix_web",
    ],
    "llm-ai-sdk": [
        "openai", "@anthropic-ai/sdk", "anthropic", "@google/genai", "google.genai", "google-generativeai",
        "langchain", "@langchain/", "langgraph", "crewai", "autogen", "pyautogen", "pydantic_ai",
        "llama_index", "llamaindex", "@mastra/", "ai", "@ai-sdk/", "cohere", "mistralai",
    ],
    "cloud-vendor": [
        "stripe", "@lemonsqueezy/", "boto3", "botocore", "@aws-sdk/", "aws-sdk", "@supabase/", "supabase",
        "firebase", "firebase-admin", "@cloudflare/", "resend", "nodemailer", "twilio", "ioredis", "redis",
    ],
    "di-container": [
        "inversify", "tsyringe", "typedi", "awilix", "dependency_injector", "punq", "inject",
        "org.springframework.beans", "org.springframework.context", "Microsoft.Extensions.DependencyInjection",
    ],
    "embedded-os-hw": [
        "freertos.h", "task.h", "semphr.h", "queue.h", "avr/io.h", "avr/interrupt.h",
        "stm32", "esp_err.h", "driver/gpio.h", "driver/uart.h", "pthread.h", "windows.h", "acmetypes.h",
    ],
}

TS_IMPORT_PATTERNS = [
    re.compile(r"""^\s*import\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""^\s*export\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)['"]([^'"]+)['"]""", re.MULTILINE),
    re.compile(r"""\brequire\(\s*['"]([^'"]+)['"]\s*\)"""),
]

RAW_SQL_PATTERNS = [
    re.compile(r"""\bSELECT\s+[\w*,.\s]+\s+FROM\s+\w+""", re.IGNORECASE),
    re.compile(r"""\bINSERT\s+INTO\s+\w+""", re.IGNORECASE),
    re.compile(r"""\bUPDATE\s+\w+\s+SET\s+""", re.IGNORECASE),
    re.compile(r"""\bDELETE\s+FROM\s+\w+""", re.IGNORECASE),
]

FRAMEWORK_DECORATOR_OR_BASE_NON_PY = [
    (re.compile(r"@(?:Entity|Table|Column|PrimaryGeneratedColumn|Injectable|Inject|Autowired|Component|Service|Repository|Controller|RestController|Get|Post|Put|Delete|Patch)\b"), "Framework decorator/annotation"),
    (re.compile(r"\bextends\s+(?:Model|BaseEntity|Controller|Component|Service)\b"), "Framework base-class inheritance"),
    (re.compile(r"\[\s*(?:ApiController|Table|Column|HttpGet|HttpPost)\b"), "Framework attribute"),
]

SERVICE_LOCATOR_PATTERNS_NON_PY = [
    (re.compile(r"\b(?:container|injector|ioc|di)\s*\.\s*(?:resolve|get|getService)\s*\("), "DI container/Service Locator call"),
    (re.compile(r"\bServiceLocator\s*\."), "ServiceLocator call"),
    (re.compile(r"\bgetService\s*\("), "getService() locator"),
    (re.compile(r"@(?:Injectable|Inject|Autowired)\b"), "DI framework annotation in Core"),
]

SCATTERED_CLIENT_NEW_PATTERNS = [
    (re.compile(r"\bnew\s+PrismaClient\s*\("), "new PrismaClient()"),
    (re.compile(r"\bnew\s+PocketBase\s*\("), "new PocketBase()"),
    (re.compile(r"\bnew\s+Stripe\s*\("), "new Stripe()"),
    (re.compile(r"\bnew\s+OpenAI\s*\("), "new OpenAI()"),
    (re.compile(r"\bnew\s+Anthropic\s*\("), "new Anthropic()"),
    (re.compile(r"\bnew\s+GoogleGenAI\s*\("), "new GoogleGenAI()"),
    (re.compile(r"\bnew\s+(?:S3Client|DynamoDBClient|Redis|Pool)\s*\("), "new Cloud/DB Client()"),
    (re.compile(r"\bcreateClient\s*\("), "createClient()"),
    (re.compile(r"\bcreate_engine\s*\("), "create_engine()"),
    (re.compile(r"\bcreate_async_engine\s*\("), "create_async_engine()"),
    (re.compile(r"\bboto3\s*\.\s*client\s*\("), "boto3.client()"),
    (re.compile(r"\bOpenAI\s*\("), "OpenAI()"),
    (re.compile(r"\bAnthropic\s*\("), "Anthropic()"),
]

ENV_CONDITIONAL_PATTERNS_NON_PY = [
    (re.compile(r"\bprocess\.env\b"), "process.env"),
    (re.compile(r"\bimport\.meta\.env\b"), "import.meta.env"),
    (re.compile(r"\bos\.Getenv\s*\("), "os.Getenv()"),
    (re.compile(r"\bEnvironment\.GetEnvironmentVariable\s*\("), "Environment.GetEnvironmentVariable()"),
    (re.compile(r"\bSystem\.getenv\s*\("), "System.getenv()"),
]

C_IFDEF_RE = re.compile(r"^\s*#\s*(?:ifdef|ifndef|if\s+defined)\s+([A-Za-z0-9_]+)", re.MULTILINE)

EMBEDDED_HW_OS_SYMBOLS = [
    (re.compile(r"\bISR\s*\("), "Hardware ISR() interrupt macro"),
    (re.compile(r"\b(?:SBUF0|TI_0|PORTB|DDRB|PINB|GPIO_[A-Z0-9_]+|HAL_GPIO_[A-Za-z0-9_]+)\b"), "Direct hardware register / GPIO call"),
    (re.compile(r"\b(?:xTaskCreate|vTaskDelay|xSemaphoreTake|xQueueSend|pthread_create)\s*\("), "Direct RTOS/OS concurrency API"),
]

WEB_RUNTIME_CALLS_NON_PY = [
    (re.compile(r"\b(?:cookies|headers|revalidatePath|revalidateTag|redirect)\s*\("), "Next.js web runtime call"),
    (re.compile(r"\b(?:NextRequest|NextResponse|FormData)\b"), "Web transport object"),
]

# NASA Power of 10 / TigerStyle patterns
DEPTH_BOUND_HINT_RE = re.compile(r"\b(?:max_?depth|depth_?limit|remaining_?depth|maxDepth|depthLimit|remainingDepth|depth\s*<=|depth\s*>=|depth\s*<|depth\s*>)\b", re.IGNORECASE)
LOOP_BOUND_HINT_RE = re.compile(r"\b(?:max_?(?:iter|iters|iterations|steps|retries|attempts|loops|count)|maxIter|maxIterations|maxSteps|maxRetries|maxAttempts|MAX_(?:ITER|STEPS|RETRIES|ATTEMPTS|LOOPS|DEPTH))\b", re.IGNORECASE)

WARNING_SUPPRESSION_PATTERNS = [
    (re.compile(r"@ts-ignore\b"), "@ts-ignore"),
    (re.compile(r"@ts-nocheck\b"), "@ts-nocheck"),
    (re.compile(r"eslint-disable(?!-next-line\s+[\w/-]+\s+--\s+\S)"), "unjustified eslint-disable"),
    (re.compile(r"#\s*type:\s*ignore\s*(?:$|\n)"), "bare # type: ignore"),
    (re.compile(r"#\s*noqa\s*(?:$|\n)"), "bare # noqa"),
    (re.compile(r"#\s*pragma\s+warning\s+disable\b"), "#pragma warning disable"),
]

EMPTY_CATCH_NON_PY = re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}")
DYNAMIC_EVAL_NON_PY = [
    (re.compile(r"\beval\s*\("), "eval()"),
    (re.compile(r"\bnew\s+Function\s*\("), "new Function()"),
]
C_HEAP_ALLOC_RE = re.compile(r"\b(?:malloc|calloc|realloc)\s*\(|\bnew\s+[A-Za-z_]\w*\s*(?:\[|\()")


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


def strip_python_comments_and_strings(text: str) -> str:
    lines = text.splitlines(keepends=True)
    chars = [list(line) for line in lines]
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                (srow, scol), (erow, ecol) = tok.start, tok.end
                for r in range(srow - 1, erow):
                    if r >= len(chars):
                        break
                    c_start = scol if r == srow - 1 else 0
                    c_end = ecol if r == erow - 1 else len(chars[r])
                    for c in range(c_start, min(c_end, len(chars[r]))):
                        if chars[r][c] not in ("\n", "\r"):
                            chars[r][c] = " "
    except tokenize.TokenError:
        return text
    return "".join("".join(row) for row in chars)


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
    cfg = json.loads(json.dumps(DEFAULT_DETAILS_CONFIG))
    candidates = [config_path] if config_path else [root / "details-contract.json", root / "arch-contract.json"]
    for cand in candidates:
        if cand and cand.exists():
            data = json.loads(cand.read_text(encoding="utf-8"))
            if "details_contract" in data and isinstance(data["details_contract"], dict):
                data = data["details_contract"]
            for k in (
                "core_dirs", "adapter_dirs", "main_dirs", "config_dirs", "spike_dirs",
                "llm_adapter_dirs", "max_adapter_files_per_vendor", "max_function_lines",
                "deliberate_marriages", "ignore_dirs", "ignore_rules",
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


def classify_zone(rel: str, cfg: Dict) -> str:
    parts = [p.lower() for p in Path(rel).parts[:-1]]
    stem = Path(rel).stem.lower()
    if any(p in {d.lower() for d in cfg["spike_dirs"]} for p in parts):
        return "spike"
    if any(p in {d.lower() for d in cfg["main_dirs"]} for p in parts) or stem in {"main", "bootstrap", "compose"}:
        return "main"
    if any(p in {d.lower() for d in cfg["config_dirs"]} for p in parts) or stem == "config":
        return "config"
    if any(p in {d.lower() for d in cfg["core_dirs"]} for p in parts):
        return "core"
    if any(p in {d.lower() for d in cfg["adapter_dirs"]} for p in parts):
        return "adapter"
    return "other"


def is_in_llm_adapter(rel: str, cfg: Dict) -> bool:
    low = rel.lower().replace("\\", "/")
    for d in cfg.get("llm_adapter_dirs", []):
        norm = d.strip("/").lower()
        if f"/{norm}/" in f"/{low}" or low.startswith(norm + "/"):
            return True
    parts = [p.lower() for p in Path(rel).parts[:-1]]
    return "adapters" in parts and any(k in parts for k in ("llm", "ai", "openai", "anthropic", "gemini", "agents"))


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
    elif ext in SYSTEMS_EXTS:
        for m in re.finditer(r"""^\s*#\s*include\s*[<"]([^>"]+)[>"]""", text, re.MULTILINE):
            refs.append(ImportRef(raw=m.group(1), line=line_number_at(text, m.start()), is_relative=False))
    elif ext == ".rs":
        for m in re.finditer(r"^\s*use\s+([A-Za-z0-9_:]+)", text, re.MULTILINE):
            refs.append(ImportRef(raw=m.group(1).replace("::", "/"), line=line_number_at(text, m.start()), is_relative=m.group(1).startswith(("self::", "super::"))))
    return refs


def match_vendor(imp_raw: str) -> Optional[Tuple[str, str]]:
    low = imp_raw.lower()
    for category, patterns in VENDOR_CATALOG.items():
        for pat in patterns:
            p = pat.lower()
            if p.endswith("/"):
                if low.startswith(p) or f"/{p}" in low:
                    return category, pat.rstrip("/")
            elif "." in p and p.endswith(".h"):
                if low == p or low.endswith("/" + p):
                    return category, pat
            elif p == "stm32":
                if "stm32" in low:
                    return category, "stm32"
            else:
                if low == p or low.startswith(p + "/") or low.startswith(p + "."):
                    return category, pat
    return None


def has_deliberate_marriage_entry(vendor_name: str, cfg: Dict) -> bool:
    low_v = vendor_name.lower()
    for entry in cfg.get("deliberate_marriages", []):
        if isinstance(entry, str) and entry.lower() == low_v:
            return True
        if isinstance(entry, dict) and str(entry.get("vendor", "")).lower() == low_v:
            return True
    return False


def is_deliberate_marriage(vendor_name: str, rel: str, cfg: Dict) -> bool:
    low_v = vendor_name.lower()
    for entry in cfg.get("deliberate_marriages", []):
        if isinstance(entry, str):
            if entry.lower() == low_v:
                return True
        elif isinstance(entry, dict):
            if str(entry.get("vendor", "")).lower() == low_v:
                scope = entry.get("allowed_paths")
                if not scope:
                    return True
                if any(s.lower() in rel.lower() for s in scope):
                    return True
    return False


def analyze_vendors(all_files: Dict[str, Path], cfg: Dict) -> Dict[str, Dict]:
    usage: Dict[str, Dict] = {}
    for rel, path in sorted(all_files.items()):
        zone = classify_zone(rel, cfg)
        if zone == "spike":
            continue
        for imp in extract_imports(path):
            if imp.is_relative:
                continue
            m = match_vendor(imp.raw)
            if not m:
                continue
            cat, vkey = m
            rec = usage.setdefault(
                vkey,
                {
                    "vendor": vkey,
                    "category": cat,
                    "files": set(),
                    "core_files": set(),
                    "adapter_files": set(),
                    "main_files": set(),
                    "other_files": set(),
                },
            )
            rec["files"].add(rel)
            if zone == "core":
                rec["core_files"].add(rel)
            elif zone == "adapter":
                rec["adapter_files"].add(rel)
            elif zone == "main":
                rec["main_files"].add(rel)
            else:
                rec["other_files"].add(rel)
    return usage


def count_scattered_env_or_ifdef(path: Path, rel: str, zone: str) -> List[Tuple[int, str]]:
    if zone in {"main", "config", "spike"}:
        return []
    parts_lower = [p.lower() for p in Path(rel).parts[:-1]]
    if "pal" in parts_lower:
        return []
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="ignore")
    hits: List[Tuple[int, str]] = []

    if ext == ".py":
        try:
            tree = ast.parse(raw, filename=str(path))
        except SyntaxError:
            return hits
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os" and node.attr == "environ":
                hits.append((node.lineno, "os.environ"))
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "os" and node.func.attr == "getenv":
                hits.append((node.lineno, "os.getenv()"))
        return hits

    if ext in SYSTEMS_EXTS:
        clean = strip_c_like_comments(raw)
        for m in C_IFDEF_RE.finditer(clean):
            ln = line_number_at(clean, m.start())
            sym = m.group(1)
            if ln <= 3 and (sym.upper().endswith("_H") or sym.upper().endswith("_H_")):
                continue
            hits.append((ln, f"#ifdef {sym}"))
        return hits

    clean = strip_c_like_comments_and_strings(raw)
    for pat, label in ENV_CONDITIONAL_PATTERNS_NON_PY:
        for m in pat.finditer(clean):
            hits.append((line_number_at(clean, m.start()), label))
    return hits


# ==============================================================================
# GROUP B CHECKS: NASA Power of 10 + TigerStyle Bounded Safety (Python & C-Like)
# ==============================================================================
def check_python_bounded_safety(path: Path, rel: str, raw_text: str, zone: str, cfg: Dict) -> List[Violation]:
    checks = cfg["checks"]
    max_fn_lines = cfg.get("max_function_lines", 70)
    violations: List[Violation] = []

    # Rule 14 (comment suppressions): bare `# type: ignore` / `# noqa`
    if checks.get("no_unchecked_errors_or_warning_suppressions", True):
        for pat, label in WARNING_SUPPRESSION_PATTERNS:
            if label.startswith("#"):
                for m in pat.finditer(raw_text):
                    violations.append(
                        Violation(
                            rule="no-unchecked-errors-or-warning-suppressions",
                            file=rel,
                            line=line_number_at(raw_text, m.start()),
                            target=label,
                            message=f"NASA Rule 10 breach: Unjustified warning suppression '{label}' in '{rel}'.",
                            guidance="Fix the underlying type or lint hazard instead of silencing static analysis.",
                        )
                    )

    try:
        tree = ast.parse(raw_text, filename=str(path))
    except SyntaxError:
        return violations

    lines = raw_text.splitlines()

    for node in ast.walk(tree):
        # Rules 11 & 15: Direct self-recursion & oversized functions
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
            fn_len = end_ln - node.lineno + 1
            fn_src = "\n".join(lines[node.lineno - 1 : end_ln])

            if checks.get("no_oversized_unverifiable_function", True) and zone == "core" and fn_len > max_fn_lines:
                violations.append(
                    Violation(
                        rule="no-oversized-unverifiable-function",
                        file=rel,
                        line=node.lineno,
                        target=f"{node.name} ({fn_len} lines)",
                        message=f"NASA Rule 4 / TigerStyle: Core function '{node.name}' is {fn_len} lines (cap: {max_fn_lines}).",
                        guidance="Decompose into focused, single-purpose functions (<= 70 lines) with clear preconditions and postconditions.",
                    )
                )

            if checks.get("no_unbounded_recursion", True):
                calls_self = False
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call):
                        if isinstance(sub.func, ast.Name) and sub.func.id == node.name:
                            calls_self = True
                            break
                        if isinstance(sub.func, ast.Attribute) and sub.func.attr == node.name and isinstance(sub.func.value, ast.Name) and sub.func.value.id in {"self", "cls"}:
                            calls_self = True
                            break
                if calls_self and not DEPTH_BOUND_HINT_RE.search(fn_src):
                    violations.append(
                        Violation(
                            rule="no-unbounded-recursion",
                            file=rel,
                            line=node.lineno,
                            target=f"{node.name}()",
                            message=f"NASA Rule 1 / TigerStyle: Self-recursive function '{node.name}()' has no explicit depth ceiling.",
                            guidance="Replace recursion with an explicit iterative stack + MAX_DEPTH limit (or enforce an explicit `max_depth` / `depth <= 0` guard) to prevent stack overflow / OOM.",
                        )
                    )

        # Rule 12: Unbounded `while True:` loops
        if checks.get("no_unbounded_loops", True) and isinstance(node, ast.While):
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
                loop_src = "\n".join(lines[node.lineno - 1 : end_ln])
                if not LOOP_BOUND_HINT_RE.search(loop_src):
                    violations.append(
                        Violation(
                            rule="no-unbounded-loops",
                            file=rel,
                            line=node.lineno,
                            target="while True:",
                            message=f"NASA Rule 2 / TigerStyle: Unbounded `while True:` loop in '{rel}' lacks an explicit upper-bound counter.",
                            guidance="Bound every loop/retry with an explicit `MAX_ITERATIONS` / `for _ in range(max_attempts)` ceiling and fail loudly if reached.",
                        )
                    )

        # Rule 13 (Python): Dynamic `eval()` / `exec()` metaprogramming (NASA Rule 8)
        if checks.get("no_unbounded_dynamic_alloc_or_eval", True) and isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                violations.append(
                    Violation(
                        rule="no-unbounded-dynamic-alloc-or-eval",
                        file=rel,
                        line=node.lineno,
                        target=f"{node.func.id}()",
                        message=f"NASA Rule 8 breach: Dynamic `{node.func.id}()` creates untraceable runtime paths in '{rel}'.",
                        guidance="Replace dynamic eval/exec with explicit static dispatch or a safe typed parser.",
                    )
                )

        # Rule 14 (Python): Silent exception swallowing (`except: pass`)
        if checks.get("no_unchecked_errors_or_warning_suppressions", True) and isinstance(node, ast.ExceptHandler):
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                violations.append(
                    Violation(
                        rule="no-unchecked-errors-or-warning-suppressions",
                        file=rel,
                        line=node.lineno,
                        target="except: pass",
                        message=f"NASA Rule 7 / TigerStyle: Silent exception swallowing (`except: pass`) in '{rel}'.",
                        guidance="Never silence errors. Handle explicitly, translate to a typed Domain Error / Result, or propagate.",
                    )
                )

    return violations


def check_c_like_bounded_safety(path: Path, rel: str, raw_text: str, zone: str, cfg: Dict) -> List[Violation]:
    checks = cfg["checks"]
    ext = path.suffix.lower()
    is_systems = ext in SYSTEMS_EXTS
    max_fn_lines = cfg.get("max_function_lines", 70)
    cleaned = strip_c_like_comments_and_strings(raw_text)
    violations: List[Violation] = []

    # Rule 14a: Unjustified warning suppressions (check raw_text so comments are visible!)
    if checks.get("no_unchecked_errors_or_warning_suppressions", True):
        for pat, label in WARNING_SUPPRESSION_PATTERNS:
            if not label.startswith("# ") or label.startswith("#pragma"):
                for m in pat.finditer(raw_text):
                    violations.append(
                        Violation(
                            rule="no-unchecked-errors-or-warning-suppressions",
                            file=rel,
                            line=line_number_at(raw_text, m.start()),
                            target=label,
                            message=f"NASA Rule 10 breach: Warning suppression '{label}' in '{rel}'.",
                            guidance="Fix the underlying type or compiler warning instead of suppressing static verification.",
                        )
                    )
        for m in EMPTY_CATCH_NON_PY.finditer(cleaned):
            violations.append(
                Violation(
                    rule="no-unchecked-errors-or-warning-suppressions",
                    file=rel,
                    line=line_number_at(cleaned, m.start()),
                    target="catch {}",
                    message=f"NASA Rule 7 / TigerStyle: Empty `catch {{}}` silently swallows errors in '{rel}'.",
                    guidance="Handle every error explicitly or translate it into a typed Result / Domain Error.",
                )
            )

    # Rule 12: Unbounded `while (true)` / `while (1)` / `for (;;)` loops
    if checks.get("no_unbounded_loops", True):
        for m in re.finditer(r"\b(?:while\s*\(\s*(?:true|1)\s*\)|for\s*\(\s*;\s*;\s*\))\s*\{", cleaned):
            brace_open = m.end() - 1
            brace_close = find_matching_brace(cleaned, brace_open)
            body = cleaned[brace_open : brace_close + 1]
            if not LOOP_BOUND_HINT_RE.search(body):
                violations.append(
                    Violation(
                        rule="no-unbounded-loops",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        target=m.group(0).rstrip("{").strip(),
                        message=f"NASA Rule 2 / TigerStyle: Unbounded loop `{m.group(0).rstrip('{').strip()}` lacks an explicit iteration ceiling.",
                        guidance="Add an explicit `MAX_ITERATIONS` / bounded counter ceiling with a loud failure check if exceeded.",
                    )
                )

    # Rule 13a: JS/TS dynamic eval/new Function
    if checks.get("no_unbounded_dynamic_alloc_or_eval", True) and ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        for pat, label in DYNAMIC_EVAL_NON_PY:
            for m in pat.finditer(cleaned):
                violations.append(
                    Violation(
                        rule="no-unbounded-dynamic-alloc-or-eval",
                        file=rel,
                        line=line_number_at(cleaned, m.start()),
                        target=label,
                        message=f"NASA Rule 8 breach: Dynamic `{label}` creates untraceable runtime execution in '{rel}'.",
                        guidance="Replace dynamic code evaluation with explicit static dispatch or a safe typed parser.",
                    )
                )

    # Rule 13b (Tier B C/C++): Dynamic heap allocation (`malloc`/`calloc`/`new`) inside loops!
    if checks.get("no_unbounded_dynamic_alloc_or_eval", True) and is_systems:
        for lm in re.finditer(r"\b(?:for|while)\s*\([^)]*\)\s*\{", cleaned):
            b_open = lm.end() - 1
            b_close = find_matching_brace(cleaned, b_open)
            loop_body = cleaned[b_open : b_close + 1]
            am = C_HEAP_ALLOC_RE.search(loop_body)
            if am:
                violations.append(
                    Violation(
                        rule="no-unbounded-dynamic-alloc-or-eval",
                        file=rel,
                        line=line_number_at(cleaned, b_open + am.start()),
                        target=am.group(0).strip(),
                        message=f"NASA Rule 3 / TigerStyle (Tier B Systems): Dynamic heap allocation '{am.group(0).strip()}' inside loop in '{rel}'.",
                        guidance="Pre-allocate fixed-size pools/buffers at startup (Main) or use bounded stack/arena allocation to prevent memory leaks and OOM.",
                    )
                )

    # Rules 11 & 15 (TS/JS/C/C++/Go/Java/C#): Function extraction for direct self-recursion & >70 line cap
    if ext in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}:
        fn_re = re.compile(r"\b(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*(?:<[^>]*>)?\s*\([^)]*\)(?:\s*:\s*[^{]+)?\s*\{")
    elif ext == ".go":
        fn_re = re.compile(r"\bfunc\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*\([^)]*\)[^{]*\{")
    elif is_systems:
        fn_re = re.compile(r"^[ \t]*(?:static\s+|inline\s+|extern\s+|const\s+)*[A-Za-z_][\w:*&<>\s]*?\s+([A-Za-z_]\w*)\s*\([^;{}]*\)\s*\{", re.MULTILINE)
    else:
        fn_re = None

    if fn_re:
        control_keywords = {"if", "for", "while", "switch", "catch", "else", "do"}
        for m in fn_re.finditer(cleaned):
            fname = m.group(1)
            if fname in control_keywords:
                continue
            b_open = m.end() - 1
            b_close = find_matching_brace(cleaned, b_open)
            start_ln = line_number_at(cleaned, m.start())
            end_ln = line_number_at(cleaned, b_close)
            fn_len = end_ln - start_ln + 1
            fn_header_and_body = cleaned[m.start() : b_close + 1]
            fn_body = cleaned[b_open : b_close + 1]

            if checks.get("no_oversized_unverifiable_function", True) and (zone == "core" or is_systems) and fn_len > max_fn_lines:
                violations.append(
                    Violation(
                        rule="no-oversized-unverifiable-function",
                        file=rel,
                        line=start_ln,
                        target=f"{fname} ({fn_len} lines)",
                        message=f"NASA Rule 4 / TigerStyle: Function '{fname}' is {fn_len} lines (cap: {max_fn_lines}).",
                        guidance="Break oversized functions into small, verifiable units (<= 70 lines) with clear invariants.",
                    )
                )

            if checks.get("no_unbounded_recursion", True):
                if re.search(rf"\b{re.escape(fname)}\s*\(", fn_body):
                    if is_systems or not DEPTH_BOUND_HINT_RE.search(fn_header_and_body):
                        violations.append(
                            Violation(
                                rule="no-unbounded-recursion",
                                file=rel,
                                line=start_ln,
                                target=f"{fname}()",
                                message=f"NASA Rule 1 / TigerStyle: Recursive function '{fname}()' lacks a provable depth ceiling (or violates Tier-B zero-recursion).",
                                guidance="Use an explicit iterative stack with MAX_DEPTH (mandatory in C/C++ Tier B) or enforce an explicit `maxDepth` ceiling guard.",
                            )
                        )

    return violations


# ==============================================================================
# SUBCOMMAND: map (Living Details, Seams, Spikes & Risk Map)
# ==============================================================================
def cmd_map(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    vendor_usage = analyze_vendors(all_files, cfg)

    main_files = [rel for rel in sorted(all_files) if classify_zone(rel, cfg) == "main"]
    spike_files = [rel for rel in sorted(all_files) if classify_zone(rel, cfg) == "spike"]
    systems_files = [rel for rel, p in sorted(all_files.items()) if p.suffix.lower() in SYSTEMS_EXTS and classify_zone(rel, cfg) != "spike"]
    scattered_env_count = sum(len(count_scattered_env_or_ifdef(p, rel, classify_zone(rel, cfg))) for rel, p in all_files.items())

    lines: List[str] = [
        "# Living Details, Seams, Spikes & Constraint Map (V2 - Part 4 of 6)",
        f"Root: {root.name} | Source Files: {len(all_files)} | Main Roots: {len(main_files)} | Tier-B C/C++ Files: {len(systems_files)} | Throwaway Spikes: {len(spike_files)}",
        "",
        "## External Details & Blast Radius",
    ]
    if vendor_usage:
        for vkey, rec in sorted(vendor_usage.items(), key=lambda kv: (-len(kv[1]["core_files"]), -len(kv[1]["files"]), kv[0]))[:18]:
            status = "LEAKED INTO CORE!" if rec["core_files"] else "Quarantined (Outer)"
            non_main = rec["files"] - rec["main_files"]
            if has_deliberate_marriage_entry(vkey, cfg) and all(is_deliberate_marriage(vkey, f, cfg) for f in non_main):
                status = "Deliberate Marriage (ADR)"
            lines.append(
                f"- {vkey} [{rec['category']}]: {len(rec['files'])}f "
                f"(core={len(rec['core_files'])}, adapters={len(rec['adapter_files'])}, main={len(rec['main_files'])}) -> {status}"
            )
    else:
        lines.append("- (0 external framework/vendor imports detected)")

    lines.extend([
        "",
        "## Composition Root, Spikes & Safety Profile",
        f"- Main Composition Roots ({len(main_files)}): {', '.join(main_files[:8]) or '(none)'}",
        f"- Scattered env / #ifdef conditionals outside Main/Config/PAL: {scattered_env_count}",
        f"- Active Constraint Tier: {'Tier B (Strict Systems NASA Power of 10 + TigerStyle)' if systems_files else 'Tier A (Universal Bounded Safety)'}",
    ])
    if spike_files:
        lines.append(f"- WARNING (Lingering Spikes): {len(spike_files)} throwaway spike file(s) present ({', '.join(spike_files[:4])}) - delete once findings are recorded!")
    print("\n".join(lines[:80]))
    return 0


# ==============================================================================
# SUBCOMMAND: marriage-audit (Ch. 32 Asymmetric Marriage Auditor)
# ==============================================================================
def run_marriage_audit(all_files: Dict[str, Path], cfg: Dict) -> List[Dict]:
    usage = analyze_vendors(all_files, cfg)
    max_files = cfg.get("max_adapter_files_per_vendor", 2)
    report: List[Dict] = []

    for vkey, rec in sorted(usage.items()):
        non_main_files = sorted(rec["files"] - rec["main_files"])
        unapproved_core = [f for f in sorted(rec["core_files"]) if not is_deliberate_marriage(vkey, f, cfg)]
        unapproved_non_main = [f for f in non_main_files if not is_deliberate_marriage(vkey, f, cfg)]
        unapproved_other = [f for f in sorted(rec["other_files"]) if not is_deliberate_marriage(vkey, f, cfg)]

        if has_deliberate_marriage_entry(vkey, cfg) and not unapproved_non_main:
            verdict = "DELIBERATE_MARRIAGE_ADR"
        elif unapproved_core or unapproved_other or len(unapproved_non_main) > max_files:
            verdict = "ACCIDENTAL_MARRIAGE"
        else:
            verdict = "DATED_CLEAN"

        report.append(
            {
                "vendor": vkey,
                "category": rec["category"],
                "total_files": len(rec["files"]),
                "core_files": sorted(rec["core_files"]),
                "adapter_files": sorted(rec["adapter_files"]),
                "other_files": sorted(rec["other_files"]),
                "verdict": verdict,
            }
        )
    return report


def cmd_marriage_audit(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: Root directory not found: {root}", file=sys.stderr)
        return 2

    cfg = load_config(root, Path(args.config).resolve() if args.config else None)
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    report = run_marriage_audit(all_files, cfg)
    accidental = [r for r in report if r["verdict"] == "ACCIDENTAL_MARRIAGE"]

    if args.as_json:
        print(json.dumps({"root": str(root), "total_vendors": len(report), "accidental_marriages": len(accidental), "vendors": report}, indent=2))
    else:
        print("# Ch. 32 Framework & Vendor Marriage Audit (Date, Don't Marry)")
        print(f"Root: {root.name} | Tracked Vendors: {len(report)} | Accidental Marriages: {len(accidental)}\n")
        for r in report:
            print(f"- {r['vendor']:<24} [{r['category']:<14}] files={r['total_files']:<3} core={len(r['core_files'])} -> {r['verdict']}")
        if not accidental:
            print("\nPASS: Every vendor/framework is either cleanly dated behind 1 adapter seam or covered by a Deliberate Marriage ADR.")
        else:
            print(f"\nFAIL: {len(accidental)} accidental marriage(s) detected.")

    return 0 if not accidental else 1


# ==============================================================================
# SUBCOMMAND: check (All 16 Deterministic Rules)
# ==============================================================================
def run_check(root: Path, cfg: Dict, target_files: Optional[Set[str]] = None) -> Tuple[List[Violation], int]:
    all_files = scan_repo_files(root, set(cfg["ignore_dirs"]))
    checks = cfg["checks"]
    ignored_rules = set(cfg.get("ignore_rules", []))
    main_dir_names = {d.lower() for d in cfg["main_dirs"]}
    spike_dir_names = {d.lower() for d in cfg["spike_dirs"]}
    violations: List[Violation] = []

    for rel, path in sorted(all_files.items()):
        in_scope = target_files is None or rel in target_files
        if not in_scope:
            continue

        zone = classify_zone(rel, cfg)
        # Throwaway spikes inside `spikes/` are exempt from production rules (they exist to experiment and be deleted!)
        if zone == "spike":
            continue

        ext = path.suffix.lower()
        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        imports = extract_imports(path)

        # Rule 16: Production code MUST NEVER import throwaway spike code!
        if checks.get("no_spike_code_imported_by_production", True):
            for imp in imports:
                low_imp = imp.raw.lower().replace("\\", "/").replace(".", "/")
                if any(f"/{sd}/" in f"/{low_imp}/" or low_imp.startswith(f"{sd}/") for sd in spike_dir_names):
                    violations.append(
                        Violation(
                            rule="no-spike-code-imported-by-production",
                            file=rel,
                            line=imp.line,
                            target=imp.raw,
                            message=f"XP Spike Hygiene breach: Production file '{rel}' imports throwaway spike '{imp.raw}'.",
                            guidance="Architectural Spikes are strictly throwaway! Delete the spike and build a clean, bounded production adapter behind a Seam.",
                        )
                    )

        # Rule 10: Nothing in the app may import Main (Ch. 26)
        if checks.get("no_main_imported_by_app", True) and zone != "main":
            for imp in imports:
                low_imp = imp.raw.lower().replace(".", "/")
                if any(f"/{md}/" in f"/{low_imp}/" or low_imp.endswith(f"/{md}") or low_imp == md for md in main_dir_names):
                    if imp.is_relative or low_imp.startswith(("src/", "app/", "@/", "~/")):
                        violations.append(
                            Violation(
                                rule="no-main-imported-by-app",
                                file=rel,
                                line=imp.line,
                                target=imp.raw,
                                message=f"Application file '{rel}' imports Composition Root Main ('{imp.raw}').",
                                guidance="Main is the outermost ultimate detail (Ch. 26). Inject dependencies downward via Pure DI instead.",
                            )
                        )

        # Import-based vendor rules (Rules 1, 2, 5, 8, 9)
        for imp in imports:
            if imp.is_relative:
                continue
            matched = match_vendor(imp.raw)
            if not matched:
                continue
            cat, vkey = matched
            if is_deliberate_marriage(vkey, rel, cfg):
                continue

            if checks.get("no_database_or_orm_in_core", True) and zone == "core" and cat == "database-orm":
                violations.append(
                    Violation(
                        rule="no-database-or-orm-in-core",
                        file=rel,
                        line=imp.line,
                        target=imp.raw,
                        message=f"Ch. 30 Database Is a Detail: Core file '{rel}' imports DB/ORM '{imp.raw}'.",
                        guidance="Keep Data Model in Circle 1 and quarantine Postgres/PocketBase/Cassandra/ORM drivers privately inside `adapters/db/`.",
                    )
                )
            if checks.get("no_web_or_ui_delivery_in_core", True) and zone == "core" and cat == "web-ui":
                violations.append(
                    Violation(
                        rule="no-web-or-ui-delivery-in-core",
                        file=rel,
                        line=imp.line,
                        target=imp.raw,
                        message=f"Ch. 31 Web Is a Detail: Core file '{rel}' imports Web/UI framework '{imp.raw}'.",
                        guidance="Keep chatty UI/web delivery in Circle 3 Humble Delivery Shells and pass plain Input/Output structs to Circle 2.",
                    )
                )
            if checks.get("no_service_locator_or_di_container_in_core", True) and zone == "core" and cat == "di-container":
                violations.append(
                    Violation(
                        rule="no-service-locator-or-di-container-in-core",
                        file=rel,
                        line=imp.line,
                        target=imp.raw,
                        message=f"Ch. 26/32 Pure DI breach: Core file '{rel}' imports DI container '{imp.raw}'.",
                        guidance="Use explicit Pure DI constructor/function parameters wired strictly inside Main.",
                    )
                )
            if checks.get("no_embedded_hardware_or_os_leak_in_software", True) and zone == "core" and cat == "embedded-os-hw":
                violations.append(
                    Violation(
                        rule="no-embedded-hardware-or-os-leak-in-software",
                        file=rel,
                        line=imp.line,
                        target=imp.raw,
                        message=f"Ch. 29 Clean Embedded breach: Software/Core file '{rel}' includes hardware/RTOS header '{imp.raw}'.",
                        guidance="Isolate hardware behind a software-vocabulary HAL, silicon extensions behind PAL, and RTOS behind OSAL.",
                    )
                )
            if checks.get("no_raw_llm_or_vendor_sdk_sprawl", True) and cat == "llm-ai-sdk":
                if zone != "main" and not is_in_llm_adapter(rel, cfg):
                    violations.append(
                        Violation(
                            rule="no-raw-llm-or-vendor-sdk-sprawl",
                            file=rel,
                            line=imp.line,
                            target=imp.raw,
                            message=f"2026 LLM SDK Lock-In (Ch. 32): Raw AI/LLM SDK '{imp.raw}' imported in '{rel}' outside `adapters/llm/`.",
                            guidance="Quarantine all LLM/Agent SDK imports inside ONE `adapters/llm/` adapter behind a domain Port or MCP.",
                        )
                    )

        # Core code-body detail checks
        if zone == "core":
            if ext == ".py":
                if checks.get("no_database_or_orm_in_core", True):
                    for sql_pat in RAW_SQL_PATTERNS:
                        m = sql_pat.search(raw_text)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-database-or-orm-in-core",
                                    file=rel,
                                    line=line_number_at(raw_text, m.start()),
                                    target="RAW SQL",
                                    message=f"Raw SQL statement detected inside Core file '{rel}'.",
                                    guidance="Move all SQL queries strictly into Circle 3 `adapters/db/`.",
                                )
                            )
                            break
                try:
                    tree = ast.parse(raw_text, filename=str(path))
                except SyntaxError:
                    tree = None
                if tree:
                    for node in ast.walk(tree):
                        if checks.get("no_framework_inheritance_or_decorators_in_core", True):
                            if isinstance(node, ast.ClassDef):
                                for b in node.bases:
                                    bname = ast.unparse(b) if hasattr(ast, "unparse") else ""
                                    if any(k in bname for k in ("DeclarativeBase", "models.Model", "BaseModel", "SQLModel", "BaseAgent")):
                                        violations.append(
                                            Violation(
                                                rule="no-framework-inheritance-or-decorators-in-core",
                                                file=rel,
                                                line=node.lineno,
                                                target=bname,
                                                message=f"Ch. 32 Framework Marriage: Core class '{node.name}' inherits from '{bname}'.",
                                                guidance="Keep Circle 1 Entities plain; derive framework proxies privately inside Circle 3 adapters.",
                                            )
                                        )
                            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                                for dec in node.decorator_list:
                                    dname = ast.unparse(dec) if hasattr(ast, "unparse") else ""
                                    if any(k in dname for k in ("app.get", "app.post", "router.", "inject", "Provide")):
                                        violations.append(
                                            Violation(
                                                rule="no-framework-inheritance-or-decorators-in-core",
                                                file=rel,
                                                line=dec.lineno,
                                                target=f"@{dname[:40]}",
                                                message=f"Framework decorator '@{dname[:40]}' found in Core '{rel}'.",
                                                guidance="Keep routing, ORM, and DI decorators strictly outside Core.",
                                            )
                                        )
                        if checks.get("no_service_locator_or_di_container_in_core", True) and isinstance(node, ast.Call):
                            cname = ast.unparse(node.func) if hasattr(ast, "unparse") else ""
                            if cname.endswith(("Depends", "container.resolve", "get_service")):
                                violations.append(
                                    Violation(
                                        rule="no-service-locator-or-di-container-in-core",
                                        file=rel,
                                        line=node.lineno,
                                        target=f"{cname}()",
                                        message=f"DI container / FastAPI Depends / Service Locator '{cname}()' inside Core.",
                                        guidance="Inject plain Port arguments explicitly (Pure DI) wired in Main.",
                                    )
                                )
            else:
                clean = strip_c_like_comments_and_strings(raw_text)
                no_comments = strip_c_like_comments(raw_text)

                if checks.get("no_database_or_orm_in_core", True):
                    for sql_pat in RAW_SQL_PATTERNS:
                        m = sql_pat.search(no_comments)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-database-or-orm-in-core",
                                    file=rel,
                                    line=line_number_at(no_comments, m.start()),
                                    target="RAW SQL",
                                    message=f"Raw SQL statement detected inside Core file '{rel}'.",
                                    guidance="Move all SQL queries strictly into Circle 3 `adapters/db/`.",
                                )
                            )
                            break

                if checks.get("no_web_or_ui_delivery_in_core", True) and ext in {".ts", ".tsx", ".js", ".jsx"}:
                    for pat, label in WEB_RUNTIME_CALLS_NON_PY:
                        m = pat.search(clean)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-web-or-ui-delivery-in-core",
                                    file=rel,
                                    line=line_number_at(clean, m.start()),
                                    target=label,
                                    message=f"Ch. 31 Web Firmware: '{label}' used inside Core file '{rel}'.",
                                    guidance="Extract web headers/cookies/revalidation into Circle 3 delivery shells.",
                                )
                            )

                if checks.get("no_framework_inheritance_or_decorators_in_core", True):
                    for pat, label in FRAMEWORK_DECORATOR_OR_BASE_NON_PY:
                        m = pat.search(clean)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-framework-inheritance-or-decorators-in-core",
                                    file=rel,
                                    line=line_number_at(clean, m.start()),
                                    target=m.group(0).strip(),
                                    message=f"Ch. 32 Framework Coupling: {label} '{m.group(0).strip()}' inside Core '{rel}'.",
                                    guidance="Keep Core plain; wrap framework base classes/decorators as outer Proxies in Circle 3.",
                                )
                            )

                if checks.get("no_service_locator_or_di_container_in_core", True):
                    for pat, label in SERVICE_LOCATOR_PATTERNS_NON_PY:
                        m = pat.search(clean)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-service-locator-or-di-container-in-core",
                                    file=rel,
                                    line=line_number_at(clean, m.start()),
                                    target=m.group(0).strip(),
                                    message=f"Ch. 26/32 Pure DI breach: {label} inside Core '{rel}'.",
                                    guidance="Pass explicit Port arguments into Core and wire them in Main using Pure DI.",
                                )
                            )

                if checks.get("no_embedded_hardware_or_os_leak_in_software", True):
                    for pat, label in EMBEDDED_HW_OS_SYMBOLS:
                        m = pat.search(clean)
                        if m:
                            violations.append(
                                Violation(
                                    rule="no-embedded-hardware-or-os-leak-in-software",
                                    file=rel,
                                    line=line_number_at(clean, m.start()),
                                    target=m.group(0).strip(),
                                    message=f"Ch. 29 Firmware Intermingling: {label} ('{m.group(0).strip()}') inside software/Core '{rel}'.",
                                    guidance="Hide hardware registers/ISRs/RTOS APIs behind software-vocabulary HAL/PAL/OSAL interfaces.",
                                )
                            )

        # Rule 6: Scattered concrete client instantiation outside Main
        if checks.get("no_scattered_composition_outside_main", True) and zone != "main":
            cleaned_new = strip_python_comments_and_strings(raw_text) if ext == ".py" else strip_c_like_comments_and_strings(raw_text)
            for pat, label in SCATTERED_CLIENT_NEW_PATTERNS:
                m = pat.search(cleaned_new)
                if m:
                    violations.append(
                        Violation(
                            rule="no-scattered-composition-outside-main",
                            file=rel,
                            line=line_number_at(cleaned_new, m.start()),
                            target=label,
                            message=f"Ch. 26 Composition Root breach: Concrete client '{label}' instantiated outside Main in '{rel}'.",
                            guidance="Instantiate DB/vendor clients ONCE inside Main (`main/`) and inject via Pure DI.",
                        )
                    )

        # Rule 7: Scattered env / #ifdef conditionals
        if checks.get("no_scattered_env_or_platform_conditionals", True):
            env_hits = count_scattered_env_or_ifdef(path, rel, zone)
            if env_hits:
                ln, tok = env_hits[0]
                violations.append(
                    Violation(
                        rule="no-scattered-env-or-platform-conditionals",
                        file=rel,
                        line=ln,
                        target=tok,
                        message=f"Ch. 26/29 DRY Conditional breach: '{tok}' accessed outside Main/Config/PAL in '{rel}' ({len(env_hits)} hit(s)).",
                        guidance="Read env vars once into typed Config in Main (or isolate target #ifdefs in PAL/HAL).",
                    )
                )

        # Group B: Bounded Safety Constraints (Rules 11-15) across ALL production files
        if ext == ".py":
            violations.extend(check_python_bounded_safety(path, rel, raw_text, zone, cfg))
        else:
            violations.extend(check_c_like_bounded_safety(path, rel, raw_text, zone, cfg))

    # Rule 4: Repo-wide Accidental Framework Marriage audit
    if checks.get("no_accidental_framework_marriage", True):
        for r in run_marriage_audit(all_files, cfg):
            if r["verdict"] != "ACCIDENTAL_MARRIAGE":
                continue
            involved = r["core_files"] + r["other_files"] + r["adapter_files"]
            if target_files is not None and not any(f in target_files for f in involved):
                continue
            first_f = involved[0] if involved else "(repo)"
            violations.append(
                Violation(
                    rule="no-accidental-framework-marriage",
                    file=first_f,
                    line=1,
                    target=f"{r['vendor']} ({r['category']})",
                    message=(
                        f"Ch. 32 Accidental Framework Marriage: '{r['vendor']}' [{r['category']}] spread across "
                        f"{r['total_files']} files (core={len(r['core_files'])}, other={len(r['other_files'])}) without ADR."
                    ),
                    guidance=(
                        f"Date '{r['vendor']}' behind ONE outer adapter seam (<= {cfg.get('max_adapter_files_per_vendor', 2)} files), "
                        "OR file a Deliberate Marriage ADR and whitelist it in `details-contract.json`."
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
            "schema": "details-baseline.v1",
            "violation_count": len(violations),
            "fingerprints": sorted({v.fingerprint() for v in violations}),
        }
        bp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote details baseline to {bp} ({len(data['fingerprints'])} legacy fingerprints recorded).")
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
        print(f"Clean Architecture Details & Bounded-Safety Harness V2 ({scope}): scanned {file_count} files")
        if suppressed:
            print(f"Baseline: {suppressed} legacy violation(s) suppressed.")
        if not violations:
            print("PASS: 0 active detail-isolation, safety-bound, or spike-hygiene violations found.")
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
    parser = argparse.ArgumentParser(description="Clean Architecture Details & Bounded Safety Harness (V2 - Part 4 of 6).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_map = sub.add_parser("map", help="Living Details, Seams, Spikes & Constraint Risk Map")
    p_map.add_argument("--root", required=True)
    p_map.add_argument("--config")

    p_ma = sub.add_parser("marriage-audit", help="Ch. 32 Framework & Vendor Asymmetric Marriage Auditor")
    p_ma.add_argument("--root", required=True)
    p_ma.add_argument("--config")
    p_ma.add_argument("--json", dest="as_json", action="store_true")

    p_check = sub.add_parser("check", help="Run 16 deterministic Detail-Isolation, NASA Power-of-10 Safety & Spike rules")
    p_check.add_argument("--root", required=True)
    p_check.add_argument("--config")
    p_check.add_argument("--changed-only", action="store_true")
    p_check.add_argument("--baseline")
    p_check.add_argument("--write-baseline")
    p_check.add_argument("--json", dest="as_json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "map":
        return cmd_map(args)
    if args.command == "marriage-audit":
        return cmd_marriage_audit(args)
    if args.command == "check":
        return cmd_check(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())

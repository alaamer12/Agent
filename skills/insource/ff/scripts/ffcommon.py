#!/usr/bin/env python3
"""Shared helpers for the FF scripts: tier config, registry table, flag scanning. Python 3 stdlib only."""
import copy
import datetime as dt
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "assets" / "templates"

TYPES = ("release", "ops", "experiment", "permission")
STATUSES = ("draft", "rolling-out", "on", "off", "retired")
MODES = ("soft-gate", "hard-off")
PREFIX_TYPE = {"rel": "release", "ops": "ops", "exp": "experiment", "perm": "permission"}

REG_START = "<!-- ff-registry:start -->"
REG_END = "<!-- ff-registry:end -->"
REG_COLUMNS = ["Key", "Title", "Type", "Mode", "Status", "Parent", "Platforms", "Owner", "Review by",
               "Cleanup ticket", "Dossier"]
REG_FIELDS = ["key", "title", "type", "mode", "status", "parent", "platforms", "owner", "review_by",
              "cleanup_ticket", "dossier"]
HEADER_MAP = {"key": "key", "title": "title", "type": "type", "mode": "mode", "status": "status",
              "parent": "parent", "platforms": "platforms", "owner": "owner", "review by": "review_by",
              "review_by": "review_by", "cleanup ticket": "cleanup_ticket", "dossier": "dossier"}

BASE_PATTERN = r"^[a-z][a-z0-9]*([._-][a-z0-9]+)*$"
SCALE_PATTERN = r"^(ops|rel|exp|perm)(\.[a-z][a-z0-9_]*){2,4}$"

# What each tier requires. "lite" = small/solo project, "standard" = a team, "scale" = many flags / many teams.
TIER_DEFAULTS = {
    "lite": {
        "dossier_form": "lite", "registry": "optional",
        "naming_pattern": BASE_PATTERN, "naming_enforced": False,
        "require": {"owner": False, "review_by": True, "cleanup_ticket": False, "parent_resolves": False},
        "dossier_required_for": ["hard-off", "multi-platform"],
        "simple_flag_record": "code",      # simple soft-gate flags need only a comment next to the definition
    },
    "standard": {
        "dossier_form": "full", "registry": "required",
        "naming_pattern": BASE_PATTERN, "naming_enforced": False,
        "require": {"owner": True, "review_by": True, "cleanup_ticket": False, "parent_resolves": False},
        "dossier_required_for": ["hard-off", "multi-platform"],
        "simple_flag_record": "row",       # simple soft-gate flags get one registry row
    },
    "scale": {
        "dossier_form": "full", "registry": "required",
        "naming_pattern": SCALE_PATTERN, "naming_enforced": True,
        "require": {"owner": True, "review_by": True, "cleanup_ticket": True, "parent_resolves": True},
        "dossier_required_for": ["hard-off", "multi-platform"],
        "simple_flag_record": "row",
    },
}
COMMON_DEFAULTS = {
    "review_days": {"release": 60, "experiment": 45, "ops": 180, "permission": 180},
    "code_roots": ["."],
    "flag_call_patterns": [],
}
CONFIG_NAME = "ff.config.json"


def deep_config(tier, overrides=None):
    cfg = copy.deepcopy(COMMON_DEFAULTS)
    cfg.update(copy.deepcopy(TIER_DEFAULTS[tier]))
    cfg["tier"] = tier
    for k, v in (overrides or {}).items():
        if k == "require" and isinstance(v, dict):
            cfg["require"].update(v)
        elif k == "review_days" and isinstance(v, dict):
            cfg["review_days"].update(v)
        else:
            cfg[k] = v
    return cfg


def load_config(base):
    """Config from <base>/ff.config.json merged over the tier defaults. No file = 'standard'."""
    f = Path(base) / CONFIG_NAME
    data = {}
    if f.exists():
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise SystemExit(f"error: {f} is not valid JSON: {e}")
    tier = data.get("tier", "standard")
    if tier not in TIER_DEFAULTS:
        raise SystemExit(f"error: {f}: tier must be one of {sorted(TIER_DEFAULTS)}")
    cfg = deep_config(tier, {k: v for k, v in data.items() if k != "tier"})
    cfg["_has_file"] = f.exists()
    return cfg


# ----------------------------------------------------------------------------- git
def git(*args, cwd, timeout=10):
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def git_root(start):
    top = git("rev-parse", "--show-toplevel", cwd=start)
    return Path(top) if top else Path(start)


# ----------------------------------------------------------------------------- markdown helpers
def parse_front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return None, text
    fm = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.lstrip().startswith("#"):
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm, text[m.end():]


def split_row(line):
    line = line.strip().replace("\\|", "\x00")
    return [c.strip().replace("\x00", "|") for c in line.strip("|").split("|")]


def _norm(h):
    return re.sub(r"\s+", " ", h.strip().lower())


# ----------------------------------------------------------------------------- registry (README.md table)
def read_registry(base):
    """Return (rows, path). Understands the old 7-column table too (maps by header names)."""
    path = Path(base) / "README.md"
    if not path.exists():
        return [], path
    text = path.read_text(encoding="utf-8")
    if REG_START not in text or REG_END not in text:
        return [], path
    block = text.split(REG_START, 1)[1].split(REG_END, 1)[0]
    header, rows = None, []
    for line in block.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_row(line)
        if header is None:
            header = [_norm(c) for c in cells]
            continue
        if not "".join(cells).strip(" -:"):
            continue
        d = {f: "" for f in REG_FIELDS}
        for h, c in zip(header, cells):
            f = HEADER_MAP.get(h)
            if f:
                d[f] = c
        m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", d["key"])      # old format: key was the link
        if m:
            d["key"] = m.group(1)
            if not d["dossier"]:
                d["dossier"] = m.group(2)
        dm = re.search(r"\(([^)]+)\)", d["dossier"])
        d["dossier"] = dm.group(1) if dm else ("" if d["dossier"].strip() in {"", "-", "—"} else d["dossier"].strip())
        for f in ("parent", "cleanup_ticket", "platforms"):
            if d[f].strip() in {"-", "—"}:
                d[f] = ""
        rows.append(d)
    return rows, path


def render_row(d):
    def cell(v, dash="—"):
        v = (v or "").replace("|", "\\|").strip()
        return v if v else dash
    dossier = f"[dossier]({d['dossier']})" if d.get("dossier") else "—"
    return ("| " + " | ".join([cell(d["key"], ""), cell(d["title"], ""), cell(d["type"], ""), cell(d["mode"], ""),
                               cell(d["status"], ""), cell(d["parent"]), cell(d["platforms"], "all"),
                               cell(d["owner"], ""), cell(d["review_by"], ""), cell(d["cleanup_ticket"]),
                               dossier]) + " |")


def write_registry(base, rows):
    path = Path(base) / "README.md"
    if not path.exists():
        path.write_text((TEMPLATES / "registry-README.md").read_text(encoding="utf-8"), encoding="utf-8")
    text = path.read_text(encoding="utf-8")
    if REG_START not in text or REG_END not in text:
        text += f"\n{REG_START}\n{REG_END}\n"
    head = "| " + " | ".join(REG_COLUMNS) + " |\n|" + "|".join("---" for _ in REG_COLUMNS) + "|\n"
    body = "\n".join(render_row(r) for r in sorted(rows, key=lambda r: r["key"]))
    block = REG_START + "\n" + head + body + ("\n" if rows else "") + REG_END
    pre, rest = text.split(REG_START, 1)
    _, post = rest.split(REG_END, 1)
    path.write_text(pre + block + post, encoding="utf-8")


def row_from_front_matter(fm, key):
    return {
        "key": key, "title": fm.get("title", ""), "type": fm.get("type", ""), "mode": fm.get("mode", ""),
        "status": fm.get("status", ""), "parent": fm.get("parent", ""), "platforms": fm.get("platforms", "all"),
        "owner": fm.get("owner", ""), "review_by": fm.get("review_by", ""),
        "cleanup_ticket": fm.get("cleanup_ticket", ""), "dossier": f"{key}/index.md",
    }


def parse_platforms(value):
    return [x.strip().lower() for x in (value or "all").split(",") if x.strip()]


# ----------------------------------------------------------------------------- scanning code for flags
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target",
             "Pods", ".gradle", ".idea", "vendor", "coverage", ".turbo", ".cache"}
CODE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".py", ".rb", ".go", ".java", ".kt",
            ".kts", ".swift", ".m", ".mm", ".cs", ".php", ".rs", ".scala", ".dart", ".ex", ".exs", ".cpp", ".cc",
            ".h", ".hpp"}
MAX_FILE = 1_000_000

CALL_NAMES = (r"isEnabled|is_enabled|isFeatureEnabled|is_feature_enabled|featureEnabled|feature_enabled|"
              r"flagEnabled|flag_enabled|useFlag|useFeatureFlag|useFeature|getFlag|get_flag|variation|"
              r"boolVariation|stringVariation|getBooleanValue|getBoolean|get_bool|getBool|isOn|is_on|"
              r"hasFeature|has_feature|checkFlag|check_flag|getBooleanDetails|getStringValue|isActive|is_active")
DEFAULT_PATTERNS = [
    ("call", re.compile(r"(?:%s)\??\(\s*[\"'`]([A-Za-z0-9_.:\-]{2,100})[\"'`]" % CALL_NAMES)),
    ("call", re.compile(r"(?:enabled\?|feature_enabled\?|flag_enabled\?)\(\s*:([A-Za-z0-9_]{2,100})")),
    ("call", re.compile(r"@(?:feature_flag|feature|flag|requires_flag)\(\s*[\"']([A-Za-z0-9_.:\-]{2,100})[\"']")),
    ("literal", re.compile(r"[\"'`]((?:ops|rel|exp|perm|release|experiment|permission)\.[a-z][a-z0-9_]*"
                           r"(?:\.[a-z][a-z0-9_\-]*){1,4})[\"'`]")),
]
DEFINITION_STR = re.compile(r"[\"'`]([a-z][A-Za-z0-9_.\-]{2,80})[\"'`]")


def iter_code_files(root, code_roots=None, excludes=()):
    root = Path(root)
    for cr in (code_roots or ["."]):
        base = (root / cr)
        if not base.exists():
            continue
        for f in base.rglob("*"):
            if not f.is_file() or f.suffix not in CODE_EXT:
                continue
            rel = f.relative_to(root)
            if any(p in SKIP_DIRS for p in rel.parts) or "feature-flags" in rel.parts:
                continue
            if any(rel.match(x) for x in excludes):
                continue
            try:
                if f.stat().st_size > MAX_FILE:
                    continue
            except OSError:
                continue
            yield f, rel


def scan_flags(root, code_roots=None, extra_patterns=(), excludes=()):
    """Find flag keys used in code. Returns {key: {"refs": int, "files": Counter, "via": set}}."""
    pats = list(DEFAULT_PATTERNS) + [("call", re.compile(p)) for p in extra_patterns]
    found = {}
    for f, rel in iter_code_files(root, code_roots, excludes):
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        hits = []
        for via, rx in pats:
            for m in rx.finditer(text):
                hits.append((m.group(1), via))
        if re.search(r"flag|feature|toggle", f.name, re.I):          # flag-definition files: any key-like literal
            for m in DEFINITION_STR.finditer(text):
                s = m.group(1)
                if ("." in s or "_" in s) and "/" not in s and not re.search(r"\.(ts|js|json|py|md|css|png|svg)$", s):
                    hits.append((s, "definition"))
        for key, via in hits:
            d = found.setdefault(key, {"refs": 0, "files": Counter(), "via": set()})
            d["refs"] += 1
            d["files"][str(rel)] += 1
            d["via"].add(via)
    return found


def count_key_refs(root, keys, code_roots=None, excludes=()):
    """Plain substring count of known keys across code files: {key: (occurrences, files)}."""
    out = {k: [0, set()] for k in keys}
    for f, rel in iter_code_files(root, code_roots, excludes):
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for k in keys:
            n = text.count(k)
            if n:
                out[k][0] += n
                out[k][1].add(str(rel))
    return {k: (v[0], sorted(v[1])) for k, v in out.items()}


# Heuristic classification of legacy flags by name. Suggestions only: a human must confirm in the flag service.
RULES = [
    ("permission", "migrate-candidate", r"vip|premium|enterprise|\bplan\b|_plan|plan_|tier|paid|pro_|_pro\b|role|entitle|beta_users|admin_only|whitelist|allowlist",
     "name suggests an entitlement/permission; move to RBAC/billing"),
    ("ops", "keep-rename-candidate", r"kill|disable|maintenance|circuit|fallback|emergency|outage|panic|shed|throttle|degrad",
     "name suggests a kill switch / ops control"),
    ("experiment", "delete-candidate", r"(^|[._-])(exp|experiment|ab|a_b|abtest|variant|cta|dark|test)([._-]|$)",
     "name suggests an experiment; delete once the test has ended"),
    ("release", "delete-candidate", r"hotfix|(^|[._-])fix([._-]|$)|bug[_-]?\d+|workaround|temp|tmp|legacy|cleanup",
     "name suggests a temporary fix; likely removable"),
    ("release", "delete-candidate", r"campaign|promo|banner|marketing|launch",
     "name suggests a one-off marketing/launch toggle"),
    ("release", "investigate", r"(^|[._-])v\d+([._-]|$)|new[_-]|beta|rollout|enable[_-]|enabled?$|instant|revamp|redesign",
     "name suggests a release flag; check if it is 100% rolled out"),
]


def classify(key):
    """(suggested_type, suggested_action, reason). Prefix convention wins when present."""
    head = key.split(".")[0]
    if head in PREFIX_TYPE:
        t = PREFIX_TYPE[head]
        return t, {"ops": "keep-rename-candidate", "permission": "migrate-candidate"}.get(t, "investigate"), "typed prefix"
    k = key.lower()
    for t, action, rx, why in RULES:
        if re.search(rx, k):
            return t, action, why
    return "unknown", "investigate", "no signal in the name"


def first_last_seen(root, key):
    """(first_date, last_date) of commits that added/removed the key text (git pickaxe), or ('','')."""
    out = git("log", "-S" + key, "--format=%cs", cwd=root, timeout=20)
    dates = [d for d in out.splitlines() if d.strip()]
    return (dates[-1], dates[0]) if dates else ("", "")


def today():
    return dt.date.today()

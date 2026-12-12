#!/usr/bin/env python3
"""Unified skill and target manager for the insource registry.

Commands
--------
    python manager.py skill <name> ...     link/copy skills (default command)
    python manager.py interactive          checklist TUI: pick which skills stay installed
    python manager.py instructions         deploy _Resources/AGENTS.md to target instruction files
    python manager.py targets              list or register code-agent locations
    python manager.py lint                 validate metadata, orphan files, absolute paths, and sync
    python manager.py viber                install every skill the Viber lifecycle uses
    python manager.py crossreference       discover directed mentions between skills
    python manager.py upstream             track the git repo a local skill came from

The default command is ``skill``, so ``python manager.py avatar`` and
``python manager.py skill avatar`` are equivalent.

Skill names resolve by their bare folder name, no matter how deep the skill
sits: ``python manager.py skill update`` finds ``Groups/Code/update``. A path
tail (``Code/update``) also works, the current folder wins over the registry,
and a name that matches two folders is reported with both instead of guessed.
A single clear typo (``updte``) is corrected with a printed note; otherwise the
closest names are offered.

Skills link into each target's global skill directory by default. ``--into``
redirects them into a local project instead. ``--copy`` copies instead of
linking and records a source path plus fingerprints so every later run can
report whether the copy is still in sync.

Examples
--------
    python manager.py skill avatar
    python manager.py avatar mine --targets opencode,gemini
    python manager.py skill --all --lock
    python manager.py skill avatar --into ./my-project
    python manager.py skill avatar --into ./my-project --copy
    python manager.py skill --refresh
    python manager.py instructions --copy --targets claude,opencode
    python manager.py targets --register claude --skills-dir ~/.claude/skills
    python manager.py lint --strict
    python manager.py viber --into ./my-project --copy

The legacy command names ``agent`` and ``agents`` still work as aliases for
``instructions`` and ``targets``.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import posixpath
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Literal, Sequence
from urllib.parse import unquote

__version__ = "2.19.0"

# ---------------------------------------------------------------------------
# optional dependencies
# ---------------------------------------------------------------------------

try:  # rich gives colour, boxes and wrapping; everything works without it
    from rich import box as rich_box
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.table import Table
    from rich.text import Text

    RICH_AVAILABLE = True
except Exception:  # pragma: no cover - exercised only without rich
    Console = None  # type: ignore[assignment]
    Panel = None  # type: ignore[assignment]
    Rule = None  # type: ignore[assignment]
    Table = None  # type: ignore[assignment]
    Text = None  # type: ignore[assignment]
    rich_box = None  # type: ignore[assignment]
    RICH_AVAILABLE = False
    Live = None  # type: ignore[assignment]

try:  # PyYAML parses every frontmatter shape correctly; fallback is minimal
    import yaml
except Exception:  # pragma: no cover
    yaml = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

DEFAULT_DESCRIPTION_LIMIT = 1024
DEFAULT_TABLE_ROW_LIMIT = 40
SKILL_LENGTH_LIMIT = 200
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
SPECIALIZED_GENERAL = "none"
SPECIALIZED_RE = re.compile(r"[a-z0-9][a-z0-9.+#-]*")
SPECIALIZED_REJECTED = {"general", "generic", "any", "all"}
SPECIALIZED_ALIASES = {
    "tailwindcss": "tailwind", "tw": "tailwind",
    "react native": "react-native", "rn": "react-native",
    "nextjs": "next.js",
    "vuejs": "vue", "vue.js": "vue",
    "nodejs": "node.js", "node": "node.js",
    "ts": "typescript", "js": "javascript",
    "postgres": "postgresql",
    "mmd": "mermaid", "gh": "github",
    "windows": "win32", "winapi": "win32",
    ".net": "dotnet", "csharp": "c#",
}
LINT_RULE_IDS = {
    "mixed-composition", "battery-method", "battery-reference",
    "frontmatter", "version", "specialized", "state", "derived",
    "name", "name-mismatch", "duplicate-name",
    "description", "description-multiline", "description-markup", "description-length",
    "skill-length", "argument-hint", "orphan-file", "absolute-path",
    "single-language",
}
# Lifecycle status declared by the `state` frontmatter key. Stability is not
# SemVer: a version tracks content change, while state tracks whether the skill
# should be used at all. Archive-folder skills always declare `archive`.
SKILL_STATES = ("stable", "experimental", "deprecated", "archive")
ARCHIVE_DIR_NAMES = {"archive", "_archive"}
# Descriptions are metadata consumed as plain text. Angle-bracket markup (real
# XML tags and <placeholder> forms alike) is rejected; use {placeholder}.
DESCRIPTION_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9:._-]*(?:\s[^<>]*?)?/?>")
INITIAL_VERSION = "1.0.0"
# Typo tolerance for skill names: close enough to act on, never when another
# name is nearly as plausible. Ratios are difflib.SequenceMatcher values on
# separator-free lowercase names (see skill_name_key).
TYPO_AUTOFIX_RATIO = 0.80
TYPO_AUTOFIX_MARGIN = 0.10
TYPO_SUGGEST_RATIO = 0.60
TYPO_SUGGEST_SPREAD = 0.15
TYPO_SUGGEST_LIMIT = 5
# A typed prefix of a longer name (``search`` -> ``search-deeply``) is a
# stronger signal than fuzzy similarity to a different word (``Research``),
# so affix matches score from a high base instead of relying on the shared
# characters' proportion alone. A contiguous substring (``deep`` ->
# ``search-deeply``) is weaker than a prefix but still stronger than a fuzzy
# match. Short queries skip the boost so ``a`` does not crown every name.
TYPO_AFFIX_MIN = 3
TYPO_SUBSTRING_MIN = 4
TYPO_PREFIX_BASE = 0.85
TYPO_PREFIX_BONUS = 0.15
TYPO_SUBSTRING_BASE = 0.78
TYPO_SUBSTRING_BONUS = 0.17
# A typo inside one token of a compound name (``serch`` -> ``search-deeply``)
# is invisible to a whole-name comparison, so also compare against each
# separator-delimited token. The small penalty keeps a whole-name match ahead
# of a perfect token match, and weak token overlap is ignored.
TYPO_TOKEN_MIN_KEY = 3
TYPO_TOKEN_MIN_RATIO = 0.75
TYPO_TOKEN_PENALTY = 0.95
DB_APP_DIR = "insource-manager"
DB_FILE_NAME = "manager.db"
LEGACY_STORE_FILES = {"copies": "manager-copies.json", "lock": "skills-lock.json",
                      "versions": "manager-versions.json"}
SKIP_NAMES = {"Archive", "_Archive", "_Resources", "__pycache__", "node_modules", ".git", ".venv", "venv"}
AGENT_SOURCE = Path("_Resources") / "AGENTS.md"
REFERENCE_SUFFIXES = {".md", ".mdx", ".txt", ".rst"}
REFERENCE_TOKEN_RE = re.compile(r"[\w-]+")
SKILL_SUPPORT_DIRS = {"reference", "references", "examples", "assets", "scripts", "templates",
                      "research", "docs", "tests", "evals", "fixtures", "data", "resources", "legacy"}
SKILL_TYPES = {"skill": "Skill", "meta-skill": "Meta-Skill", "battery-skill": "Battery-Skill"}
MIGRATION_AGENTS = {"qoder", "gemini"}
# Orphan-file lint: files that no other document in their owning scope names.
ORPHAN_ROOT_DOCS = {"readme.md", "readme.txt", "license", "license.md", "license.txt",
                    "notice", "notice.md", "modifications.md", "third_party_notices.md",
                    "changelog.md", "changes.md", "contributing.md",
                    "code_of_conduct.md", "security.md"}
ORPHAN_TEXT_SUFFIXES = REFERENCE_SUFFIXES | {
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".py", ".js", ".ts",
    ".jsx", ".tsx", ".sh", ".ps1", ".bat", ".cmd", ".html", ".htm", ".css", ".scss",
    ".xml", ".csv", ".svg",
}
ORPHAN_MAX_BYTES = 512 * 1024
# Single-language lint: a `specialized: none` skill whose labeled code fences
# all land in one language family may have forgotten to generalize (see the
# polyglot skill). Markup, data, diagram and output fences never count, and
# unlabeled fences are ignored because their language cannot be proven.
SINGLE_LANGUAGE_MIN_BLOCKS = 3
_CODE_FENCE_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("typescript", ("ts", "tsx", "typescript", "mts", "cts")),
    ("javascript", ("js", "jsx", "javascript", "mjs", "cjs", "node", "nodejs")),
    ("python", ("py", "py2", "py3", "python", "python2", "python3")),
    ("go", ("go", "golang")),
    ("rust", ("rs", "rust")),
    ("java", ("java",)),
    ("kotlin", ("kt", "kts", "kotlin")),
    ("csharp", ("cs", "csharp", "c#")),
    ("fsharp", ("fs", "fsi", "fsx", "fsharp")),
    ("cpp", ("cpp", "c++", "cc", "cxx", "objective-c", "objc", "mm")),
    ("c", ("c",)),
    ("ruby", ("rb", "ruby")),
    ("php", ("php",)),
    ("swift", ("swift",)),
    ("dart", ("dart",)),
    ("scala", ("scala", "sc")),
    ("elixir", ("ex", "exs", "elixir")),
    ("lua", ("lua",)),
    ("r", ("r", "rscript")),
    ("julia", ("jl", "julia")),
    ("haskell", ("hs", "lhs", "haskell")),
    ("perl", ("pl", "pm", "perl")),
    ("groovy", ("groovy",)),
    ("sql", ("sql", "plsql", "tsql", "mysql", "pgsql", "sqlite")),
    ("shell", ("bash", "sh", "zsh", "fish", "shell", "shellscript",
               "powershell", "pwsh", "cmd", "bat", "batch",
               "nu", "xonsh", "elvish")),
    ("css", ("css", "scss", "sass", "less", "stylus")),
)
CODE_FENCE_LANGUAGES = {token: family for family, tokens in _CODE_FENCE_FAMILIES
                        for token in tokens}
CODE_FENCE_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,}|~{3,})[ \t]*(?P<info>[^\n]*)\r?\n(?P<body>.*?)"
    r"^[ \t]*(?P=mark)[ \t]*$",
    re.M | re.S,
)
CODE_FENCE_INFO_RE = re.compile(r"[A-Za-z0-9_+#.-]+")
# Absolute-path lint: machine-specific paths must be relative or self-resolving.
# A drive path and a UNC share always qualify; a POSIX path qualifies only when
# it starts at a location that belongs to one machine (home, temp, mount, ...),
# so conventional system paths such as /etc/hosts are left alone.
ABS_PATH_ROOTS = ("home", "Users", "root", "tmp", "mnt", "media", "Volumes",
                  "private", "scratch", "Applications")
ABS_PATH_START = r"(?<![\w:/\\>])"
ABS_PATH_BAD_FIRST = frozenset("\\/[{($*?^|+@.")
ABS_PATH_META = frozenset("()[]{}*?+^|")
ABS_PATH_DRIVE_RE = re.compile(
    ABS_PATH_START + r"[A-Za-z]:[\\/]([^\s\"'`<>|,;)\]]*)")
ABS_PATH_UNC_RE = re.compile(
    ABS_PATH_START + r"\\\\[A-Za-z0-9._-]{2,}\\[A-Za-z0-9._$-][^\s\"'`<>|,;)\]]*")
ABS_PATH_POSIX_RE = re.compile(
    ABS_PATH_START + r"/(?:" + "|".join(ABS_PATH_ROOTS) + r")"
    r"(/[^\s\"'`<>|,;)\]]*)?")

AGENT_SKILL_SUBDIRS: dict[str, Path] = {
    "qoder": Path(".qoder") / "skills",
    "junie": Path(".junie") / "skills",
    "gemini": Path(".gemini") / "config" / "skills",
    "opencode": Path(".config") / "opencode" / "skills",
    "claude": Path(".claude") / "skills",
}

AGENT_MD_SUBDIRS: dict[str, list[Path]] = {
    "qoder": [Path(".qoder") / "agents.md"],
    "gemini": [
        Path(".gemini") / "AGENTS.md",
        Path(".gemini") / "antigravity" / "AGENTS.md",
        Path(".gemini") / "antigravity" / "global_rules.md",
    ],
    "claude": [Path(".claude") / "CLAUDE.md", Path(".claude") / "agents.md"],
    "junie": [Path(".junie") / "agents.md"],
    "opencode": [Path(".config") / "opencode" / "AGENTS.md"],
}

ALIASES = {
    "claude-code": "claude",
    "claudecode": "claude",
    "gemini-cli": "gemini",
    "geminicli": "gemini",
    "open-code": "opencode",
}

REGISTRY = Path(__file__).resolve().parent
COMMAND_ALIASES = {"agent": "instructions", "agents": "targets"}
COMMANDS = {"skill", "instructions", "agent", "targets", "agents", "claim", "remote",
            "upstream", "interactive", "lint", "viber", "report", "find", "crossreference"}


class ManagerError(Exception):
    """A user-facing error; main() prints it without a traceback."""


# ---------------------------------------------------------------------------
# display & reporting layer (Rich + ANSI + Plain, middle-truncation, capping)
# ---------------------------------------------------------------------------


ColumnKind = Literal["text", "name", "path", "status", "number", "detail", "type"]

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
URL_SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*://[^/]+)(/.*)?$", re.I)
ANSI_RESET = "\x1b[0m"

# Semantic style token -> (rich style, ANSI SGR code)
THEME: dict[str, tuple[str, str]] = {
    "title": ("bold bright_cyan", "\x1b[1;96m"),
    "subtitle": ("dim", "\x1b[2m"),
    "header": ("bold cyan", "\x1b[1;36m"),
    "border": ("dim cyan", "\x1b[2;36m"),
    "key": ("bold white", "\x1b[1;37m"),
    "name": ("bold white", "\x1b[1;37m"),
    "path": ("bright_blue", "\x1b[94m"),
    "type": ("magenta", "\x1b[35m"),
    "number": ("cyan", "\x1b[36m"),
    "muted": ("bright_black", "\x1b[90m"),
    "ok": ("bold green", "\x1b[1;32m"),
    "warn": ("bold yellow", "\x1b[1;33m"),
    "error": ("bold red", "\x1b[1;31m"),
    "info": ("bold cyan", "\x1b[1;36m"),
    "accent": ("bold magenta", "\x1b[1;35m"),
}

_STATUS_OK = {
    "linked", "copied", "updated", "restored", "repaired", "created", "added",
    "cloned", "re-registered", "clean", "ok", "yes", "install", "installed",
    "managed-copy", "symlink", "junction", "command",
}
_STATUS_WARN = {
    "relinked", "replaced", "skipped", "protected", "modified", "untracked",
    "mixed", "stale-copy", "source-changed", "target-modified", "target-replaced",
    "unmanaged-dir", "uninstall", "unlinked", "removed", "removed copy",
    "removed tree", "removed file", "mandatory", "not fetched",
}
_STATUS_ERROR = {
    "failed", "broken-link", "missing-source", "missing-target", "missing-skill",
    "missing-locked", "source-unreadable", "target-unreadable", "both-changed",
    "over", "missing", "tombstoned", "deleted", "dir absent",
}
_STATUS_MUTED = {"unchanged", "kept", "absent", "no", "-", "seed", "none", "no skills installed"}
_ROUTINE_STATUSES = {"unchanged", "kept", "absent", "ok", "clean", "-"}


@dataclass
class DisplayConfig:
    """Global runtime display state shared across commands."""

    quiet: bool = False
    color: bool = True
    verbose: bool = False
    full: bool = False
    max_rows: int = DEFAULT_TABLE_ROW_LIMIT


_DISPLAY = DisplayConfig()
_CONSOLE_OUT: Any = None
_CONSOLE_ERR: Any = None
_VT_ENABLED = False


def _enable_windows_ansi() -> None:
    """Enable ENABLE_VIRTUAL_TERMINAL_PROCESSING on Windows stdout/stderr."""
    global _VT_ENABLED
    if _VT_ENABLED or os.name != "nt":
        return
    _VT_ENABLED = True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        for handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            handle = kernel32.GetStdHandle(handle_id)
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def configure_display(
    *,
    quiet: bool,
    color: bool,
    verbose: bool,
    full: bool = False,
    max_rows: int = DEFAULT_TABLE_ROW_LIMIT,
) -> None:
    """Configure display flags and reset cached Rich Console instances."""
    global _CONSOLE_OUT, _CONSOLE_ERR
    _DISPLAY.quiet = quiet
    _DISPLAY.color = color
    _DISPLAY.verbose = verbose
    _DISPLAY.full = full
    _DISPLAY.max_rows = max(0, max_rows)
    _CONSOLE_OUT = None
    _CONSOLE_ERR = None
    if color:
        _enable_windows_ansi()


def _rich_on() -> bool:
    """Return True when Rich rendering is available and color is enabled."""
    return RICH_AVAILABLE and _DISPLAY.color


def _term_width() -> int:
    """Return the exact column width used by the active renderer (Rich or TTY)."""
    if _rich_on():
        con = _console()
        if con is not None and getattr(con, "width", 0):
            return max(60, int(con.width))
    try:
        cols = shutil.get_terminal_size((100, 30)).columns
    except OSError:
        cols = 100
    return max(60, cols)


def _console(*, stderr: bool = False) -> Any:
    """Return a cached Rich Console configured to always emit styled output.

    Passing ``force_terminal=True`` fixes the common issue where IDE runners,
    Git Bash/mintty, or subprocess wrappers report ``isatty() == False`` and
    cause Rich to strip all colors silently.
    """
    global _CONSOLE_OUT, _CONSOLE_ERR
    if not _rich_on():
        return None
    if stderr:
        if _CONSOLE_ERR is None:
            _CONSOLE_ERR = Console(
                stderr=True,
                force_terminal=True,
                color_system="auto",
                no_color=False,
                highlight=False,
                soft_wrap=False,
            )
        return _CONSOLE_ERR
    if _CONSOLE_OUT is None:
        _CONSOLE_OUT = Console(
            force_terminal=True,
            color_system="auto",
            no_color=False,
            highlight=False,
            soft_wrap=False,
        )
    return _CONSOLE_OUT


def _ansi(text: str, token: str | None) -> str:
    """Wrap ``text`` in ANSI SGR color sequences when color is enabled."""
    if not _DISPLAY.color or not token or token not in THEME:
        return text
    return f"{THEME[token][1]}{text}{ANSI_RESET}"


def _rich_text(text: str, token: str | None = None) -> Any:
    """Build a markup-safe Rich Text object so ``[...]`` in strings never breaks."""
    style = THEME[token][0] if (token and token in THEME) else ""
    return Text(text, style=style)


# ---------------------------------------------------------------------------
# String, Path & List Compaction Utilities
# ---------------------------------------------------------------------------


def strip_ansi(text: str) -> str:
    """Strip ANSI SGR escape sequences from ``text``."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return visible printable width of ``text`` ignoring ANSI escapes."""
    return len(strip_ansi(text))


def _cell(value: Any) -> str:
    """Normalize any value into a clean single-line cell string."""
    text = "" if value is None else str(value)
    return text.replace("\r", " ").replace("\n", " ").strip()


def _home_str() -> str:
    override = os.environ.get("MANAGER_HOME")
    base = Path(override).expanduser() if override else Path.home()
    try:
        return str(base.resolve())
    except OSError:
        return str(base)


def shorten_home(raw: str) -> str:
    """Replace the user home directory prefix with ``~``."""
    if not raw or raw.startswith("~"):
        return raw
    home = _home_str().rstrip("\\/")
    if not home:
        return raw
    norm_raw = os.path.normcase(raw)
    norm_home = os.path.normcase(home)
    if norm_raw == norm_home:
        return "~"
    sep = "\\" if ("\\" in raw and "/" not in raw) else "/"
    for candidate in ("\\", "/"):
        if norm_raw.startswith(norm_home + candidate):
            return f"~{sep}{raw[len(home) + 1:]}"
    return raw


def truncate_middle(text: str, max_width: int, ellipsis: str = "...") -> str:
    """Truncate ``text`` in the middle with ``ellipsis``, preserving head and tail.

    Example::
        truncate_middle("very-long-skill-identifier-v2", 18) -> "very-long...ier-v2"
    """
    if max_width <= 0 or len(text) <= max_width:
        return text
    if max_width <= len(ellipsis):
        return text[:max_width]
    keep = max_width - len(ellipsis)
    head = (keep + 1) // 2
    tail = keep - head
    return f"{text[:head]}{ellipsis}{text[-tail:]}" if tail > 0 else text[:head] + ellipsis


def truncate_end(text: str, max_width: int, ellipsis: str = "...") -> str:
    """Truncate ``text`` at the right edge with ``ellipsis``."""
    if max_width <= 0 or len(text) <= max_width:
        return text
    if max_width <= len(ellipsis):
        return text[:max_width]
    return text[: max_width - len(ellipsis)].rstrip() + ellipsis


def truncate_path(raw: str, max_width: int, ellipsis: str = "...") -> str:
    """Path- and URL-aware middle truncation that preserves root and leaf segments.

    Examples::
        truncate_path("Groups/Frontend/Styling/scss-modules/SKILL.md", 36)
        -> "Groups/.../scss-modules/SKILL.md"
        truncate_path("-> C:\\Users\\dev\\.claude\\skills\\avatar", 30)
        -> "-> ~\\...\\skills\\avatar"
    """
    if not raw:
        return raw
    if raw.startswith("-> "):
        inner_w = max(0, max_width - 3) if max_width > 0 else 0
        return f"-> {truncate_path(raw[3:], inner_w, ellipsis)}"
    if " -> " in raw:
        left, right = raw.split(" -> ", 1)
        combined = f"{shorten_home(left)} -> {shorten_home(right)}"
        if max_width <= 0 or len(combined) <= max_width:
            return combined
        budget = max(12, max_width - 4)
        right_w = max(8, int(budget * 0.58))
        left_w = max(6, budget - right_w)
        return f"{truncate_path(left, left_w, ellipsis)} -> {truncate_path(right, right_w, ellipsis)}"

    compact = shorten_home(raw)
    if max_width <= 0 or len(compact) <= max_width:
        return compact

    url_match = URL_SCHEME_RE.match(compact)
    if url_match:
        origin, rest = url_match.group(1), url_match.group(2) or ""
        parts = [p for p in rest.split("/") if p]
        if len(parts) >= 2:
            best = f"{origin}/{ellipsis}/{parts[-1]}"
            if len(best) <= max_width:
                idx = len(parts) - 2
                while idx >= 1:
                    trial = f"{origin}/{ellipsis}/{'/'.join(parts[idx:])}"
                    if len(trial) <= max_width:
                        best = trial
                        idx -= 1
                    else:
                        break
                return best
        return truncate_middle(compact, max_width, ellipsis)

    sep = "\\" if ("\\" in compact and "/" not in compact) else "/"
    parts = compact.split(sep)
    non_empty = [p for p in parts if p]
    if len(non_empty) >= 3:
        prefix = sep if parts[0] == "" else ""
        head = [non_empty[0]]
        tail = [non_empty[-1]]

        def render(h: list[str], t: list[str]) -> str:
            return prefix + sep.join([*h, ellipsis, *t])

        best = render(head, tail)
        if len(best) <= max_width:
            lo, hi = 1, len(non_empty) - 2
            while lo <= hi:
                trial_tail = [non_empty[hi], *tail]
                cand = render(head, trial_tail)
                if len(cand) <= max_width:
                    tail, best, hi = trial_tail, cand, hi - 1
                    continue
                trial_head = [*head, non_empty[lo]]
                cand = render(trial_head, tail)
                if len(cand) <= max_width:
                    head, best, lo = trial_head, cand, lo + 1
                    continue
                break
            return best

    return truncate_middle(compact, max_width, ellipsis)


def format_list_compact(
    items: Sequence[str],
    *,
    max_items: int = 6,
    max_item_width: int = 28,
    separator: str = ", ",
) -> str:
    """Format a potentially long list of names into a concise inline summary."""
    cleaned = [_cell(item) for item in items if _cell(item)]
    if not cleaned:
        return "none"
    if _DISPLAY.full:
        return separator.join(cleaned)
    shown = [truncate_middle(item, max_item_width) for item in cleaned[:max_items]]
    extra = len(cleaned) - len(shown)
    return separator.join(shown) + (f" (+{extra} more)" if extra > 0 else "")


# ---------------------------------------------------------------------------
# Column Inference, Width Budgeting & Row Prioritization
# ---------------------------------------------------------------------------


def _infer_column_kind(header: str) -> ColumnKind:
    """Infer semantic column type from a header label.

    Exact numeric/status/type matches are checked before substring path matches
    so headers like ``Files`` resolve as ``number`` instead of ``path``.
    """
    low = header.strip().lower()
    if low in {"count", "files", "chars", "desc chars", "mention lines", "skills"}:
        return "number"
    if low in {"status", "state", "action", "fetch", "git", "result", "mutual", "skill.md only"}:
        return "status"
    if low in {"type", "kind", "mode", "origin", "section", "rule", "phase", "version"}:
        return "type"
    if low in {
        "skill", "agent", "target", "remote", "from", "to", "entry", "parent",
        "where", "setting", "ambiguous name",
    }:
        return "name"
    if any(k in low for k in (
        "path", "target", "source", "dir", "url", "file", "evidence", "instruction",
    )):
        return "path"
    if any(k in low for k in (
        "detail", "issue", "note", "reason", "text", "candidate",
        "error", "accepted", "finding", "suggested",
    )):
        return "detail"
    return "text"


def status_token(value: str) -> str:
    """Map a status/state/action cell value to a semantic theme token."""
    low = value.strip().lower()
    if not low or low in _STATUS_MUTED:
        return "muted"
    if low in _STATUS_ERROR or low.startswith(("missing", "broken", "failed")):
        return "error"
    if low in _STATUS_WARN or low.startswith(("would ", "stale", "unmanaged")):
        return "warn"
    if low in _STATUS_OK:
        return "ok"
    return "info"


def _allocate_widths(
    headers: Sequence[str],
    kinds: Sequence[ColumnKind],
    rows: Sequence[Sequence[str]],
) -> list[int]:
    """Compute column widths that fit inside the current terminal width."""
    available = max(40, _term_width() - (len(headers) * 3 + 1))
    natural = [
        max(len(headers[i]), *(len(row[i]) for row in rows))
        for i in range(len(headers))
    ]
    if _DISPLAY.full:
        return natural

    soft_caps: dict[ColumnKind, int] = {
        "path": 48,
        "detail": 46,
        "name": 28,
        "text": 36,
        "type": 18,
        "status": 18,
        "number": 12,
    }
    mins: dict[ColumnKind, int] = {
        "path": 16,
        "detail": 16,
        "name": 10,
        "text": 10,
        "type": 8,
        "status": 8,
        "number": 5,
    }
    widths = [
        min(natural[i], max(len(headers[i]), soft_caps[kinds[i]]))
        for i in range(len(headers))
    ]

    for shrink_group in ({"detail", "path"}, {"text", "name"}, {"type", "status"}):
        while sum(widths) > available:
            candidates = [
                i for i, k in enumerate(kinds)
                if k in shrink_group and widths[i] > mins[k]
            ]
            if not candidates:
                break
            widest = max(candidates, key=lambda i: widths[i])
            widths[widest] -= 1

    # Guarantee total width fits even on narrow 80-col terminals with 8-10 columns
    while sum(widths) > available:
        candidates = [i for i in range(len(widths)) if widths[i] > 4]
        if not candidates:
            break
        widest = max(candidates, key=lambda i: widths[i])
        widths[widest] -= 1

    return widths


def _format_cell(value: str, kind: ColumnKind, width: int) -> str:
    """Apply middle/path truncation to a cell unless ``--full`` is active."""
    if _DISPLAY.full:
        return shorten_home(value) if kind in {"path", "detail"} else value
    if kind == "path":
        return truncate_path(value, width)
    if kind == "detail":
        if " -> " in value or value.startswith("-> "):
            return truncate_path(value, width)
        return truncate_middle(value, width)
    if kind in {"name", "text"}:
        return truncate_middle(value, width)
    return value


def _cell_token(value: str, kind: ColumnKind) -> str | None:
    if value in {"", "-"}:
        return "muted"
    if kind == "status":
        return status_token(value)
    if kind in {"name", "path", "type", "number"}:
        return kind
    return None


def _cap_rows(
    kinds: Sequence[ColumnKind],
    rows: list[list[str]],
    limit: int | None,
) -> tuple[list[list[str]], str | None]:
    """Cap long tables while surfacing errors, warnings, and active changes first."""
    effective = _DISPLAY.max_rows if limit is None else limit
    if _DISPLAY.full or _DISPLAY.verbose or effective <= 0 or len(rows) <= effective:
        return rows, None

    status_col = next((i for i, k in enumerate(kinds) if k == "status"), None)
    if status_col is not None:
        rank = {"error": 0, "warn": 1, "info": 2, "ok": 3, "muted": 4}
        indexed = list(enumerate(rows))
        indexed.sort(
            key=lambda pair: (
                1 if pair[1][status_col].strip().lower() in _ROUTINE_STATUSES else 0,
                rank.get(status_token(pair[1][status_col]), 3),
                pair[0],
            )
        )
        kept = [r for _, r in indexed[:effective]]
        omitted = [r for _, r in indexed[effective:]]
        breakdown = Counter(r[status_col].strip().lower() or "-" for r in omitted)
        summary = ", ".join(f"{cnt} {lbl}" for lbl, cnt in breakdown.most_common(3))
        footer = (
            f"... showing {effective} of {len(rows)} rows "
            f"({len(omitted)} omitted: {summary}); pass --full or --limit 0 to show all"
        )
        return kept, footer

    omitted_count = len(rows) - effective
    footer = (
        f"... showing {effective} of {len(rows)} rows "
        f"({omitted_count} omitted); pass --full or --limit 0 to show all"
    )
    return rows[:effective], footer


# ---------------------------------------------------------------------------
# Public Display API
# ---------------------------------------------------------------------------


def display_rule(title: str = "") -> None:
    """Render a subtle horizontal section divider."""
    if _DISPLAY.quiet:
        return
    if _rich_on():
        _console().print(Rule(title, style=THEME["border"][0], align="left"))
        return
    prefix = f"-- {title} " if title else ""
    line = prefix + "-" * max(4, min(72, _term_width()) - len(prefix))
    print(_ansi(line, "border"))


def display_table(
    headers: Sequence[Any],
    rows: Sequence[Sequence[Any]],
    *,
    title: str | None = None,
    always: bool = False,
    max_rows: int | None = None,
) -> None:
    """Render a width-aware, color-coded table via Rich or ANSI/ASCII fallback."""
    if (_DISPLAY.quiet and not always) or not rows:
        return

    norm_headers = [_cell(h) for h in headers]
    kinds = [_infer_column_kind(h) for h in norm_headers]
    norm_rows = [[_cell(c) for c in row] for row in rows]
    shown_rows, footer = _cap_rows(kinds, norm_rows, max_rows)
    widths = _allocate_widths(norm_headers, kinds, shown_rows)
    formatted = [
        [_format_cell(row[i], kinds[i], widths[i]) for i in range(len(norm_headers))]
        for row in shown_rows
    ]
    shown_headers = [
        header if _DISPLAY.full else truncate_end(header, widths[i], ".")
        for i, header in enumerate(norm_headers)
    ]

    if _rich_on():
        table = Table(
            title=_rich_text(title, "title") if title else None,
            caption=_rich_text(footer, "muted") if footer else None,
            box=rich_box.ROUNDED if rich_box else None,
            border_style=THEME["border"][0],
            header_style=THEME["header"][0],
            title_justify="left",
            caption_justify="left",
            pad_edge=True,
        )
        for header, kind, width in zip(shown_headers, kinds, widths):
            table.add_column(
                header,
                justify="right" if kind == "number" else "left",
                max_width=None if _DISPLAY.full else width,
                no_wrap=not _DISPLAY.full,
                overflow="fold" if _DISPLAY.full else "crop",
            )
        for row in formatted:
            table.add_row(*[
                _rich_text(cell, _cell_token(cell, kind))
                for cell, kind in zip(row, kinds)
            ])
        _console().print(table)
        return

    col_w = [
        max(len(shown_headers[i]), *(len(r[i]) for r in formatted))
        for i in range(len(shown_headers))
    ]
    sep = _ansi("+" + "+".join("-" * (w + 2) for w in col_w) + "+", "border")

    def render_row(cells: Sequence[str], *, is_header: bool = False) -> str:
        rendered: list[str] = []
        for i, cell in enumerate(cells):
            padded = (
                cell.rjust(col_w[i])
                if (not is_header and kinds[i] == "number")
                else cell.ljust(col_w[i])
            )
            token = "header" if is_header else _cell_token(cell, kinds[i])
            rendered.append(_ansi(padded, token))
        pipe = _ansi("|", "border")
        return f"{pipe} " + f" {pipe} ".join(rendered) + f" {pipe}"

    if title:
        print(_ansi(title, "title"))
    print(sep)
    print(render_row(shown_headers, is_header=True))
    print(sep)
    for row in formatted:
        print(render_row(row))
    print(sep)
    if footer:
        print(_ansi(footer, "muted"))


def display_banner(title: str, lines: Iterable[str], *, level: str = "warning") -> None:
    """Render an attention banner (never suppressed by --quiet)."""
    token = {
        "warning": "warn",
        "error": "error",
        "info": "info",
        "success": "ok",
    }.get(level, "warn")
    max_w = max(44, _term_width() - 6)
    cleaned = [
        truncate_path(_cell(line), max_w) if not _DISPLAY.full else _cell(line)
        for line in lines
        if _cell(line)
    ]
    body = "\n".join(cleaned)

    if _rich_on():
        _console().print(
            Panel(
                Text(body),
                title=_rich_text(f" {title} ", token),
                title_align="left",
                border_style=THEME[token][0],
                box=rich_box.ROUNDED if rich_box else None,
            )
        )
        return

    width = max([len(title), *(len(line) for line in cleaned), 20])
    bar = _ansi("+" + "-" * (width + 2) + "+", token)
    pipe = _ansi("|", token)
    print(bar)
    print(f"{pipe} {_ansi(title.ljust(width), token)} {pipe}")
    print(bar)
    for line in cleaned:
        print(f"{pipe} {line.ljust(width)} {pipe}")
    print(bar)


def display_kv(
    pairs: Sequence[tuple[str, Any]],
    *,
    title: str | None = None,
    always: bool = False,
) -> None:
    """Render a compact key/value summary panel."""
    if (_DISPLAY.quiet and not always) or not pairs:
        return
    max_val = max(24, _term_width() - 32)
    formatted_pairs: list[tuple[str, str]] = []
    for key, val in pairs:
        k_str, v_str = _cell(key), _cell(val)
        if not _DISPLAY.full:
            if any(w in k_str.lower() for w in ("registry", "path", "source", "root", "dir", "remote")):
                v_str = truncate_path(v_str, max_val)
            else:
                v_str = truncate_middle(v_str, max_val)
        formatted_pairs.append((k_str, v_str))

    if _rich_on():
        grid = Table.grid(padding=(0, 2))
        grid.add_column(style=THEME["key"][0], no_wrap=True)
        grid.add_column(overflow="fold")
        for k_str, v_str in formatted_pairs:
            k_low = k_str.lower()
            if any(w in k_low for w in ("registry", "path", "source", "remote")):
                tok: str | None = "path"
            elif v_str.isdigit():
                tok = "number"
            elif v_str in {"-", "none", "0"}:
                tok = "muted"
            else:
                tok = None
            grid.add_row(k_str, _rich_text(v_str, tok))
        _console().print(
            Panel(
                grid,
                title=_rich_text(f" {title} ", "title") if title else None,
                title_align="left",
                border_style=THEME["border"][0],
                box=rich_box.ROUNDED if rich_box else None,
                expand=False,
            )
        )
        return

    display_table(["Setting", "Value"], formatted_pairs, title=title, always=always, max_rows=0)


def display_command_report(
    command: str,
    *,
    settings: Sequence[tuple[str, Any]],
    flags: Sequence[str],
    implicit: bool = False,
) -> None:
    """Render the compact command settings header card."""
    if _DISPLAY.quiet:
        return
    pairs = list(settings)
    pairs.append(("Flags", ", ".join(flags) if flags else "none"))
    title = f"manager {command}" + (" (default)" if implicit else "")
    display_kv(pairs, title=title)


def display_counts(counts: Counter[str], *, title: str = "summary") -> None:
    """Render an inline color-coded strip summarizing operation result counts."""
    if _DISPLAY.quiet or not counts:
        return
    order = [
        "linked", "relinked", "copied", "updated", "restored", "repaired",
        "replaced", "created", "unlinked", "removed", "unchanged", "kept",
        "skipped", "protected", "absent",
        "would link", "would relink", "would copy", "would update",
        "would restore", "would repair", "would replace", "would create",
        "failed",
    ]
    ordered = [(name, counts[name]) for name in order if counts.get(name)]
    ordered.extend((name, cnt) for name, cnt in sorted(counts.items()) if name not in order and cnt)
    if not ordered:
        return

    if _rich_on():
        line = Text()
        line.append(f"{title}: ", style=THEME["title"][0])
        for idx, (label, count) in enumerate(ordered):
            if idx:
                line.append("  |  ", style=THEME["muted"][0])
            tok = status_token(label)
            line.append(f"{label} ", style=THEME[tok][0])
            line.append(str(count), style=THEME["key"][0])
        _console().print(line)
        return

    parts = [
        f"{_ansi(label, status_token(label))} {_ansi(str(count), 'key')}"
        for label, count in ordered
    ]
    print(f"{_ansi(title + ':', 'title')} " + _ansi(" | ", "muted").join(parts))


def display_info(message: str) -> None:
    """Render a styled informational line."""
    if _DISPLAY.quiet:
        return
    raw = _cell(message)
    text = raw if _DISPLAY.full else truncate_path(raw, max(40, _term_width() - 8))
    if _rich_on():
        line = Text()
        line.append("info ", style=THEME["info"][0])
        line.append(text)
        _console().print(line)
        return
    print(f"{_ansi('[info]', 'info')} {text}")


def display_ok(message: str) -> None:
    """Render a styled success line."""
    if _DISPLAY.quiet:
        return
    raw = _cell(message)
    text = raw if _DISPLAY.full else truncate_path(raw, max(40, _term_width() - 8))
    if _rich_on():
        line = Text()
        line.append("ok   ", style=THEME["ok"][0])
        line.append(text)
        _console().print(line)
        return
    print(f"{_ansi('[ok]', 'ok')} {text}")


def display_warn(message: str) -> None:
    """Render a styled warning line to stderr."""
    raw = _cell(message)
    text = raw if _DISPLAY.full else truncate_path(raw, max(40, _term_width() - 8))
    if _rich_on():
        line = Text()
        line.append("warn ", style=THEME["warn"][0])
        line.append(text)
        _console(stderr=True).print(line)
        return
    print(f"{_ansi('[warn]', 'warn')} {text}", file=sys.stderr)


def display_error(message: str) -> None:
    """Render a styled error line to stderr."""
    text = _cell(message)
    if _rich_on():
        line = Text()
        line.append("err  ", style=THEME["error"][0])
        line.append(text)
        _console(stderr=True).print(line)
        return
    print(f"{_ansi('[error]', 'error')} {text}", file=sys.stderr)


# ---------------------------------------------------------------------------
# paths and small filesystem helpers
# ---------------------------------------------------------------------------


def home_dir() -> Path:
    override = os.environ.get("MANAGER_HOME")
    return Path(override).expanduser() if override else Path.home()


_AGENTS_CACHE: dict[str, dict[str, Any]] | None = None


def _agent_path(raw: str) -> Path:
    """A stored path may be absolute (user-set) or relative to the home
    directory (seeded default)."""
    path = Path(raw).expanduser()
    return path if path.is_absolute() else home_dir() / path


def agents_all(*, include_removed: bool = False) -> dict[str, dict[str, Any]]:
    """The targets table (stored as the agents table) as {name:
    {skill_dir, md_paths, origin}}; removal tombstones are hidden unless asked for."""
    global _AGENTS_CACHE
    if _AGENTS_CACHE is None:
        conn = db_connect()
        try:
            rows = conn.execute(
                "SELECT name, skill_dir, md_paths, origin FROM agents ORDER BY name"
            ).fetchall()
        finally:
            conn.close()
        parsed: dict[str, dict[str, Any]] = {}
        for name, skill_dir, md_raw, origin in rows:
            try:
                mds = json.loads(md_raw)
            except (json.JSONDecodeError, TypeError):
                mds = []
            parsed[name] = {"skill_dir": skill_dir,
                            "md_paths": [str(m) for m in mds if str(m)],
                            "origin": origin}
        _AGENTS_CACHE = parsed
    if include_removed:
        return dict(_AGENTS_CACHE)
    return {n: r for n, r in _AGENTS_CACHE.items() if r["origin"] != "removed"}


_AGENT_ALIASES_CACHE: dict[str, str] | None = None


def agent_aliases_all() -> dict[str, str]:
    """User-defined target aliases as {alias: target name}."""
    global _AGENT_ALIASES_CACHE
    if _AGENT_ALIASES_CACHE is None:
        conn = db_connect()
        try:
            rows = conn.execute(
                "SELECT alias, target FROM agent_aliases ORDER BY alias"
            ).fetchall()
        finally:
            conn.close()
        _AGENT_ALIASES_CACHE = {alias: target for alias, target in rows}
    return dict(_AGENT_ALIASES_CACHE)


def _agents_cache_clear() -> None:
    global _AGENTS_CACHE, _AGENT_ALIASES_CACHE
    _AGENTS_CACHE = None
    _AGENT_ALIASES_CACHE = None


def agent_names() -> list[str]:
    return list(agents_all())


def resolve_target_name(item: str) -> str | None:
    """Resolve a --targets/claim token to a canonical target name: built-in
    alias, target name, then user alias. None when nothing matches."""
    name = ALIASES.get(item, item)
    if name in agents_all():
        return name
    target = agent_aliases_all().get(item)
    if target is not None and target in agents_all():
        return target
    return None


def agent_alias_set(alias: str, target: str) -> tuple[str, str]:
    """Point alias at target. The alias must be unused: not a target name,
    not another alias, not a built-in alias key, not a command name."""
    alias = alias.strip().lower()
    target = target.strip().lower()
    if not AGENT_NAME_RE.match(alias):
        raise ManagerError(
            f"invalid alias '{alias}': lowercase letters, digits, dot, dash, "
            f"underscore, starting alphanumeric, max 32 characters"
        )
    visible = agents_all()
    if target not in visible:
        raise ManagerError(
            f"unknown target '{target}' (known: {', '.join(agent_names()) or 'none'})"
        )
    if alias in visible:
        raise ManagerError(
            f"'{alias}' is already a target name; an alias cannot shadow it"
        )
    aliases = agent_aliases_all()
    if alias in aliases:
        if aliases[alias] == target:
            return "unchanged", f"'{alias}' -> '{target}'"
        raise ManagerError(
            f"alias '{alias}' already points to '{aliases[alias]}'; "
            f"remove it first with `targets --unalias {alias}`"
        )
    if alias in ALIASES or alias in COMMANDS:
        raise ManagerError(f"'{alias}' is already used as a built-in alias or command name")
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO agent_aliases (alias, target, created_at) VALUES (?, ?, ?)",
            (alias, target, datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()
    _agents_cache_clear()
    return "added", f"'{alias}' -> '{target}'"


def agent_alias_remove(alias: str) -> str:
    alias = alias.strip().lower()
    aliases = agent_aliases_all()
    if alias not in aliases:
        raise ManagerError(
            f"alias '{alias}' is not defined (known: "
            f"{', '.join(aliases) or 'none'})"
        )
    conn = db_connect()
    try:
        conn.execute("DELETE FROM agent_aliases WHERE alias = ?", (alias,))
        conn.commit()
    finally:
        conn.close()
    _agents_cache_clear()
    return f"'{alias}' -> '{aliases[alias]}'"



def agent_skill_dir(agent: str) -> Path:
    row = agents_all().get(agent)
    if row is None or not row["skill_dir"]:
        raise ManagerError(
            f"target '{agent}' is not registered in the targets table; add it with "
            f"`manager.py targets --register {agent} --skills-dir PATH`"
        )
    return _agent_path(row["skill_dir"])


def agent_md_targets(agent: str) -> list[Path]:
    row = agents_all().get(agent)
    if row is None:
        raise ManagerError(
            f"target '{agent}' is not registered in the targets table; add it with "
            f"`manager.py targets --register {agent} --skills-dir PATH`"
        )
    return [_agent_path(rel) for rel in row["md_paths"]]


AGENT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,31}$")


def _store_agent_path(raw: str) -> str:
    """Store a user-supplied path as an absolute posix string."""
    return Path(raw).expanduser().absolute().as_posix()


def agents_set(name: str, *, skill_dir: str | None = None,
               md_paths: Sequence[str] | None = None, override: bool = False) -> tuple[str, str]:
    """Register or update one targets row. Returns (status, detail).
    Conflicts - a differing existing row or another target owning the same
    skill dir - raise ManagerError unless force is set."""
    name = name.strip().lower()
    if not AGENT_NAME_RE.match(name):
        raise ManagerError(
            f"invalid target name '{name}': lowercase letters, digits, dot, dash, "
            f"underscore, starting alphanumeric, max 32 characters"
        )
    alias_owner = agent_aliases_all().get(name)
    if alias_owner is not None:
        raise ManagerError(
            f"'{name}' is an alias for target '{alias_owner}'; remove it first "
            f"with `targets --unalias {name}`"
        )
    all_rows = agents_all(include_removed=True)
    visible = agents_all()
    existing = all_rows.get(name)
    tombstoned = existing is not None and existing["origin"] == "removed"
    new_skill = _store_agent_path(skill_dir) if skill_dir else None
    new_mds = [_store_agent_path(p) for p in md_paths] if md_paths else None
    if new_skill is None and new_mds is None:
        raise ManagerError("targets --register needs at least --skills-dir or --instructions")
    if tombstoned and new_skill is None:
        raise ManagerError(f"target '{name}' was removed; re-registering needs --skills-dir")
    if new_skill:
        clash = next((n for n, r in visible.items() if n != name and r["skill_dir"] == new_skill), None)
        if clash and not override:
            raise ManagerError(
                f"conflict: the skill dir '{new_skill}' already belongs to target '{clash}'. "
                f"Pass --force to let '{name}' share it."
            )
    final_skill = new_skill or (existing["skill_dir"] if existing else "")
    final_mds = new_mds if new_mds is not None else (existing["md_paths"] if existing else [])
    if existing is not None and not tombstoned:
        if existing["skill_dir"] == final_skill and existing["md_paths"] == final_mds:
            return "unchanged", f"skill: {final_skill}; md: {', '.join(final_mds) or 'none'}"
        if not override:
            raise ManagerError(
                f"conflict: target '{name}' is already registered as skill '{existing['skill_dir']}'"
                f", md [{', '.join(existing['md_paths']) or 'none'}]; the given values differ. "
                f"Pass --force to replace them."
            )
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO agents (name, skill_dir, md_paths, origin, updated_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(name) DO UPDATE SET skill_dir = excluded.skill_dir, "
            "md_paths = excluded.md_paths, origin = excluded.origin, updated_at = excluded.updated_at",
            (name, final_skill, json.dumps(final_mds), "user",
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()
    _agents_cache_clear()
    status = "added" if existing is None else ("re-registered" if tombstoned else "updated")
    return status, f"skill: {final_skill}; md: {', '.join(final_mds) or 'none'}"


def agents_remove(name: str) -> str:
    """Remove a target. Seeded defaults become tombstones so they never
    re-seed behind the user; user-registered rows are deleted outright."""
    name = name.strip().lower()
    if name not in agents_all():
        raise ManagerError(
            f"target '{name}' is not in the targets table (known: "
            f"{', '.join(agent_names()) or 'none'})"
        )
    conn = db_connect()
    try:
        if name in AGENT_SKILL_SUBDIRS:
            conn.execute(
                "UPDATE agents SET origin = 'removed', skill_dir = '', md_paths = '[]', updated_at = ? "
                "WHERE name = ?",
                (datetime.now().isoformat(timespec="seconds"), name),
            )
        else:
            conn.execute("DELETE FROM agents WHERE name = ?", (name,))
        conn.commit()
    finally:
        conn.close()
    _agents_cache_clear()
    return "tombstoned" if name in AGENT_SKILL_SUBDIRS else "deleted"


def cmd_targets(args: argparse.Namespace) -> int:
    if getattr(args, "inventory", False):
        return cmd_targets_inventory(args)
    if args.register and args.unregister:
        raise ManagerError("--register and --unregister are exclusive")
    if args.alias and args.unalias:
        raise ManagerError("--alias and --unalias are exclusive")
    if args.unregister:
        kind = agents_remove(args.unregister)
        display_info(f"[targets] '{args.unregister}' {kind} (deployments on disk were not touched)")
    if args.register:
        status, detail = agents_set(args.register, skill_dir=args.skills_dir,
                                    md_paths=args.instructions, override=args.force)
        display_info(f"[targets] {status} '{args.register}' - {detail}")
    if args.alias:
        alias, target = args.alias
        status, detail = agent_alias_set(alias, target)
        display_info(f"[targets] alias {status} {detail}")
    if args.unalias:
        detail = agent_alias_remove(args.unalias)
        display_info(f"[targets] alias removed {detail}")
    if args.json:
        rows = agents_all()
        by_target: dict[str, list[str]] = {}
        for alias, target in agent_aliases_all().items():
            by_target.setdefault(target, []).append(alias)
        for name, row in rows.items():
            row = dict(row)
            row["aliases"] = sorted(by_target.get(name, []))
            rows[name] = row
        print(json.dumps({"targets": rows, "aliases": agent_aliases_all()},
                         ensure_ascii=False, indent=2))
        return 0
    if not (args.register or args.unregister or args.list or args.alias or args.unalias):
        display_info("no action given; showing the table (see --help for --register/--unregister)")
    aliases_by_target: dict[str, list[str]] = {}
    for alias, target in agent_aliases_all().items():
        aliases_by_target.setdefault(target, []).append(alias)
    rows = [[name, r["skill_dir"], " | ".join(r["md_paths"]) or "-", r["origin"],
             ", ".join(sorted(aliases_by_target.get(name, []))) or "-"]
            for name, r in sorted(agents_all(include_removed=True).items())]
    display_table(["Target", "Skills dir", "Instruction files", "Origin", "Aliases"], rows,
                  title=f"{len([r for r in rows if r[3] != 'removed'])} targets (targets table)",
                  always=True)
    return 0


def agent_skill_inventory(directory: Path, registry: Path,
                          upstream: dict[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Installed skills in one target directory: name, kind, source.
    Links resolve; managed hard copies carry their record's origin; linked
    skills also carry the upstream repo URL."""
    if upstream is None:
        upstream = upstream_all()
    out: list[dict[str, Any]] = []
    try:
        entries = sorted(directory.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return out
    for entry in entries:
        if entry.name.startswith("."):
            continue
        item: dict[str, Any] | None = None
        if is_link_like(entry):
            kind = "symlink" if entry.is_symlink() else "junction"
            if not has_skill(entry):
                kind = "broken-link"
            item = {"name": entry.name, "kind": kind,
                    "source": os.path.realpath(entry)}
        elif entry.is_dir() and has_skill(entry):
            rec = get_record(registry, entry)
            item = {"name": entry.name,
                    "kind": "managed-copy" if rec else "unmanaged-dir",
                    "source": rec.source if rec else str(entry)}
        if item is not None:
            link = upstream.get(entry.name)
            if link is not None:
                item["upstream"] = link["url"]
            out.append(item)
    return out


def cmd_targets_inventory(args: argparse.Namespace) -> int:
    registry = (args.registry or REGISTRY).expanduser().resolve()
    upstream = upstream_all()
    data = {}
    rows: list[list[str]] = []
    for name in agent_names():
        directory = agent_skill_dir(name)
        items = agent_skill_inventory(directory, registry, upstream)
        data[name] = {"dir": str(directory), "skills": items}
        if not directory.is_dir():
            rows.append([name, "-", "-", "dir absent", "-"])
            continue
        if not items:
            rows.append([name, "-", "-", "no skills installed", "-"])
        for item in items:
            rows.append([name, item["name"], item["kind"], item["source"],
                         item.get("upstream", "-")])
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    total = sum(len(v["skills"]) for v in data.values())
    headers = ["Target", "Skill", "Kind", "Source"]
    if any(item.get("upstream") for v in data.values() for item in v["skills"]):
        headers.append("Upstream")
    else:
        rows = [row[:4] for row in rows]
    display_table(headers, rows,
                  title=f"target inventory ({len(data)} targets, {total} installed skills)",
                  always=True)
    return 0


def resolve_agent_dir(raw: str) -> tuple[Path, str]:
    """A targets-table name (or alias), or a direct folder path."""
    name = raw.strip().lower()
    resolved = resolve_target_name(name)
    if resolved is not None:
        return agent_skill_dir(resolved), resolved
    path = Path(raw).expanduser().absolute()
    return path, f"path:{path.as_posix()}"


def cmd_claim(args: argparse.Namespace, registry: Path) -> int:
    """Claim X into Y: Y ends with X's skill set. Modes: override (default)
    replaces shared entries, adds missing, and removes Y's manager-owned
    extras (unmanaged folders protected unless --force); --append adds only
    what Y lacks, deduped by name, never touching existing entries."""
    src_dir, src_label = resolve_agent_dir(args.from_agent)
    dst_dir, dst_label = resolve_agent_dir(args.into_agent)
    if same_path(src_dir, dst_dir):
        raise ManagerError("claim source and destination are the same folder")
    if is_under(dst_dir, registry):
        raise ManagerError("refusing to claim INTO the registry itself")
    if args.append and args.force:
        raise ManagerError("--append never removes; --force is meaningless with it")
    if not src_dir.is_dir():
        raise ManagerError(f"source '{src_label}' has no skills folder at {src_dir}")
    src_items = agent_skill_inventory(src_dir, registry)
    if not src_items:
        raise ManagerError(
            f"source '{src_label}' has no installed skills - refusing to claim an empty "
            f"set into '{dst_label}' (name a populated source, or remove entries explicitly)")
    src_items = [i for i in src_items if i["kind"] != "broken-link"]

    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0
    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    src_names = {i["name"] for i in src_items}
    for item in src_items:
        dest = dst_dir / item["name"]
        existing = is_link_like(dest) or dest.is_dir()
        if args.append and existing:
            rows.append([item["name"], src_label, dst_label, "kept",
                         "already installed (append never touches existing)"])
            counts["kept"] += 1
            continue
        mode = "symlink" if item["kind"] in ("symlink", "junction") else "hard-copy"
        source = Path(item["source"])
        # override replaces a same-named UNMANAGED folder: back it up first
        note_extra = ""
        if (existing and not args.append and not args.dry_run
                and not is_link_like(dest) and dest.is_dir()
                and get_record(registry, dest) is None):
            if not args.no_backup:
                archive = backup_dirs([dest], "claim-replace-backup")
                if archive is not None:
                    note_extra = f"; replaced unmanaged folder backed up as {archive.name}"
        status, detail = deploy_skill(
            source, dest, mode=mode, force=not args.append, agent=dst_label,
            registry=registry, dry_run=args.dry_run)
        rows.append([item["name"], str(source), dst_label, status, detail + note_extra])
        counts[status] += 1
        if status == "failed":
            failures += 1

    removed = 0
    if not args.append:
        for extra in agent_skill_inventory(dst_dir, registry):
            if extra["name"] in src_names:
                continue
            entry = dst_dir / extra["name"]
            if extra["kind"] == "broken-link" or is_link_like(entry):
                if not args.dry_run:
                    remove_entry(entry)
                rows.append([extra["name"], dst_label, "-",
                             "would unlink" if args.dry_run else "unlinked", "extra entry removed"])
                removed += 1
            elif extra["kind"] == "managed-copy":
                archive = None
                if not args.dry_run:
                    if not args.no_backup:
                        archive = backup_dirs([entry], "claim-remove-backup")
                    remove_tree_local(entry)
                    drop_record(registry, entry)
                rows.append([extra["name"], dst_label, "-",
                             "would remove copy" if args.dry_run else "removed copy",
                             "managed extra" + (f"; backup {archive.name}" if archive else "")])
                removed += 1
            elif args.force:
                archive = None
                if not args.dry_run:
                    if not args.no_backup:
                        archive = backup_dirs([entry], "claim-remove-backup")
                    remove_tree_local(entry)
                rows.append([extra["name"], dst_label, "-",
                             ("would remove" if args.dry_run else "removed") + " unmanaged",
                             "forced" + (f"; backup {archive.name}" if archive else "")])
                removed += 1
            else:
                rows.append([extra["name"], dst_label, "-", "protected",
                             "unmanaged folder not in source (use --force)"])
                counts["protected"] += 1
    counts["removed"] = removed
    display_table(["Skill", "From", "To", "Action", "Detail"], rows,
                  title=f"claim {src_label} -> {dst_label} "
                        f"({'append' if args.append else 'override'})",
                  always=True)
    display_counts(counts)
    summary = (f"[claim] {dst_label} now has {len(src_names)} of {src_label}'s skill set; "
               f"{counts.get('kept', 0)} kept, {removed} extra(s) removed")
    if args.dry_run:
        summary += " (dry run - nothing changed)"
    display_info(summary)
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# remote skills: git-backed sources outside the registry
# ---------------------------------------------------------------------------

def remote_cache_root() -> Path:
    return db_path().parent / "remotes"


def _clear_readonly(func, path, *args) -> None:
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def remove_checkout_tree(path: Path) -> None:
    """Delete a manager-owned checkout. Git keeps loose objects read-only,
    which silently defeats rmtree(ignore_errors=True) on Windows."""
    if not path.exists():
        return
    try:
        shutil.rmtree(path, onexc=_clear_readonly)
    except TypeError:  # Python without onexc
        shutil.rmtree(path, onerror=_clear_readonly)


def remotes_all() -> dict[str, dict[str, Any]]:
    conn = db_connect()
    try:
        rows = conn.execute(
            "SELECT name, url, subpath, ref, head, added_at, updated_at FROM remotes ORDER BY name"
        ).fetchall()
    finally:
        conn.close()
    return {r[0]: {"name": r[0], "url": r[1], "subpath": r[2], "ref": r[3],
                   "head": r[4], "added_at": r[5], "updated_at": r[6]} for r in rows}


def remote_get(name: str) -> dict[str, Any] | None:
    return remotes_all().get(name.strip().lower())


def remote_upsert(name: str, url: str, subpath: str, ref: str, force: bool) -> str:
    """Register (or re-register) a remote. Returns added/updated/unchanged."""
    if not REMOTE_URL_RE.match(url) and not (os.path.isabs(url) and os.path.exists(url)):
        raise ManagerError(
            f"unsupported remote url '{url}': need https://, ssh://, git@host:path or an "
            "existing absolute local repo path")
    if not REMOTE_NAME_RE.match(name):
        raise ManagerError(f"invalid remote name '{name}': lowercase letters, digits, dot, "
                           "dash, underscore, max 64")
    existing = remote_get(name)
    if existing and existing["url"] != url and not force:
        raise ManagerError(
            f"conflict: remote '{name}' already points at '{existing['url']}'; "
            f"pass --force to re-point it to '{url}'.")
    status = "added" if existing is None else (
        "unchanged" if (existing["url"], existing["subpath"], existing["ref"]) == (url, subpath, ref)
        else "updated")
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO remotes (name, url, subpath, ref, added_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(name) DO UPDATE SET url = excluded.url, "
            "subpath = excluded.subpath, ref = excluded.ref, updated_at = excluded.updated_at",
            (name, url, subpath, ref, datetime.now().isoformat(timespec="seconds"),
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()
    return status


def remote_delete(name: str) -> None:
    conn = db_connect()
    try:
        cur = conn.execute("DELETE FROM remotes WHERE name = ?", (name,))
        conn.commit()
    finally:
        conn.close()
    if cur.rowcount == 0:
        raise ManagerError(f"no such remote '{name}' (known: "
                           f"{', '.join(remotes_all()) or 'none'})")


def derive_remote_name(url: str, subpath: str) -> str:
    def tail_of(raw: str) -> str:
        return raw.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
    tail = tail_of(subpath or url)
    if tail in ("", "."):
        tail = tail_of(url)
    slug = re.sub(r"\.git$", "", tail)
    slug = re.sub(r"[^a-z0-9._-]+", "-", slug.lower()).strip("-.")[:64].strip("-.")
    return slug or "remote"


REMOTE_URL_RE = re.compile(r"^(https://|ssh://|git@)")
REMOTE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


def remote_checkout(info: dict[str, Any]) -> Path:
    return remote_cache_root() / info["name"]


def remote_root(info: dict[str, Any]) -> Path | None:
    """The skill-search root inside the checkout (subpath), if fetched."""
    dest = remote_checkout(info) / info["subpath"] if info["subpath"] else remote_checkout(info)
    return dest if dest.is_dir() else None


def remote_skill_dirs(info: dict[str, Any]) -> list[Path]:
    root = remote_root(info)
    if root is None:
        return []
    if has_skill(root):
        return [root]
    return walk_skills(root)


def remote_fetch(info: dict[str, Any]) -> tuple[str, str]:
    """Clone or refresh the checkout. Manager owns this directory entirely."""
    name, url, ref = info["name"], info["url"], info["ref"]
    dest = remote_checkout(info)
    if (dest / ".git").exists():
        origin = _git(dest, "config", "--get", "remote.origin.url")
        if origin != url:
            remove_checkout_tree(dest)  # cache is manager-owned; re-clone
        else:
            before = _git(dest, "rev-parse", "HEAD")
            if ref:
                fetch_specs = [ref]
                resolve = "FETCH_HEAD"
            else:
                fetch_specs = ["+refs/heads/*:refs/remotes/origin/*"]
                resolve = "origin/HEAD"
            run = ["git", "-C", str(dest), "fetch", "--quiet", "--depth", "1", "origin",
                   *fetch_specs]
            proc = subprocess.run(run, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=180)
            if proc.returncode != 0:
                return "failed", f"fetch: {proc.stderr.strip()[:200]}"
            if not ref:
                subprocess.run(["git", "-C", str(dest), "remote", "set-head", "origin", "--auto"],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=60)
            proc = subprocess.run(["git", "-C", str(dest), "reset", "--quiet", "--hard",
                                   resolve], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=60)
            if proc.returncode != 0:
                return "failed", f"reset: {proc.stderr.strip()[:200]}"
            after = _git(dest, "rev-parse", "HEAD")
            conn = db_connect()
            try:
                conn.execute("UPDATE remotes SET head = ?, updated_at = ? WHERE name = ?",
                             (after, datetime.now().isoformat(timespec="seconds"), name))
                conn.commit()
            finally:
                conn.close()
            return ("updated" if after != before else "unchanged"), (after or "")[:9]
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "clone", "--quiet", "--depth", "1"]
    cmd += ["--branch", ref] if ref else []
    cmd += [url, str(dest)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=300)
    if proc.returncode != 0:
        remove_checkout_tree(dest)
        return "failed", f"clone: {proc.stderr.strip()[:200]}"
    head = _git(dest, "rev-parse", "HEAD")
    conn = db_connect()
    try:
        conn.execute("UPDATE remotes SET head = ?, updated_at = ? WHERE name = ?",
                     (head, datetime.now().isoformat(timespec="seconds"), name))
        conn.commit()
    finally:
        conn.close()
    return "cloned", (head or "")[:9]


def remote_skill_index() -> dict[str, Path]:
    """name -> skill dir, across fetched remotes (audit support)."""
    out: dict[str, Path] = {}
    for info in remotes_all().values():
        for d in remote_skill_dirs(info):
            out.setdefault(d.name, d)
    return out


def cmd_remote(args: argparse.Namespace) -> int:
    if args.add and args.remove:
        raise ManagerError("--add and --remove are exclusive")
    if args.add:
        name = args.name or derive_remote_name(args.add, args.path or "")
        status = remote_upsert(name, args.add, args.path or "", args.ref or "", args.force)
        info = remote_get(name)
        fstatus, detail = remote_fetch(info)
        rows = [[name, args.add, args.path or "-", args.ref or "-", fstatus, detail]]
        display_table(["Remote", "URL", "Subpath", "Ref", "Fetch", "Head"], rows,
                      title=f"remote {status} '{name}'", always=True)
        return 0 if fstatus != "failed" else 1
    if args.remove:
        info = remote_get(args.remove)
        if info is None:
            raise ManagerError(f"no such remote '{args.remove}' (known: "
                               f"{', '.join(remotes_all()) or 'none'})")
        victims: list[str] = []
        for agent_dir in [agent_skill_dir(a) for a in agent_names()]:
            if not agent_dir.is_dir():
                continue
            for entry in agent_dir.iterdir():
                if is_link_like(entry):
                    try:
                        if os.path.commonpath([os.path.realpath(entry),
                                               str(remote_checkout(info))]) == str(remote_checkout(info)):
                            victims.append(f"{entry.parent.name}/{entry.name}")
                    except (ValueError, OSError):
                        pass
        remote_delete(args.remove)
        remove_checkout_tree(remote_checkout(info))
        display_info(f"[remote] '{args.remove}' unregistered and its manager-owned cache deleted")
        if victims:
            display_warn("target links still point into the removed cache: "
                         + ", ".join(victims) + " - re-point with `skill --remote` or clean with `skill -U`")
        linked = sorted(row["skill"] for row in upstream_all().values()
                        if row["remote"] == args.remove)
        if linked:
            display_warn("upstream links still reference this remote: " + ", ".join(linked)
                         + " - relink them or forget them with `upstream --unlink NAME`")
        return 0
    if args.update:
        targets = args.names or sorted(remotes_all())
        if not targets:
            display_info("no remotes registered; nothing to update")
            return 0
        rows, failures = [], 0
        for name in targets:
            info = remote_get(name.lower())
            if info is None:
                display_error(f"no such remote '{name}'")
                failures += 1
                continue
            status, detail = remote_fetch(info)
            rows.append([name, info["url"], status, detail])
            if status == "failed":
                failures += 1
        display_table(["Remote", "URL", "Fetch", "Head"], rows, title="remote update", always=True)
        return 1 if failures else 0
    data = {}
    rows = []
    for info in remotes_all().values():
        dirs = remote_skill_dirs(info)
        data[info["name"]] = {**info, "cache": str(remote_checkout(info)),
                              "skills": [d.name for d in dirs]}
        rows.append([info["name"], info["url"], info["subpath"] or "-", info["ref"] or "-",
                     str(len(dirs)) if remote_root(info) else "not fetched",
                     info["updated_at"] or info["added_at"]])
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    display_table(["Remote", "URL", "Subpath", "Ref", "Skills", "Updated"], rows,
                  title=f"{len(rows)} remotes (remotes table)", always=True)
    if not rows:
        display_info("no remotes registered; add one with `manager.py remote --add URL` "
                     "or install directly: `manager.py skill --remote URL`")
    return 0


# ---------------------------------------------------------------------------
# upstream provenance: which git repo a locally installed skill came from
# ---------------------------------------------------------------------------


def upstream_all() -> dict[str, dict[str, Any]]:
    conn = db_connect()
    try:
        rows = conn.execute(
            "SELECT skill, url, remote, subpath, skill_dir, ref, head, local, "
            "local_fp, upstream_fp, linked_at, checked_at FROM upstream ORDER BY skill"
        ).fetchall()
    finally:
        conn.close()
    keys = ["skill", "url", "remote", "subpath", "skill_dir", "ref", "head",
            "local", "local_fp", "upstream_fp", "linked_at", "checked_at"]
    return {row[0]: dict(zip(keys, row)) for row in rows}


def upstream_get(name: str) -> dict[str, Any] | None:
    key = name.strip()
    rows = upstream_all()
    if key in rows:
        return rows[key]
    folded = key.casefold()
    for skill, row in rows.items():
        if skill.casefold() == folded:
            return row
    return None


def upstream_upsert(entry: dict[str, Any]) -> None:
    """Insert or re-point one skill's provenance. The original linked_at is
    kept on updates so it keeps meaning 'first linked'."""
    now = datetime.now().isoformat(timespec="seconds")
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO upstream (skill, url, remote, subpath, skill_dir, ref, head, "
            "local, local_fp, upstream_fp, linked_at, checked_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(skill) DO UPDATE SET url = excluded.url, "
            "remote = excluded.remote, subpath = excluded.subpath, "
            "skill_dir = excluded.skill_dir, ref = excluded.ref, head = excluded.head, "
            "local = excluded.local, local_fp = excluded.local_fp, "
            "upstream_fp = excluded.upstream_fp, checked_at = excluded.checked_at",
            (entry["skill"], entry["url"], entry["remote"], entry.get("subpath", ""),
             entry.get("skill_dir", ""), entry.get("ref", ""), entry.get("head", ""),
             entry.get("local", ""), entry.get("local_fp", ""),
             entry.get("upstream_fp", ""), now, now),
        )
        conn.commit()
    finally:
        conn.close()


def upstream_touch(skill: str, head: str, upstream_fp: str, local_fp: str) -> None:
    conn = db_connect()
    try:
        conn.execute(
            "UPDATE upstream SET head = ?, upstream_fp = ?, local_fp = ?, checked_at = ? "
            "WHERE skill = ?",
            (head, upstream_fp, local_fp, datetime.now().isoformat(timespec="seconds"), skill),
        )
        conn.commit()
    finally:
        conn.close()


def upstream_delete(name: str) -> dict[str, Any]:
    row = upstream_get(name)
    if row is None:
        known = ", ".join(sorted(upstream_all())) or "none"
        raise ManagerError(f"no upstream linked to '{name}' (linked: {known})")
    conn = db_connect()
    try:
        conn.execute("DELETE FROM upstream WHERE skill = ?", (row["skill"],))
        conn.commit()
    finally:
        conn.close()
    return row


def upstream_remote(url: str, subpath: str = "", ref: str = "",
                    name: str | None = None, force: bool = False) -> dict[str, Any]:
    """Register (or reuse) and fetch the remote that backs a link."""
    rname = (name or derive_remote_name(url, subpath)).strip().lower()
    remote_upsert(rname, url, subpath, ref, force=force)
    info = remote_get(rname)
    status, detail = remote_fetch(info)
    if status == "failed":
        raise ManagerError(f"remote fetch failed for '{rname}': {detail}")
    display_info(f"[remote] '{rname}': {status} ({detail})")
    return remote_get(rname)


def upstream_skill_dir_in_remote(info: dict[str, Any], skill: str) -> Path | None:
    dirs = remote_skill_dirs(info)
    for directory in dirs:
        if directory.name == skill:
            return directory
    folded = [directory for directory in dirs if directory.name.casefold() == skill.casefold()]
    return folded[0] if len(folded) == 1 else None


def find_local_skill(skill: str, registry: Path, into: str | None = None) -> Path | None:
    """Locate the local copy a link refers to. --into names the skill folder or
    its parent; otherwise installed copies win over the registry source, and a
    real copy wins over a link so updates have something to write into."""
    if into:
        base = Path(into).expanduser().absolute()
        for candidate in (base / skill, base):
            if (candidate.exists() or is_link_like(candidate)) and has_skill(candidate) \
                    and candidate.name == skill:
                return candidate
        raise ManagerError(f"--into '{into}' does not contain a skill named '{skill}'")
    found: list[Path] = []
    for agent in agent_names():
        path = agent_skill_dir(agent) / skill
        if (path.exists() or is_link_like(path)) and has_skill(path):
            found.append(path)
    for entry in load_installs(registry).get("into", {}).values():
        path = Path(entry.get("target", ""))
        if path.name == skill and (path.exists() or is_link_like(path)) and has_skill(path):
            found.append(path)
    try:
        path = resolve_skill(skill, Path.cwd(), registry)
        if has_skill(path):
            found.append(path)
    except ManagerError:
        pass
    if not found:
        return None
    real = [path for path in found if not is_link_like(path)]
    return (real or found)[0]


def _upstream_local_state(row: dict[str, Any]) -> tuple[str, bool]:
    """(kind, modified) for the recorded local copy."""
    if not row["local"]:
        return "unrecorded", False
    local = Path(row["local"])
    if is_link_like(local):
        return "link", False
    if not (local.exists() or local.is_file()):
        return "missing", False
    current = fingerprint_path(local)
    modified = bool(current and row["local_fp"] and current[0] != row["local_fp"])
    return "copy", modified


def _upstream_check(row: dict[str, Any], info: dict[str, Any] | None, *,
                    fetch_status: str | None = None) -> dict[str, Any]:
    """Compare one link's recorded state with the checkout and the local copy."""
    result: dict[str, Any] = {"upstream": "unknown", "local_kind": "unrecorded",
                              "local_state": "unrecorded", "note": ""}
    if info is None:
        result["note"] = "remote entry missing; relink with --link"
        return result
    if fetch_status == "failed":
        result["note"] = "fetch failed; showing recorded state"
    upstream_dir = remote_checkout(info) / row["skill_dir"] if row["skill_dir"] \
        else remote_checkout(info)
    current = fingerprint_path(upstream_dir) if upstream_dir.exists() else None
    if current is None:
        result["note"] = (result["note"] + "; " if result["note"] else "") + \
            "skill folder missing in checkout"
    elif row["upstream_fp"]:
        result["upstream"] = "current" if current[0] == row["upstream_fp"] else "changed"
    kind, modified = _upstream_local_state(row)
    result["local_kind"] = kind
    result["local_state"] = "modified" if modified else ("clean" if kind == "copy" else kind)
    if kind == "link" and result["upstream"] == "changed":
        result["note"] = (result["note"] + "; " if result["note"] else "") + \
            "link follows the cache; run update to record the new head"
    elif kind == "copy" and modified:
        result["note"] = (result["note"] + "; " if result["note"] else "") + \
            "local edits detected; update needs --force"
    return result


def _fetch_for_links(names: Sequence[str]) -> tuple[dict[str, str], dict[str, int]]:
    """Fetch each distinct remote once. Returns ({remote: status}, failures)."""
    statuses: dict[str, str] = {}
    failures: dict[str, int] = {}
    for name in names:
        row = upstream_get(name)
        if row is None or row["remote"] in statuses:
            continue
        info = remote_get(row["remote"])
        if info is None:
            statuses[row["remote"]] = "missing"
            failures[row["remote"]] = 1
            continue
        status, _detail = remote_fetch(info)
        statuses[row["remote"]] = status
        if status == "failed":
            failures[row["remote"]] = 1
    return statuses, failures


def cmd_upstream(args: argparse.Namespace, registry: Path) -> int:
    actions = [bool(args.link), bool(args.unlink), bool(args.update), bool(args.status)]
    if sum(actions) > 1:
        raise ManagerError("--link, --unlink, --update and --status are exclusive")
    if args.link:
        return cmd_upstream_link(args, registry)
    if args.unlink:
        return cmd_upstream_unlink(args)
    if args.update:
        return cmd_upstream_update(args, registry)
    return cmd_upstream_status(args, registry)


def cmd_upstream_link(args: argparse.Namespace, registry: Path) -> int:
    if not args.remote:
        raise ManagerError("--link needs --remote URL: the git repo the skill came from")
    skill = Path(args.link.rstrip("/\\")).name
    if not skill:
        raise ManagerError("--link needs a skill name")
    info = upstream_remote(args.remote, args.path or "", args.ref or "",
                           args.name, force=args.force)
    upstream_dir = upstream_skill_dir_in_remote(info, skill)
    if upstream_dir is None:
        available = ", ".join(sorted(d.name for d in remote_skill_dirs(info))) or "none"
        raise ManagerError(f"'{skill}' is not a skill in remote '{info['name']}' "
                           f"(available: {available})")
    local = find_local_skill(skill, registry, args.into)
    upstream_print = fingerprint_path(upstream_dir)
    local_print = fingerprint_path(local) if local else None
    entry = {
        "skill": skill,
        "url": info["url"],
        "remote": info["name"],
        "subpath": info["subpath"] or "",
        "skill_dir": upstream_dir.relative_to(remote_checkout(info)).as_posix(),
        "ref": info["ref"] or "",
        "head": info["head"] or "",
        "local": str(local) if local else "",
        "local_fp": local_print[0] if local_print else "",
        "upstream_fp": upstream_print[0] if upstream_print else "",
    }
    upstream_upsert(entry)
    rows = [[skill, info["url"], info["ref"] or "-",
             str(local) if local else "not found (metadata only)",
             "linked" if local else "recorded"]]
    if args.json:
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0
    display_table(["Skill", "Upstream", "Ref", "Local copy", "Status"], rows,
                  title=f"upstream linked: {skill}", always=True)
    if local is None:
        display_warn(f"no local copy of '{skill}' was found; the provenance is recorded, "
                     "and `upstream --status` will still check the repo. Pass --into PATH "
                     "next time to point at a specific folder.")
    return 0


def cmd_upstream_unlink(args: argparse.Namespace) -> int:
    row = upstream_delete(args.unlink)
    display_info(f"[upstream] unlinked '{row['skill']}' (files on disk were not touched)")
    return 0


def cmd_upstream_status(args: argparse.Namespace, registry: Path) -> int:
    rows = upstream_all()
    names = [Path(raw.rstrip("/\\")).name for raw in args.skills] or sorted(rows)
    failures = 0
    if args.skills:
        unknown = [name for name in names if upstream_get(name) is None]
        for name in unknown:
            display_error(f"no upstream linked to '{name}'")
        failures += len(unknown)
        names = [name for name in names if upstream_get(name) is not None]
    fetch_status: dict[str, str] = {}
    if not args.offline and names:
        fetch_status, fetch_failures = _fetch_for_links(names)
        failures += len(fetch_failures)
    data: list[dict[str, Any]] = []
    table: list[list[str]] = []
    for name in names:
        row = upstream_get(name)
        if row is None:
            continue
        info = remote_get(row["remote"])
        state = _upstream_check(row, info, fetch_status=fetch_status.get(row["remote"]))
        item = {**row, **state}
        data.append(item)
        table.append([row["skill"], row["url"], row["ref"] or "-",
                      row["local"] or "-", state["local_state"], state["upstream"],
                      state["note"] or "-"])
    if args.json:
        print(json.dumps({"upstream": data}, ensure_ascii=False, indent=2))
        return 1 if failures else 0
    display_table(["Skill", "Upstream", "Ref", "Local copy", "Local state",
                   "Upstream state", "Note"], table,
                  title=f"upstream status ({len(table)} linked skill(s))", always=True)
    if not data:
        display_info("no skills linked to an upstream repo; attach one with "
                     "`manager.py upstream --link NAME --remote URL`")
    return 1 if failures else 0


def cmd_upstream_update(args: argparse.Namespace, registry: Path) -> int:
    rows = upstream_all()
    if args.all or not args.skills:
        names = sorted(rows)
    else:
        names = [Path(raw.rstrip("/\\")).name for raw in args.skills]
        for name in names:
            if upstream_get(name) is None:
                raise ManagerError(f"no upstream linked to '{name}' "
                                   f"(linked: {', '.join(sorted(rows)) or 'none'})")
    if not names:
        display_info("no skills are linked to an upstream repo; nothing to update")
        return 0
    fetched: dict[str, tuple[str, str]] = {}
    table: list[list[str]] = []
    records: list[dict[str, Any]] = []
    failures = 0

    def report(status: str, detail: str, head: str = "-") -> None:
        records.append({"skill": row["skill"], "url": row["url"], "head": head,
                        "status": status, "detail": detail})
        table.append([row["skill"], row["url"], head, status, detail])

    for name in names:
        row = upstream_get(name)
        info = remote_get(row["remote"])
        if info is None:
            report("failed", "remote entry missing; relink with --link")
            failures += 1
            continue
        if info["name"] not in fetched:
            fetched[info["name"]] = remote_fetch(info)
        fstatus, fdetail = fetched[info["name"]]
        if fstatus == "failed":
            report("failed", fdetail)
            failures += 1
            continue
        info = remote_get(info["name"]) or info
        upstream_dir = remote_checkout(info) / row["skill_dir"] if row["skill_dir"] \
            else remote_checkout(info)
        upstream_print = fingerprint_path(upstream_dir)
        if upstream_print is None:
            report("failed", "skill folder missing in the checkout")
            failures += 1
            continue
        head = info["head"] or row["head"]
        if not row["local"]:
            report("recorded", "no local copy; upstream baseline refreshed", head)
            upstream_touch(row["skill"], head, upstream_print[0], "")
            continue
        local = Path(row["local"])
        if is_link_like(local):
            if is_under(Path(os.path.realpath(local)), remote_checkout(info)):
                upstream_touch(row["skill"], head, upstream_print[0], upstream_print[0])
                report("current", "link follows the refreshed cache", head)
            else:
                report("skipped",
                       f"link points outside this remote ({os.path.realpath(local)})", head)
                failures += 1
            continue
        if not local.exists():
            report("skipped",
                   "recorded local copy is missing; relink with --link --into PATH", head)
            failures += 1
            continue
        local_print = fingerprint_path(local)
        modified = bool(local_print and row["local_fp"] and local_print[0] != row["local_fp"])
        if modified and not args.force:
            report("skipped",
                   "local copy was modified; use --force to overwrite (backed up first)", head)
            failures += 1
            continue
        if is_under(local, registry) and not args.force:
            report("skipped", "local copy is a registry source; use --force to overwrite it", head)
            failures += 1
            continue
        if args.dry_run:
            report("would update", f"copy {upstream_print[1]} file(s) into {local}", head)
            continue
        backup = None
        if not args.no_backup:
            backup = backup_dirs([local], "upstream-update-backup")
        try:
            remove_entry(local)
            install_copy(upstream_dir, local)
        except OSError as exc:
            report("failed", str(exc), head)
            failures += 1
            continue
        remember_copy(registry, local.name, upstream_dir, local)
        upstream_touch(row["skill"], head, upstream_print[0], upstream_print[0])
        detail = f"copied into {local}"
        if backup is not None:
            detail += f"; backup {backup.name}"
        report("updated", detail, head)
    if args.json:
        print(json.dumps({"updated": records}, ensure_ascii=False, indent=2))
        return 1 if failures else 0
    display_table(["Skill", "Upstream", "Head", "Status", "Detail"], table,
                  title="upstream update", always=True)
    return 1 if failures else 0


def is_reparse(path: Path) -> bool:
    """True for symlinks and junctions on Windows (and symlinks elsewhere)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)) or stat.S_ISLNK(st.st_mode)


def is_link_like(path: Path) -> bool:
    return path.is_symlink() or is_reparse(path)


def same_path(a: Path, b: Path) -> bool:
    try:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
    except OSError:
        return False


def has_skill(path: Path) -> bool:
    try:
        return (path / "SKILL.md").is_file()
    except OSError:
        return False


def remove_entry(path: Path) -> str:
    """Remove a link, junction or real entry. Returns the kind removed."""
    if path.is_symlink():
        path.unlink()
        return "symlink"
    if is_reparse(path):
        os.rmdir(path)
        return "junction"
    if path.is_dir():
        shutil.rmtree(path)
        return "directory"
    path.unlink()
    return "file"


def clear_entries(entries: Iterable[Path]) -> None:
    for entry in entries:
        if entry.exists() or is_link_like(entry):
            remove_entry(entry)


def remove_tree_local(path: Path) -> None:
    """Delete a real directory tree WITHOUT following links or junctions:
    nested reparse points are removed as entries, never descended."""
    for entry in os.scandir(path):
        child = Path(entry.path)
        if is_link_like(child):
            remove_entry(child)
        elif entry.is_dir(follow_symlinks=False):
            remove_tree_local(child)
        else:
            child.unlink()
    path.rmdir()


def make_link(source: Path, dest: Path) -> str:
    """Create a directory symlink, falling back to a junction if needed."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(source, dest, target_is_directory=True)
        return "symlink"
    except OSError as exc:
        if _make_junction(source, dest):
            return "junction"
        raise exc


def _make_junction(source: Path, dest: Path) -> bool:
    if os.name != "nt":
        return False
    try:
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dest), str(source)],
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    return result.returncode == 0 and dest.exists()


# ---------------------------------------------------------------------------
# state database (single SQLite file in the OS platform data dir)
# ---------------------------------------------------------------------------


def platform_data_dir() -> Path:
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / DB_APP_DIR


def db_path() -> Path:
    override = os.environ.get("MANAGER_DB")
    if override:
        return Path(override).expanduser()
    return platform_data_dir() / DB_FILE_NAME


def db_connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS kv ("
            "registry TEXT NOT NULL, store TEXT NOT NULL, data TEXT NOT NULL, "
            "updated_at TEXT NOT NULL, PRIMARY KEY (registry, store))"
        )
        _ensure_agents_table(conn)
        _ensure_agent_aliases_table(conn)
        _ensure_remotes_table(conn)
        _ensure_upstream_table(conn)
    except sqlite3.Error:
        conn.close()
        raise
    return conn


def _ensure_agents_table(conn: sqlite3.Connection) -> None:
    """Create the agents table and seed the built-in defaults once per name.
    Rows (including removal tombstones) survive later calls, so a removed
    default is never resurrected behind the user's back. The CLI calls these
    rows "targets"; the table keeps its original name for compatibility."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS agents ("
        "name TEXT PRIMARY KEY, skill_dir TEXT NOT NULL, "
        "md_paths TEXT NOT NULL DEFAULT '[]', "
        "origin TEXT NOT NULL DEFAULT 'seed', updated_at TEXT NOT NULL)"
    )
    now = datetime.now().isoformat(timespec="seconds")
    for name, subdir in AGENT_SKILL_SUBDIRS.items():
        mds = json.dumps([p.as_posix() for p in AGENT_MD_SUBDIRS.get(name, [])])
        conn.execute(
            "INSERT OR IGNORE INTO agents (name, skill_dir, md_paths, origin, updated_at) "
            "VALUES (?, ?, ?, 'seed', ?)",
            (name, subdir.as_posix(), mds, now),
        )
    conn.commit()


def _ensure_agent_aliases_table(conn: sqlite3.Connection) -> None:
    """User-defined short names for targets: alias -> target name. An alias
    may never equal a target name, another alias, a built-in alias key or a
    command name (enforced in agent_alias_set)."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS agent_aliases ("
        "alias TEXT PRIMARY KEY, target TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.commit()


def _ensure_remotes_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS remotes ("
        "name TEXT PRIMARY KEY, url TEXT NOT NULL, subpath TEXT NOT NULL DEFAULT '', "
        "ref TEXT NOT NULL DEFAULT '', head TEXT NOT NULL DEFAULT '', "
        "added_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.commit()


def _ensure_upstream_table(conn: sqlite3.Connection) -> None:
    """Per-skill provenance: which git repo (and folder inside it) a locally
    installed skill came from, plus the fingerprints recorded at the last
    sync. Keyed by the skill's folder name."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS upstream ("
        "skill TEXT PRIMARY KEY, url TEXT NOT NULL, remote TEXT NOT NULL, "
        "subpath TEXT NOT NULL DEFAULT '', skill_dir TEXT NOT NULL DEFAULT '', "
        "ref TEXT NOT NULL DEFAULT '', head TEXT NOT NULL DEFAULT '', "
        "local TEXT NOT NULL DEFAULT '', local_fp TEXT NOT NULL DEFAULT '', "
        "upstream_fp TEXT NOT NULL DEFAULT '', linked_at TEXT NOT NULL, "
        "checked_at TEXT NOT NULL)"
    )
    conn.commit()


def _registry_key(registry: Path) -> str:
    return os.path.normcase(os.path.abspath(str(registry)))


def kv_get(registry: Path, store: str) -> Any | None:
    """Read one store blob; a legacy JSON file is imported (and then removed)."""
    conn = db_connect()
    try:
        row = conn.execute(
            "SELECT data FROM kv WHERE registry = ? AND store = ?",
            (_registry_key(registry), store),
        ).fetchone()
        if row is not None:
            try:
                return json.loads(row[0])
            except json.JSONDecodeError:
                return None
    finally:
        conn.close()
    legacy = registry / LEGACY_STORE_FILES.get(store, "")
    if not LEGACY_STORE_FILES.get(store) or not legacy.is_file():
        return None
    try:
        data = json.loads(legacy.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, dict):
        kv_set(registry, store, data)
        try:
            legacy.unlink()
        except OSError:
            pass
        return data
    return None


def kv_set(registry: Path, store: str, data: Any) -> None:
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO kv (registry, store, data, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(registry, store) DO UPDATE SET data = excluded.data, "
            "updated_at = excluded.updated_at",
            (_registry_key(registry), store, json.dumps(data, indent=2, sort_keys=True),
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# install index: where `--into` placed skills (links included, once lost)
# ---------------------------------------------------------------------------


def load_installs(registry: Path) -> dict[str, Any]:
    data = kv_get(registry, "installs")
    if not isinstance(data, dict):
        return {"version": 1, "into": {}}
    if not isinstance(data.get("into"), dict):
        data["into"] = {}
    return data


def record_install(registry: Path, target: Path, source: Path, mode: str, project: Path) -> None:
    data = load_installs(registry)
    data.setdefault("into", {})[_key(target)] = {
        "skill": target.name,
        "target": str(target),
        "source": str(source),
        "mode": mode,
        "project": str(project),
        "installed_at": datetime.now().isoformat(timespec="seconds"),
    }
    kv_set(registry, "installs", data)


def prune_installs(registry: Path) -> list[str]:
    """Drop index rows whose target path no longer exists. Returns removed keys."""
    data = load_installs(registry)
    into = data.setdefault("into", {})
    removed = [key for key, entry in into.items()
               if not Path(entry.get("target", "")).exists()
               and not is_link_like(Path(entry.get("target", "")))]
    for key in removed:
        del into[key]
    if removed:
        kv_set(registry, "installs", data)
    return removed


# ---------------------------------------------------------------------------
# hard-copy manifest (stored in the kv database)
# ---------------------------------------------------------------------------


@dataclass
class CopyRecord:
    skill: str
    source: str
    target: str
    kind: str  # "dir" or "file"
    fingerprint: str
    target_fingerprint: str
    files: int
    copied_at: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CopyRecord":
        return cls(
            skill=str(data.get("skill", "")),
            source=str(data.get("source", "")),
            target=str(data.get("target", "")),
            kind=str(data.get("kind", "dir")),
            fingerprint=str(data.get("fingerprint", "")),
            target_fingerprint=str(data.get("target_fingerprint", "")),
            files=int(data.get("files", 0) or 0),
            copied_at=str(data.get("copied_at", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill,
            "source": self.source,
            "target": self.target,
            "kind": self.kind,
            "fingerprint": self.fingerprint,
            "target_fingerprint": self.target_fingerprint,
            "files": self.files,
            "copied_at": self.copied_at,
        }


def _key(path: Path | str) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def load_manifest(registry: Path) -> dict[str, Any]:
    data = kv_get(registry, "copies")
    if not isinstance(data, dict):
        return {"version": 1, "copies": {}}
    data.setdefault("version", 1)
    copies = data.setdefault("copies", {})
    if not isinstance(copies, dict):
        data["copies"] = {}
    return data


def save_manifest(registry: Path, data: dict[str, Any]) -> None:
    kv_set(registry, "copies", data)


def load_records(registry: Path) -> dict[str, CopyRecord]:
    data = load_manifest(registry)
    records: dict[str, CopyRecord] = {}
    for key, value in data.get("copies", {}).items():
        if isinstance(value, dict):
            records[str(key)] = CopyRecord.from_dict(value)
    return records


def get_record(registry: Path, target: Path) -> CopyRecord | None:
    return load_records(registry).get(_key(target))


def record_copy(registry: Path, record: CopyRecord) -> None:
    data = load_manifest(registry)
    data.setdefault("copies", {})[_key(record.target)] = record.to_dict()
    save_manifest(registry, data)


def drop_record(registry: Path, target: Path) -> None:
    data = load_manifest(registry)
    copies = data.setdefault("copies", {})
    if _key(target) in copies:
        del copies[_key(target)]
        save_manifest(registry, data)


def drop_install(registry: Path, target: Path) -> bool:
    """Remove the --into install index row for a target, if present."""
    data = load_installs(registry)
    into = data.setdefault("into", {})
    if _key(target) in into:
        del into[_key(target)]
        kv_set(registry, "installs", data)
        return True
    return False


def is_under(child: Path, parent: Path) -> bool:
    try:
        child_s = os.path.normcase(os.path.abspath(child))
        parent_s = os.path.normcase(os.path.abspath(parent))
        return os.path.commonpath([child_s, parent_s]) == parent_s
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# fingerprints and concurrent reading
# ---------------------------------------------------------------------------


def iter_files(root: Path) -> Iterable[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            name
            for name in dirnames
            if name not in SKIP_NAMES
            and not name.startswith(".")
            and not is_link_like(Path(dirpath) / name)
        ]
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if not is_link_like(path):
                yield path


def hash_file(path: Path) -> str | None:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def fingerprint_path(path: Path) -> tuple[str, int] | None:
    """Hash a file or directory tree. Returns (fingerprint, file_count)."""
    if not path.exists():
        return None
    if path.is_file():
        digest = hash_file(path)
        return (digest, 1) if digest else None
    if not path.is_dir():
        return None
    entries: list[str] = []
    for file_path in iter_files(path):
        rel = file_path.relative_to(path).as_posix()
        digest = hash_file(file_path)
        entries.append(f"{rel}:{digest or 'unreadable'}")
    combined = hashlib.sha256("\n".join(sorted(entries)).encode("utf-8")).hexdigest()
    return combined, len(entries)


def map_concurrent(func: Callable[[Any], Any], items: Iterable[Any], jobs: int) -> list[Any]:
    values = list(items)
    if len(values) <= 1 or jobs <= 1:
        return [func(value) for value in values]
    with ThreadPoolExecutor(max_workers=min(jobs, len(values))) as pool:
        return list(pool.map(func, values))


# ---------------------------------------------------------------------------
# synchronization audit
# ---------------------------------------------------------------------------


@dataclass
class SyncIssue:
    kind: str  # "hard-copy", "link", "folder", "agent-md" or "unmanaged"
    skill: str
    target: str
    state: str
    detail: str


def audit_all(registry: Path, agents: Sequence[str], jobs: int) -> list[SyncIssue]:
    """Check hard copies and links against their recorded/source state."""
    issues: list[SyncIssue] = []
    seen: set[tuple[str, str, str, str]] = set()

    def add(kind: str, skill: str, target: Path | str, state: str, detail: str) -> None:
        key = (kind, skill, str(target), state)
        if key in seen:
            return
        seen.add(key)
        issues.append(SyncIssue(kind, skill, str(target), state, detail))

    records = list(load_records(registry).values())
    paths = sorted({record.source for record in records} | {record.target for record in records})
    prints = dict(zip(paths, map_concurrent(lambda p: fingerprint_path(Path(p)), paths, jobs)))

    for record in records:
        source = Path(record.source)
        target = Path(record.target)
        if not source.exists():
            add("hard-copy", record.skill, target, "missing-source", "the recorded source no longer exists")
            continue
        if is_link_like(target):
            if target.exists():
                add("hard-copy", record.skill, target, "target-replaced",
                    f"a link now points at {os.path.realpath(target)}")
            else:
                add("hard-copy", record.skill, target, "missing-target", "the link at the copy location is broken")
            continue
        if not target.exists():
            add("hard-copy", record.skill, target, "missing-target", "the hard copy is missing")
            continue

        source_print = prints.get(record.source)
        target_print = prints.get(record.target)
        if source_print is None:
            add("hard-copy", record.skill, target, "source-unreadable", "cannot read the source to compare")
            continue
        if target_print is None:
            add("hard-copy", record.skill, target, "target-unreadable", "cannot read the copy to compare")
            continue

        source_changed = source_print[0] != record.fingerprint
        target_changed = target_print[0] != record.target_fingerprint
        if source_changed and target_changed:
            add("hard-copy", record.skill, target, "both-changed",
                "source and copy changed since the last copy; run `skill --refresh --force` after review")
        elif source_changed:
            add("hard-copy", record.skill, target, "source-changed",
                "source changed; run `skill --refresh` to re-copy")
        elif target_changed:
            add("hard-copy", record.skill, target, "target-modified",
                "copy was edited locally; `skill --refresh --force` overwrites it")

    known = registry_skills(registry)
    nested = nested_skill_index(registry)
    remote_index = remote_skill_index()
    locked = load_lockfile(registry).get("locked", {})
    record_keys = set(load_records(registry))
    expected_md = registry / AGENT_SOURCE
    for agent in agents:
        for md_target in agent_md_targets(agent):
            if is_link_like(md_target):
                if not md_target.exists():
                    add("agent-md", "AGENTS.md", md_target, "broken-link",
                        f"instruction link target is gone (expected {expected_md})")
                elif not same_path(md_target, expected_md):
                    add("agent-md", "AGENTS.md", md_target, "wrong-target",
                        f"points at {os.path.realpath(md_target)} instead of {expected_md}")
            elif md_target.is_file() and expected_md.is_file():
                if md_target.read_bytes() != expected_md.read_bytes():
                    add("agent-md", "AGENTS.md", md_target, "stale-copy",
                        f"content differs from {AGENT_SOURCE.as_posix()}; run `agent` to relink")
        root = agent_skill_dir(agent)
        if not root.is_dir():
            continue
        for direct in sorted(root.iterdir()):
            name = direct.name
            if not is_link_like(direct):
                if (direct.is_dir() and name not in SKIP_NAMES and not name.startswith(".")):
                    if not has_skill(direct):
                        nested_skills = sorted(p.relative_to(direct).as_posix() for p in walk_skills(direct))
                        detail = ("folder has no top-level SKILL.md"
                                  + (f"; nested skill(s) below it: {', '.join(nested_skills)}" if nested_skills else ""))
                        add("folder", name, direct, "missing-skill", detail)
                    elif name not in known and name not in nested and name not in remote_index:
                        add("unmanaged", name, direct, "not-in-registry",
                            "installed skill is not in the insource inventory "
                            "(registry, nested skills or remotes)")
                continue
            source = known.get(name) or nested.get(name) or remote_index.get(name)
            if not direct.exists():
                detail = f"link target is gone (expected {source})" if source else "link target is gone; name is not in the registry"
                add("link", name, direct, "broken-link", detail)
            elif source is not None and not same_path(direct, source):
                add("link", name, direct, "wrong-target",
                    f"points at {os.path.realpath(direct)} instead of {source}")
            elif not has_skill(direct):
                add("link", name, direct, "missing-skill", "link target has no SKILL.md")
            elif source is None:
                add("unmanaged", name, direct, "not-in-registry",
                    f"link resolves to {os.path.realpath(direct)}, which is not in the insource inventory")
        for name, per_agent in locked.items():
            if agent not in per_agent or name not in known:
                continue
            direct = root / name
            if not direct.exists() and not is_link_like(direct) and _key(direct) not in record_keys:
                add("link", name, direct, "missing-locked",
                    f"locked skill is not present in {agent}'s skills folder")

    return issues


def display_sync_banner(issues: Sequence[SyncIssue]) -> None:
    if not issues:
        return
    counts = Counter(issue.state for issue in issues)
    summary = ", ".join(f"{count} {state}" for state, count in sorted(counts.items()))
    lines = [f"{len(issues)} entr{'y' if len(issues) == 1 else 'ies'} need attention: {summary}"]
    limit = len(issues) if (_DISPLAY.verbose or _DISPLAY.full) else 6
    for issue in issues[:limit]:
        lines.append(f"- {issue.skill} [{issue.state}] {issue.target}")
    if len(issues) > limit:
        lines.append(f"- ... and {len(issues) - limit} more; run `python manager.py lint` for the full report")
    display_banner("sync check", lines, level="warning")


# ---------------------------------------------------------------------------
# registry discovery and resolution
# ---------------------------------------------------------------------------


def walk_skills(root: Path, *, prune: bool = True) -> list[Path]:
    """Return directories containing SKILL.md without following links."""
    found: list[Path] = []
    owned: set[Path] = set()
    for dirpath, dirnames, _ in os.walk(root):
        current = Path(dirpath)
        if has_skill(current):
            owned.add(current)
            if current != root:
                found.append(current)
                if prune:
                    dirnames[:] = []
                    continue
        inside_skill = current in owned or current.parent in owned
        if inside_skill:
            owned.add(current)
        dirnames[:] = sorted(
            name for name in dirnames
            if name not in SKIP_NAMES and not name.startswith(".")
            and not is_link_like(current / name)
            and (not inside_skill or name.lower() not in SKILL_SUPPORT_DIRS
                 or has_skill(current / name))
        )
    return found


def registry_skills(root: Path) -> dict[str, Path]:
    """name -> path, shallowest wins (so top-level beats Groups copies)."""
    best: dict[str, Path] = {}
    for path in walk_skills(root):
        name = path.name
        previous = best.get(name)
        if previous is None or len(path.relative_to(root).parts) < len(previous.relative_to(root).parts):
            best[name] = path
    return best


def nested_skill_index(root: Path) -> dict[str, Path]:
    """Uniquely-nested skills (meta-children): name -> path.

    registry_skills() lists only what an install can address by name; children
    installed as their own junction (scss under styling, ...) resolve here.
    Ambiguous names are left out so nothing is ever relinked to a guessed
    location. Used by the sync audit and `skill --refresh` to detect and repair
    links when a skill's tree moved inside the registry.
    """
    top = set(registry_skills(root))
    index: dict[str, list[Path]] = {}
    for path in walk_skills(root, prune=False):
        name = path.name
        if name in top:
            continue
        index.setdefault(name, []).append(path)
    return {name: paths[0] for name, paths in index.items() if len(paths) == 1}


@dataclass(frozen=True)
class SkillStructure:
    kind: str
    children: tuple[Path, ...] = ()
    modules: tuple[Path, ...] = ()
    issues: tuple[str, ...] = ()


def inspect_directory(path: Path) -> SkillStructure:
    if not path.is_dir():
        return SkillStructure("broken-link" if is_link_like(path) else "plain")
    children = tuple(walk_skills(path))
    if not has_skill(path):
        return SkillStructure("group" if children else "plain", children)

    modules: list[Path] = []

    def visit(parent: Path) -> None:
        for branch in sorted(parent.iterdir()):
            if (not branch.is_dir() or is_link_like(branch) or has_skill(branch)
                    or branch.name in SKIP_NAMES or branch.name.startswith(".")
                    or branch.name.lower() in SKILL_SUPPORT_DIRS):
                continue
            if any(is_under(child, branch) for child in children):
                visit(branch)
            elif any(file.suffix.lower() == ".md" for file in iter_files(branch)):
                modules.append(branch)

    visit(path)
    kind = "meta-skill" if children else "battery-skill" if modules else "skill"
    issues = ()
    if children and modules:
        names = ", ".join(p.relative_to(path).as_posix() for p in modules)
        issues = (f"mixed composition: independent sub-skills and internal modules ({names}); "
                  "choose meta children with SKILL.md or battery modules without it",)
    return SkillStructure(kind, children, tuple(modules), issues)


def classify_directory(path: Path) -> str:
    return inspect_directory(path).kind


def skill_parent(path: Path, skills: Iterable[Path]) -> Path | None:
    parents = [parent for parent in skills if parent != path and is_under(path, parent)]
    return max(parents, key=lambda parent: len(parent.parts)) if parents else None


def skill_name_key(name: str) -> str:
    """Comparison form of a skill name: lowercase alphanumerics only.

    ``scss_modules``, ``SCSS-Modules`` and ``scssmodules`` share one key, so a
    different separator style is never mistaken for a typo.
    """
    return re.sub(r"[^a-z0-9]+", "", name.strip().lower())


def skill_name_similarity(key: str, candidate: str) -> float:
    """How likely ``candidate`` is what the normalized query ``key`` meant.

    A full prefix of a longer name (``search`` -> ``search-deeply``) is the
    strongest signal after an exact key match, even when it shares only part
    of the name. A contiguous substring (``deep`` -> ``search-deeply``) is
    weaker but still beats an unrelated fuzzy match. Everything else keeps the
    raw character-overlap ratio.
    """
    candidate_key = skill_name_key(candidate)
    if not candidate_key:
        return 0.0
    ratio = difflib.SequenceMatcher(None, key, candidate_key).ratio()
    if len(key) >= TYPO_TOKEN_MIN_KEY:
        tokens = [skill_name_key(part)
                  for part in re.split(r"[^A-Za-z0-9]+", candidate) if part]
        token_ratio = max(
            (difflib.SequenceMatcher(None, key, token).ratio() for token in tokens),
            default=0.0,
        )
        if token_ratio >= TYPO_TOKEN_MIN_RATIO:
            ratio = max(ratio, token_ratio * TYPO_TOKEN_PENALTY)
    if len(key) < TYPO_AFFIX_MIN or len(candidate_key) <= len(key):
        return ratio
    coverage = len(key) / len(candidate_key)
    if candidate_key.startswith(key):
        ratio = max(ratio, TYPO_PREFIX_BASE + TYPO_PREFIX_BONUS * coverage)
    elif len(key) >= TYPO_SUBSTRING_MIN and key in candidate_key:
        ratio = max(ratio, TYPO_SUBSTRING_BASE + TYPO_SUBSTRING_BONUS * coverage)
    return ratio


def skill_query_segments(raw: str) -> list[str]:
    """Path segments of a user query, ignoring empty and current-dir parts."""
    return [part for part in re.split(r"[\\/]+", raw.strip()) if part not in ("", ".")]


def _relative_label(path: Path, *roots: Path) -> str:
    """The shortest readable label for ``path``: root-relative, else absolute."""
    for root in roots:
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if str(relative) not in ("", "."):
            return relative.as_posix()
    return path.as_posix()


def skill_suffix_matches(raw: str, root: Path) -> list[Path]:
    """Skills under ``root`` whose path ends with the segments of ``raw``.

    Every one of ``update``, ``Code/update`` and ``Groups/Code/update`` reaches
    the same skill, so a bare name is enough when it is unique. More than one
    hit is returned as-is; the caller reports the conflict instead of guessing.
    """
    if not raw.strip() or not root.is_dir():
        return []
    wanted = [
        part.lower()
        for part in re.split(r"[\\/]+", raw.strip())
        if part not in ("", ".", "..")
    ]
    if not wanted:
        return []
    hits: list[Path] = []
    for path in walk_skills(root, prune=False):
        parts = [part.lower() for part in path.relative_to(root).parts]
        if parts[-len(wanted):] != wanted:
            continue
        if not any(same_path(path, seen) for seen in hits):
            hits.append(path)
    return hits


@dataclass(frozen=True)
class SkillSuggestion:
    """A skill name close to what the user typed."""

    name: str
    path: Path
    ratio: float


def rank_name_suggestions(raw: str, names: Iterable[str]) -> list[tuple[str, float]]:
    """Names close to ``raw``, best match first.

    Shared by every suggestion surface: compares the last path segment
    (``Groups/Cdoe/update`` -> ``update``) with each candidate, drops names
    that are merely far-fetched, and keeps the few near the best match.
    """
    leaf = Path(raw.strip()).name or raw.strip()
    key = skill_name_key(leaf)
    if not key:
        return []
    scored: list[tuple[str, float]] = []
    seen: set[str] = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        ratio = skill_name_similarity(key, name)
        if ratio >= TYPO_SUGGEST_RATIO:
            scored.append((name, ratio))
    scored.sort(key=lambda item: (-item[1], item[0]))
    if not scored:
        return []
    floor = scored[0][1] - TYPO_SUGGEST_SPREAD
    return [item for item in scored if item[1] >= floor][:TYPO_SUGGEST_LIMIT]


def rank_skill_suggestions(
    raw: str, cwd: Path, registry_root: Path
) -> list[SkillSuggestion]:
    """Plausible skills for a mistyped name, best match first.

    Compares the last path segment against every skill visible from the CWD
    and the registry. Only deployable skills are offered: internal modules and
    group folders are not install targets.
    """
    catalog: dict[str, Path] = {}
    roots = [cwd] if same_path(cwd, registry_root) else [cwd, registry_root]
    for root in roots:
        if not root.is_dir():
            continue
        for path in walk_skills(root, prune=False):
            catalog.setdefault(path.name, path)
    return [SkillSuggestion(name, catalog[name], ratio)
            for name, ratio in rank_name_suggestions(raw, catalog)]


def repair_skill_name(raw: str, cwd: Path, registry_root: Path) -> SkillSuggestion | None:
    """The single skill a typo almost certainly meant, or None when unsure.

    Auto-repair needs one confident match that is clearly ahead of the runner
    up; a near-tie is left to the user so a typo never silently installs the
    wrong skill.
    """
    suggestions = rank_skill_suggestions(raw, cwd, registry_root)
    if not suggestions:
        return None
    best = suggestions[0]
    runner_up = suggestions[1].ratio if len(suggestions) > 1 else 0.0
    if best.ratio < TYPO_AUTOFIX_RATIO or best.ratio - runner_up < TYPO_AUTOFIX_MARGIN:
        return None
    return best


def skill_suggestion_hint(raw: str, cwd: Path, registry_root: Path) -> str:
    """A one-line ``did you mean ...`` hint, or '' when nothing is close."""
    suggestions = rank_skill_suggestions(raw, cwd, registry_root)
    if not suggestions:
        return ""
    names = ", ".join(item.name for item in suggestions)
    return f"did you mean {names}?"


def location_suggestion_hint(
    raw: str, locations: Iterable[tuple[str, Path]],
    extra_names: Iterable[str] = (),
) -> str:
    """A ``did you mean ...`` hint from everything a location scan found.

    ``find`` searches skills, internal modules, group folders, target folders,
    recorded installs, lock records and upstream links, so its suggestions must
    cover the same names - an internal module such as ``seams`` is a real match
    even though it is not a deployable skill.
    """
    names = [path.name for _label, path in locations]
    names.extend(extra_names)
    ranked = rank_name_suggestions(raw, names)
    if not ranked:
        return ""
    archive_only = ({path.name for label, path in locations if label == "archive"}
                    - {path.name for label, path in locations if label != "archive"}
                    - set(extra_names))
    live = [item for item in ranked if item[0] not in archive_only]
    if live:
        return f"did you mean {', '.join(name for name, _ratio in live)}?"
    return (f"did you mean "
            f"{', '.join(f'{name} (archived)' for name, _ratio in ranked)}?")


def explain_missing_skill(name: str, cwd: Path, registry_root: Path) -> str | None:
    """Why ``name`` is not deployable, when it names something real.

    A group folder, an internal battery module and a folder without a SKILL.md
    each get a precise explanation; None means the name is simply unknown.
    """
    roots: list[Path] = []
    for root in (cwd, registry_root):
        if root and root.is_dir() and not any(same_path(root, r) for r in roots):
            roots.append(root)

    # 1. Check if the name points to an existing directory
    for root in roots:
        candidate = (root / name) if not Path(name).is_absolute() else Path(name)
        if candidate.is_dir():
            structure = inspect_directory(candidate)
            if structure.kind == "group":
                child_count = len(structure.children)
                return (
                    f"'{name}' is an organizational group folder holding {child_count} skill(s), "
                    f"not an independent skill.\n"
                    f"Deploy individual skills instead, or run 'manager.py find {name}' to inspect them."
                )

            parent = skill_parent(candidate, (p for p in candidate.parents if has_skill(p)))
            if parent and any(same_path(candidate, m) for m in inspect_directory(parent).modules):
                return (
                    f"'{name}' is an internal module of the '{parent.name}' battery-skill, "
                    f"not an independent skill.\n"
                    f"Deploy the parent skill instead: 'manager.py skill {parent.name}'"
                )

            if not has_skill(candidate):
                return (
                    f"directory '{name}' exists but has no SKILL.md entrypoint; "
                    f"it cannot be deployed as an independent skill."
                )

    # 2. Check if the requested name matches an internal module of any battery-skill
    search_roots: list[Path] = []
    for root in (cwd, registry_root):
        if root and root.is_dir() and not any(same_path(root, r) for r in search_roots):
            search_roots.append(root)

    for root in search_roots:
        for skill_path in walk_skills(root, prune=False):
            structure = inspect_directory(skill_path)
            for module in structure.modules:
                if module.name == name or module.name.lower() == name.lower():
                    return (
                        f"'{name}' is an internal module of the '{skill_path.name}' battery-skill, "
                        f"not an independent skill.\n"
                        f"Deploy the parent skill instead: 'manager.py skill {skill_path.name}'"
                    )

    # Default fallback: nothing here names a real folder, group or module.
    return None


def diagnose_missing_skill(name: str, cwd: Path, registry_root: Path) -> str:
    """A detailed explanation for an unresolvable skill name."""
    reason = explain_missing_skill(name, cwd, registry_root)
    if reason is not None:
        return reason
    return f"no skill named '{name}' found in {cwd} or the registry {registry_root}"


def nearest_container_suggestion(
    name: str, cwd: Path, registry_root: Path
) -> tuple[str, Path, Path | None, float] | None:
    """The container a mistyped name most likely meant.

    Returns ``(kind, path, owner, ratio)`` where kind is ``module`` (owner is
    the parent skill) or ``group`` (owner is None). Modules and group folders
    are not deployable skills, so they never appear in the skill suggestion
    catalog. Without this lookup a near-miss such as ``seam`` for ``seams``
    falls through to whichever unrelated skill scores highest.
    """
    key = skill_name_key(name)
    if not key:
        return None
    roots: list[Path] = []
    for root in (cwd, registry_root):
        if root and root.is_dir() and not any(same_path(root, r) for r in roots):
            roots.append(root)
    best: tuple[str, Path, Path | None, float] | None = None
    seen_groups: set[str] = set()
    for root in roots:
        for skill_path in walk_skills(root, prune=False):
            candidates: list[tuple[str, Path, Path | None]] = [
                ("module", module, skill_path)
                for module in inspect_directory(skill_path).modules
            ]
            for parent in skill_path.parents:
                if parent == root or not is_under(parent, root):
                    break
                if (has_skill(parent) or parent.name in SKIP_NAMES
                        or parent.name.startswith(".")):
                    continue
                key_path = os.path.normcase(os.path.abspath(parent))
                if key_path not in seen_groups:
                    seen_groups.add(key_path)
                    candidates.append(("group", parent, None))
            for kind, path, owner in candidates:
                ratio = skill_name_similarity(key, path.name)
                if (ratio >= TYPO_SUGGEST_RATIO
                        and (best is None or ratio > best[3])):
                    best = (kind, path, owner, ratio)
    return best


def resolve_skill(name: str, cwd: Path, registry_root: Path) -> Path:
    """Turn a user-typed skill reference into a skill directory.

    A bare name is enough: ``update``, ``Code/update`` and
    ``Groups/Code/update`` all reach the same skill, with the CWD consulted
    before the registry. When a name matches more than one folder the
    candidates are listed instead of guessed. When nothing matches exactly,
    one unambiguous near-miss (a typo such as ``updte``) is used with a note;
    otherwise the closest names are offered.
    """
    raw = name.strip()
    if not raw:
        raise ManagerError("empty skill name")

    typed = Path(raw).expanduser()
    # Relative references resolve against the caller's CWD, never the process
    # CWD, so in-process callers see the same result as the CLI.
    if not typed.is_absolute():
        typed = cwd / typed
    if typed.is_dir() and has_skill(typed):
        return typed.resolve()

    # Exact bare name (or path tail) under the CWD, then the registry.
    roots = [cwd] if same_path(cwd, registry_root) else [cwd, registry_root]
    for root in roots:
        matches = skill_suffix_matches(raw, root)
        if len(matches) == 1:
            return matches[0].resolve()
        if len(matches) > 1:
            listing = "\n  ".join(
                _relative_label(path, root, cwd, registry_root) for path in matches
            )
            raise ManagerError(
                f"'{raw}' matches {len(matches)} skills:\n  {listing}\n"
                f"Pass more of the path (for example 'Groups/Code/update') to pick one."
            )

    # A real folder that is not deployable (group, battery module, no SKILL.md)
    # already has a precise explanation; that beats a typo suggestion.
    reason = explain_missing_skill(raw, cwd, registry_root)
    if reason is not None:
        raise ManagerError(reason)

    repaired = repair_skill_name(raw, cwd, registry_root)
    if repaired is not None:
        display_info(
            f"'{raw}' is not a skill; assuming '{repaired.name}' "
            f"({_relative_label(repaired.path, cwd, registry_root)})"
        )
        return repaired.path.resolve()

    # A near-miss module or group folder is a better answer than an unrelated
    # deployable skill.
    container = nearest_container_suggestion(raw, cwd, registry_root)
    if container is not None:
        kind, container_path, owner, ratio = container
        best_skill = rank_skill_suggestions(raw, cwd, registry_root)
        best_ratio = best_skill[0].ratio if best_skill else 0.0
        if ratio - best_ratio >= TYPO_SUGGEST_SPREAD:
            if kind == "module":
                raise ManagerError(
                    f"no skill named '{raw}'. Did you mean the internal module "
                    f"'{container_path.name}' of the '{owner.name}' battery-skill?\n"
                    f"Deploy the parent skill instead: 'manager.py skill {owner.name}'"
                )
            count = len(inspect_directory(container_path).children)
            raise ManagerError(
                f"no skill named '{raw}'. Did you mean the group folder "
                f"'{container_path.name}'? It holds {count} skill(s), not one "
                f"deployable skill.\n"
                f"Run 'manager.py find {container_path.name}' to inspect them."
            )

    suggestions = rank_skill_suggestions(raw, cwd, registry_root)
    if suggestions:
        listing = "\n  ".join(
            f"{item.name}  ({_relative_label(item.path, cwd, registry_root)})"
            for item in suggestions
        )
        raise ManagerError(
            f"no skill named '{raw}'. Did you mean:\n  {listing}\n"
            f"Re-run with one of those names."
        )

    raise ManagerError(diagnose_missing_skill(raw, cwd, registry_root))


def parse_agents(raw: str) -> list[str]:
    available = agent_names()
    if not raw:
        return available
    requested = [part.strip().lower() for part in raw.replace(",", " ").split() if part.strip()]
    if not requested or "all" in requested:
        return available
    result: list[str] = []
    unknown: list[str] = []
    for item in requested:
        name = resolve_target_name(item)
        if name is None:
            unknown.append(item)
        elif name not in result:
            result.append(name)
    if unknown:
        aliases = agent_aliases_all()
        alias_note = f"; aliases: {', '.join(f'{a} -> {t}' for a, t in sorted(aliases.items()))}" if aliases else ""
        raise ManagerError(
            f"unknown target(s): {', '.join(unknown)}. Registered: {', '.join(available)}"
            f"{alias_note} - add one with `manager.py targets --register NAME --skills-dir PATH`"
        )
    return result


# ---------------------------------------------------------------------------
# lockfile (unchanged schema) and backups
# ---------------------------------------------------------------------------


def load_lockfile(registry_root: Path) -> dict[str, Any]:
    data = kv_get(registry_root, "lock")
    if not isinstance(data, dict):
        return {"version": 1, "locked": {}}
    data.setdefault("version", 1)
    data.setdefault("locked", {})
    return data


def save_lockfile(registry_root: Path, data: dict[str, Any]) -> None:
    kv_set(registry_root, "lock", data)


def record_locks(registry_root: Path, names: Iterable[str], agents: Iterable[str]) -> None:
    data = load_lockfile(registry_root)
    locked = data.setdefault("locked", {})
    now = datetime.now().isoformat(timespec="seconds")
    for name in names:
        entry = locked.setdefault(name, {})
        for agent in agents:
            entry[agent] = now
    save_lockfile(registry_root, data)


def backup_dirs(dirs: Sequence[Path], label: str = "skill-sync-backup") -> Path | None:
    existing = [directory for directory in dirs if directory.exists()]
    if not existing:
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    archive = home_dir() / f"{label}-{stamp}.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for base in existing:
            for dirpath, dirnames, filenames in os.walk(base, followlinks=True):
                root = Path(dirpath)
                real = os.path.normcase(os.path.realpath(root))
                if real in seen:
                    dirnames[:] = []
                    continue
                seen.add(real)
                for filename in filenames:
                    source = root / filename
                    try:
                        arcname = base.name / source.relative_to(base)
                        bundle.write(source, arcname=str(arcname))
                    except (OSError, ValueError):
                        continue
    return archive


# ---------------------------------------------------------------------------
# deployment primitives
# ---------------------------------------------------------------------------


def install_copy(source: Path, target: Path) -> None:
    """Copy a file or tree into place through a staging path."""
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = target.with_name(target.name + f".tmp-{os.getpid()}")
    if staging.exists() or is_link_like(staging):
        remove_entry(staging)
    if source.is_dir():
        shutil.copytree(
            source,
            staging,
            ignore=shutil.ignore_patterns(*SKIP_NAMES),
            symlinks=False,
        )
    else:
        shutil.copy2(source, staging)
    if target.exists() or is_link_like(target):
        remove_entry(target)
    os.replace(staging, target)


def remember_copy(registry: Path, skill: str, source: Path, target: Path) -> bool:
    source_print = fingerprint_path(source)
    target_print = fingerprint_path(target)
    if source_print is None or target_print is None:
        return False
    record_copy(
        registry,
        CopyRecord(
            skill=skill,
            source=str(source.resolve()),
            target=str(target.resolve()),
            kind="dir" if target.is_dir() else "file",
            fingerprint=source_print[0],
            target_fingerprint=target_print[0],
            files=source_print[1],
            copied_at=datetime.now().isoformat(timespec="seconds"),
        ),
    )
    return True


def _would(status: str) -> str:
    mapping = {
        "linked": "would link",
        "relinked": "would relink",
        "copied": "would copy",
        "updated": "would update",
        "restored": "would restore",
        "repaired": "would repair",
        "replaced": "would replace",
        "created": "would create",
    }
    return mapping.get(status, f"would {status}")


def deploy_skill(
    source: Path,
    dest: Path,
    *,
    mode: str,
    force: bool,
    agent: str | None,
    registry: Path,
    dry_run: bool,
) -> tuple[str, str]:
    """Link or hard-copy one skill. Returns (status, detail)."""
    src = source.resolve()

    if mode == "symlink":
        if is_link_like(dest) and same_path(dest, src):
            if dest.exists():
                if agent is None and not dry_run:
                    record_install(registry, dest, src, mode, dest.parent)
                return "unchanged", f"-> {src}"
            if not dry_run:
                remove_entry(dest)
                make_link(src, dest)
                if agent is None:
                    record_install(registry, dest, src, mode, dest.parent)
            return "repaired", f"broken link -> {src}"

        if is_link_like(dest):
            old = os.path.realpath(dest)
            if not dry_run:
                remove_entry(dest)
            status, detail = "relinked", f"{old} -> {src}"
        elif dest.exists() and dest.is_dir():
            if agent not in MIGRATION_AGENTS and not force:
                return "skipped", "real directory (use --force to replace)"
            if not dry_run:
                remove_entry(dest)
            status, detail = "replaced", f"real directory -> {src}"
        elif dest.exists():
            if not force:
                return "skipped", "real file (use --force to replace)"
            if not dry_run:
                remove_entry(dest)
            status, detail = "replaced", f"real file -> {src}"
        else:
            status, detail = "linked", f"-> {src}"

        if dry_run:
            return _would(status), detail
        try:
            make_link(src, dest)
        except OSError as exc:
            return "failed", str(exc)
        drop_record(registry, dest)
        if agent is None:
            record_install(registry, dest, src, mode, dest.parent)
        return status, detail

    # hard copy
    record = get_record(registry, dest)
    if is_link_like(dest):
        if not dry_run:
            remove_entry(dest)
        status, detail = "replaced", "link -> hard copy"
    elif dest.exists():
        if record is None:
            if not force:
                return "skipped", "real path is not a managed copy (use --force)"
            if not dry_run:
                remove_entry(dest)
            status, detail = "replaced", "unmanaged path -> hard copy"
        else:
            source_print = fingerprint_path(src)
            target_print = fingerprint_path(dest)
            if source_print is None:
                return "failed", "source unreadable"
            if target_print is None:
                return "failed", "copy unreadable"
            source_changed = source_print[0] != record.fingerprint
            target_changed = target_print[0] != record.target_fingerprint
            if not source_changed and not target_changed:
                return "unchanged", f"-> {dest}"
            if target_changed and not force:
                return "skipped", "copy was modified (use --force to overwrite)"
            if not dry_run:
                remove_entry(dest)
            status = "updated" if source_changed else "repaired"
            detail = "source changed" if source_changed else "copy repaired"
    else:
        status, detail = "copied", f"-> {dest}"

    if dry_run:
        return _would(status), detail
    try:
        install_copy(src, dest)
    except OSError as exc:
        return "failed", str(exc)
    if not remember_copy(registry, dest.name, src, dest):
        return "failed", "copied but could not fingerprint the result"
    if agent is None:
        record_install(registry, dest, src, mode, dest.parent)
    return status, detail


def deploy_agent_file(
    source: Path,
    target: Path,
    *,
    hard: bool,
    force: bool,
    registry: Path,
    dry_run: bool,
) -> tuple[str, str]:
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)

    backup_note = ""
    if target.exists() or is_link_like(target):
        if is_link_like(target):
            if not dry_run:
                remove_entry(target)
            status, detail = "relinked", "replaced existing link"
        elif target.is_file():
            if not force:
                backup = target.with_suffix(".bak")
                if not backup.exists() and not dry_run:
                    shutil.copy2(target, backup)
                    backup_note = f"backup {backup}"
            if not dry_run:
                remove_entry(target)
            status, detail = "replaced", backup_note or "replaced existing file"
        else:
            return "failed", "path exists and is a directory"
    else:
        status, detail = ("copied" if hard else "linked"), f"-> {source}"

    if dry_run:
        return _would(status), detail
    try:
        if hard:
            install_copy(source, target)
        else:
            try:
                os.symlink(source, target)
            except OSError as exc:
                shutil.copy2(source, target)
                detail = f"copied (symlink failed: {exc})"
                hard = True
    except OSError as exc:
        return "failed", str(exc)

    if hard:
        if not remember_copy(registry, target.name, source, target):
            return "failed", "copied but could not fingerprint the result"
    else:
        drop_record(registry, target)
    return status, detail


# ---------------------------------------------------------------------------
# skill command
# ---------------------------------------------------------------------------


def resolve_into(raw: str) -> Path:
    path = Path(raw).expanduser()
    if path.exists() and not path.is_dir():
        raise ManagerError(f"--into path is not a directory: {path}")
    return path.resolve()


def scan_existing(base: Path, known: set[str]) -> dict[str, list[Path]]:
    """Find existing skill entries under base whose names are in known."""
    matches: dict[str, list[Path]] = {}

    def visit(directory: Path) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda item: item.name.lower())
        except OSError:
            return
        for entry in entries:
            try:
                if is_reparse(entry):
                    if entry.name in known:
                        matches.setdefault(entry.name, []).append(entry)
                    continue
                if not entry.is_dir():
                    continue
                if has_skill(entry):
                    if entry.name in known:
                        matches.setdefault(entry.name, []).append(entry)
                    continue
                visit(entry)
            except OSError:
                continue

    visit(base)
    return matches


def cmd_skill(args: argparse.Namespace, registry: Path, jobs: int, invoked: set[str]) -> int:
    if args.remove and (args.refresh or args.list):
        raise ManagerError("--remove cannot combine with --refresh/--list")
    if args.remote and (args.remove or args.refresh or args.list):
        raise ManagerError("--remote cannot combine with --remove/--refresh/--list")
    if args.list:
        skills = registry_skills(registry)
        rows = [[name, str(path.relative_to(registry))] for name, path in sorted(skills.items())]
        display_table(["Skill", "Path"], rows, title=f"{len(skills)} registry skills", always=True)
        return 0

    into = resolve_into(args.into) if args.into else None
    if into is not None and ({"-T", "--targets", "-A", "--agents"} & invoked):
        raise ManagerError("--into targets one folder; drop --targets")

    if args.remove:
        return cmd_skill_remove(args, registry, into)

    if args.refresh:
        if args.skills or args.all:
            raise ManagerError("--refresh cannot be combined with skill names or --all")
        return cmd_refresh(args, registry, jobs, into)

    hard = bool(args.hard_copy or args.mode == "copy")
    if args.hard_copy and args.mode == "symlink" and ({"-M", "--mode"} & invoked):
        raise ManagerError("--copy and --mode symlink contradict each other")
    mode = "hard-copy" if hard else "symlink"

    if args.remote:
        if args.all:
            raise ManagerError("--remote takes its skill list from the checkout; drop --all")
        if args.lock:
            display_warn("--lock records registry skills only; remote installs are not locked")
        sources = remote_sources(args.remote, list(args.skills))
    else:
        if args.all:
            names = sorted(registry_skills(registry))
        else:
            names = list(args.skills)
        if not names:
            raise ManagerError("name at least one skill, or use --all / --refresh")

        sources = []
        for name in names:
            try:
                sources.append(resolve_skill(name, Path.cwd(), registry))
            except ManagerError as exc:
                display_error(str(exc))
    if not sources:
        return 1

    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
        if args.lock:
            display_warn("--lock records target installs only; ignored with --into")
    else:
        agents = parse_agents(args.targets)
        roots = [(agent, agent_skill_dir(agent), agent) for agent in agents]

    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0
    successful: list[str] = []

    for label, root, agent in roots:
        existed = root.exists()
        if not existed:
            if not args.dry_run:
                try:
                    root.mkdir(parents=True, exist_ok=True)
                except OSError as exc:
                    display_error(f"cannot create {root}: {exc}")
                    failures += 1
                    continue
            rows.append([label, "-", mode, "would create" if args.dry_run else "created", str(root)])
        for source in sources:
            status, detail = deploy_skill(
                source,
                root / source.name,
                mode=mode,
                force=args.force,
                agent=agent,
                registry=registry,
                dry_run=args.dry_run,
            )
            rows.append([label, source.name, mode, status, detail])
            counts[status] += 1
            if status == "failed":
                failures += 1
            elif status != "skipped" and not args.dry_run and agent is not None:
                if source.name not in successful:
                    successful.append(source.name)

    display_table(["Target", "Skill", "Mode", "Status", "Detail"], rows, title="skill deployment")
    display_counts(counts)

    if args.lock and successful and not args.dry_run and not args.remote:
        record_locks(registry, successful, parse_agents(args.targets))
        display_info(f"[lock] recorded {len(successful)} skill(s) into the manager database")
    return 1 if failures else 0


def remote_sources(url: str, names: list[str]) -> list[Path]:
    """Resolve skill source dirs inside a remote checkout, registering and
    fetching the remote as needed. The registration key is the URL-derived
    name so `skill --remote` and `remote --add` agree on one entry."""
    rname = derive_remote_name(url, "")
    info = remote_get(rname)
    if info is not None and info["url"] != url:
        raise ManagerError(
            f"a remote named '{rname}' already points at '{info['url']}'; register this URL "
            f"under another name first: `manager.py remote --add {url} --name NAME`")
    if info is None:
        remote_upsert(rname, url, "", "", force=False)
        info = remote_get(rname)
        display_info(f"[remote] registered '{rname}' -> {url}")
    status, detail = remote_fetch(info)
    if status == "failed":
        raise ManagerError(f"remote fetch failed for '{rname}': {detail}")
    display_info(f"[remote] '{rname}': {status} ({detail})")
    dirs = remote_skill_dirs(info)
    if not dirs:
        raise ManagerError(
            f"no skill found in remote '{rname}' (checkout: {remote_checkout(info)}); if the "
            "skills live in a subfolder, register it first: "
            f"`manager.py remote --add {url} --path SUBPATH`")
    by_name = {d.name: d for d in dirs}
    if names:
        sources = []
        for raw in names:
            key = Path(raw.rstrip("/\\")).name
            hit = by_name.get(key)
            if hit is None:
                display_error(f"'{key}' is not a skill in remote '{rname}' "
                              f"(available: {', '.join(sorted(by_name))})")
            else:
                sources.append(hit)
        return sources
    if len(dirs) > 1:
        rows = [[d.name, d.relative_to(remote_checkout(info)).as_posix()] for d in dirs]
        display_table(["Skill", "Path in checkout"], rows, title=f"remote '{rname}' skills")
        raise ManagerError(
            f"remote '{rname}' holds {len(dirs)} skills; name the ones to install")
    return dirs


def remove_lock_entry(registry: Path, name: str, agent: str | None) -> None:
    """Drop the --lock row for (skill, agent); prune the skill when empty."""
    if agent is None:
        return
    data = load_lockfile(registry)
    entry = data.get("locked", {}).get(name)
    if isinstance(entry, dict) and agent in entry:
        del entry[agent]
        if not entry:
            del data["locked"][name]
        save_lockfile(registry, data)


def cmd_skill_remove(args: argparse.Namespace, registry: Path, into: Path | None) -> int:
    """Uninstall deployed skills - links, junctions and tracked hard copies -
    from target folders or --into. Registry sources are never touched."""
    if args.all:
        names = sorted(registry_skills(registry))
    else:
        names = []
        for raw in args.skills:
            name = Path(raw.rstrip("/\\")).name
            if not name:
                raise ManagerError(f"--remove: cannot derive a skill name from '{raw}'")
            if name not in names:
                names.append(name)
    if not names:
        raise ManagerError("--remove: name at least one skill, or use --all")

    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
    else:
        roots = [(agent, agent_skill_dir(agent), agent) for agent in parse_agents(args.targets)]

    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0
    for label, root, agent in roots:
        for name in names:
            target = root / name
            exists_or_link = False
            try:
                exists_or_link = target.exists() or is_link_like(target)
            except OSError:
                pass
            if not exists_or_link:
                rows.append([label, name, "-", "absent", str(target)])
                counts["absent"] += 1
                continue
            if is_under(target, registry) or same_path(target, registry):
                rows.append([label, name, "-", "protected", "registry source is never removed here"])
                counts["protected"] += 1
                continue
            if is_link_like(target):
                kind = "symlink" if target.is_symlink() else "junction"
                detail = f"-> {os.path.realpath(target)}"
                if not args.dry_run:
                    try:
                        remove_entry(target)
                    except OSError as exc:
                        rows.append([label, name, kind, "failed", str(exc)])
                        counts["failed"] += 1
                        failures += 1
                        continue
                    drop_install(registry, target)
                    remove_lock_entry(registry, name, agent)
                rows.append([label, name, kind, "would unlink" if args.dry_run else "unlinked", detail])
                counts["unlinked"] += 1
                continue
            if target.is_file():
                if not args.force:
                    rows.append([label, name, "file", "skipped", "stray file, unmanaged (use --force)"])
                    counts["skipped"] += 1
                    continue
                if not args.dry_run:
                    remove_entry(target)
                rows.append([label, name, "file", "removed file" if not args.dry_run else "would remove file",
                             "unmanaged"])
                counts["removed"] += 1
                continue
            # real directory: managed copy, or unmanaged tree
            record = get_record(registry, target)
            managed = record is not None
            if not managed and not args.force:
                rows.append([label, name, "directory", "skipped",
                             "unmanaged directory, not a tracked copy (use --force)"])
                counts["skipped"] += 1
                continue
            action = ("would remove copy" if args.dry_run else "removed copy") if managed \
                else ("would remove tree" if args.dry_run else "removed tree")
            detail = "tracked in manager database" if managed else "unmanaged (forced)"
            if not args.dry_run:
                if not args.no_backup:
                    archive = backup_dirs([target], "skill-remove-backup")
                    if archive is not None:
                        detail += f"; backup {archive.name}"
                try:
                    remove_tree_local(target)
                except OSError as exc:
                    rows.append([label, name, "directory", "failed", str(exc)])
                    counts["failed"] += 1
                    failures += 1
                    continue
                drop_record(registry, target)
                drop_install(registry, target)
                remove_lock_entry(registry, name, agent)
            rows.append([label, name, "directory", action, detail])
            counts["removed"] += 1

    display_table(["Target", "Skill", "Kind", "Action", "Detail"], rows, title="skill removal")
    display_counts(counts)
    if not args.all:
        known_names = set(registry_skills(registry))
        for name in names:
            if name in known_names:
                continue
            if any(row[1] == name and row[3] != "absent" for row in rows):
                continue
            hint = skill_suggestion_hint(name, Path.cwd(), registry)
            if hint:
                display_warn(f"--remove: '{name}' is not installed anywhere; {hint}")
    if not args.dry_run and counts.get("removed", 0) + counts.get("unlinked", 0):
        removed_rows = prune_installs(registry)
        if removed_rows:
            display_info(f"[installs] pruned {len(removed_rows)} stale index row(s)")
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# interactive checklist picker
# ---------------------------------------------------------------------------

def checklist_step(visible: Sequence[str], selected: set[str], cursor: int,
                   key: str) -> tuple[int, set[str], str]:
    """Pure checklist transitions, shared by the TUI, its tests and prompts.
    Returns (cursor, selected copy, action) with action in move/toggle/all/
    done/quit/none."""
    out = set(selected)
    if key == "up":
        return max(0, cursor - 1), out, "move"
    if key == "down":
        return min(max(0, len(visible) - 1), cursor + 1), out, "move"
    if key == "home":
        return 0, out, "move"
    if key == "end":
        return max(0, len(visible) - 1), out, "move"
    if key == "pgup":
        return max(0, cursor - 10), out, "move"
    if key == "pgdn":
        return min(max(0, len(visible) - 1), cursor + 10), out, "move"
    if key == "space" and visible:
        name = visible[min(cursor, len(visible) - 1)]
        if name in out:
            out.discard(name)
        else:
            out.add(name)
        return cursor, out, "toggle"
    if key == "a" and visible:
        if any(name not in out for name in visible):
            out.update(visible)
        else:
            out.difference_update(visible)
        return cursor, out, "all"
    if key == "enter":
        return cursor, out, "done"
    if key in ("q", "esc", "ctrl-c"):
        return cursor, out, "quit"
    return cursor, out, "none"


def _read_key() -> str:
    """One keypress as a logical name (up/down/space/enter/esc/...); single
    printable characters come back lowercased."""
    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch == "\x03":
            return "ctrl-c"
        if ch in ("\x00", "\xe0"):
            extended = msvcrt.getwch()
            return {"H": "up", "P": "down", "K": "left", "M": "right",
                    "G": "home", "O": "end", "I": "pgup", "Q": "pgdn",
                    "S": "delete"}.get(extended, "")
        if ch == "\x1b":
            return "esc"
        if ch in ("\r", "\n"):
            return "enter"
        if ch == "\x08":
            return "backspace"
        if ch == " ":
            return "space"
        return ch.lower()
    import select
    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        ch = sys.stdin.read(1)
        if ch == "\x03":
            return "ctrl-c"
        if ch == "\x1b":
            if not select.select([sys.stdin], [], [], 0)[0]:
                return "esc"
            seq = sys.stdin.read(1)
            if seq == "[":
                code = sys.stdin.read(1)
                return {"A": "up", "B": "down", "C": "right", "D": "left",
                        "H": "home", "F": "end", "5": "pgup", "6": "pgdn"}.get(code, "")
            return "esc"
        if ch in ("\r", "\n"):
            return "enter"
        if ch in ("\x7f", "\x08"):
            return "backspace"
        if ch == " ":
            return "space"
        return ch.lower()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _checklist_lines(visible: Sequence[str], selected: set[str], cursor: int,
                     installed: set[str], height: int) -> tuple[list[str], int]:
    """Plain-text checklist window; returns (lines, top index kept on screen)."""
    top = min(max(0, cursor), max(0, len(visible) - 1))
    if cursor >= top + height:
        top = cursor - height + 1
    elif cursor < top:
        top = cursor
    top = max(0, min(top, len(visible) - height))
    lines = []
    for index in range(top, min(top + height, len(visible))):
        name = visible[index]
        box = "x" if name in selected else " "
        mark = ">" if index == cursor else " "
        tag = "installed" if name in installed else "-"
        lines.append(f"{mark} [{box}] {name:<30} {tag}")
    if not lines:
        lines.append("  (no skills match the filter)")
    return lines, top


_QUESTIONARY: Any = None
_QUESTIONARY_TRIED = False


def _questionary() -> Any:
    """Return the questionary module, or None when it is not installed.

    Imported on demand: only the interactive picker needs it, and prompt_toolkit
    is heavy enough to be noticed by --help and --json runs."""
    global _QUESTIONARY, _QUESTIONARY_TRIED
    if not _QUESTIONARY_TRIED:
        _QUESTIONARY_TRIED = True
        try:
            import questionary as module
        except Exception:  # pragma: no cover - exercised only without questionary
            module = None
        _QUESTIONARY = module
    return _QUESTIONARY


def _questionary_style(q: Any) -> Any:
    """One palette shared by the picker and the apply confirmation."""
    return q.Style([
        ("qmark", "fg:ansicyan bold"),
        ("question", "bold"),
        ("pointer", "fg:ansicyan bold"),
        ("highlighted", "fg:ansicyan bold"),
        ("selected", "fg:ansigreen"),
        ("answer", "fg:ansigreen bold"),
        ("instruction", "fg:ansibrightblack"),
        ("text", ""),
    ])


def _pick_checkbox(q: Any, names: Sequence[str], selected: set[str],
                   installed: set[str]) -> set[str] | None:
    """Multi-select through questionary: coloured rows, a real cursor row and
    type-to-filter search. None means the user cancelled."""
    width = min(36, max([len(name) for name in names] + [12]))
    choices = [
        q.Choice(
            title=(f"{name}{' ' * max(2, width - len(name))}installed"
                   if name in installed else name),
            value=name,
            checked=name in selected,
        )
        for name in names
    ]
    try:
        answer = q.checkbox(
            f"skills: {len(set(names) & selected)} of {len(names)} installed"
            " - keep the ones you want",
            choices=choices,
            style=_questionary_style(q),
            use_search_filter=True,
            use_jk_keys=False,
        ).ask(kbi_msg="")
    except (KeyboardInterrupt, EOFError):
        return None
    return None if answer is None else set(answer)


def _pick_tui(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Interactive multi-select: questionary when it is installed and colour is
    on, otherwise the built-in key loop. None means the user cancelled."""
    q = _questionary()
    if q is not None and _DISPLAY.color:
        return _pick_checkbox(q, names, selected, installed)
    return _pick_keys(names, selected, installed)


def _pick_keys(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Arrow-key multi-select rendered with rich Live (or ANSI redraw). None
    means the user cancelled."""
    state_selected = set(selected)
    cursor = 0
    pending_filter = ""
    committed_filter = ""
    mode = "nav"
    height = max(5, shutil.get_terminal_size((100, 30)).lines - 8)
    sys.stdout.write("\x1b[?25l")

    def visible_now() -> list[str]:
        needle = committed_filter.lower()
        return [n for n in names if not needle or needle in n.lower()]

    def frame() -> str:
        visible = visible_now()
        lines, _top = _checklist_lines(visible, state_selected, cursor, installed, height)
        done = sum(1 for n in visible if n in state_selected)
        header = (f"skills: {len(state_selected & set(names))}/{len(names)} selected"
                  f" ({done}/{len(visible)} shown)"
                  + (f"   filter: {committed_filter}" if committed_filter else ""))
        hint = ("up/down move - space toggle - a all/none - / filter - enter plan - q quit"
                + ("   [typing filter: enter applies, esc cancels]" if mode == "filter" else ""))
        return "\n".join([header, *lines, hint])

    console = _console()
    use_live = console is not None and Live is not None
    if use_live:
        from rich.text import Text

    live: Any = None
    try:
        if use_live:
            live = Live(Text(frame()), console=console, transient=True,
                        refresh_per_second=12)
            live.__enter__()
        else:
            sys.stdout.write("\x1b[2J\x1b[H" + frame() + "\n")
            sys.stdout.flush()
        while True:
            key = _read_key()
            if key == "":
                continue
            redraw = True
            if mode == "filter":
                if key == "enter":
                    committed_filter = pending_filter
                    mode = "nav"
                elif key in ("esc", "ctrl-c"):
                    pending_filter = committed_filter
                    mode = "nav"
                elif key == "backspace":
                    pending_filter = pending_filter[:-1]
                elif len(key) == 1 and key.isprintable():
                    pending_filter += key
                else:
                    redraw = False
            elif key == "/":
                pending_filter = committed_filter
                mode = "filter"
            else:
                visible = visible_now()
                cursor, state_selected, action = checklist_step(visible, state_selected, cursor, key)
                cursor = min(cursor, max(0, len(visible) - 1))
                if action == "done":
                    return state_selected
                if action == "quit":
                    return None
                if action == "none":
                    redraw = False
            if not redraw:
                continue
            if live is not None:
                live.update(Text(frame()))
            else:
                sys.stdout.write("\x1b[2J\x1b[H" + frame() + "\n")
                sys.stdout.flush()
    finally:
        if live is not None:
            live.__exit__(None, None, None)
        sys.stdout.write("\x1b[0m\x1b[?25h")
        sys.stdout.flush()


def _pick_fallback(names: Sequence[str], selected: set[str], installed: set[str]) -> set[str] | None:
    """Numbered-prompt multi-select for pipes, dumb terminals and --no-tui."""
    shown = set(selected)
    display_info("[interactive] numbered picker (type skill numbers to toggle them)")
    for index, name in enumerate(names, start=1):
        box = "x" if name in shown else " "
        tag = " installed" if name in installed else ""
        print(f"  {index:>3}. [{box}] {name}{tag}")
    while True:
        try:
            raw = input("choose> ").strip().lower()
        except EOFError:
            return None
        if not raw:
            continue
        if raw in ("done", "d"):
            return shown
        if raw == "quit":
            return None
        if raw == "all":
            shown = set(names)
            continue
        if raw == "none":
            shown = set()
            continue
        for token in raw.replace(",", " ").split():
            if not token.isdigit():
                print(f"  ? '{token}' is not a number, 'all', 'none', 'done' or 'quit'")
                continue
            index = int(token)
            if not 1 <= index <= len(names):
                print(f"  ? no skill number {index} (1..{len(names)})")
                continue
            name = names[index - 1]
            if name in shown:
                shown.discard(name)
            else:
                shown.add(name)


def _confirm_apply(use_tui: bool) -> bool:
    """Ask before touching anything; a TUI answer gets a TUI question."""
    q = _questionary() if use_tui and _DISPLAY.color else None
    if q is not None:
        try:
            return bool(q.confirm("Apply changes?", default=False,
                                  style=_questionary_style(q)).ask(kbi_msg=""))
        except (KeyboardInterrupt, EOFError):
            return False
    try:
        answer = input("Apply changes? [y/N] ").strip().lower()
    except EOFError:
        answer = ""
    return answer in ("y", "yes")


def cmd_interactive(args: argparse.Namespace, registry: Path, jobs: int, invoked: set[str]) -> int:
    """Reconcile what stays installed: multi-select the skills to keep, then
    apply installs/uninstalls behind one [y/N] confirmation."""
    into = resolve_into(args.into) if args.into else None
    if into is not None and ({"-T", "--targets", "-A", "--agents"} & invoked):
        raise ManagerError("--into targets one folder; drop --targets")
    skills = registry_skills(registry)
    if not skills:
        raise ManagerError("the registry holds no skills to pick from")
    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
    else:
        roots = [(agent, agent_skill_dir(agent), agent) for agent in parse_agents(args.targets)]
    installed: set[str] = set()
    for _label, root, _agent in roots:
        installed.update(item["name"] for item in agent_skill_inventory(root, registry))

    names = sorted(skills, key=str.lower)
    selected = {name for name in names if name in installed}
    tui = not args.no_tui and sys.stdin.isatty() and sys.stdout.isatty()
    if tui:
        chosen = _pick_tui(names, selected, installed)
    else:
        chosen = _pick_fallback(names, selected, installed)
    if chosen is None:
        display_info("[interactive] cancelled; nothing changed")
        return 0

    to_install = sorted(chosen - installed, key=str.lower)
    to_remove = sorted(installed & (set(names) - chosen), key=str.lower)
    foreign = sorted(installed - set(names))
    rows = [[name, "install"] for name in to_install] + [[name, "uninstall"] for name in to_remove]
    title = (f"interactive plan: {len(to_install)} install, {len(to_remove)} uninstall, "
              f"{len(chosen & installed)} keep, {len(names) - len(chosen) - len(to_remove)} absent")
    if rows:
        display_table(["Skill", "Action"], rows, title=title, always=True)
    else:
        display_info(f"{title}; nothing to change")
        return 0
    if foreign:
        display_info(f"left untouched (installed but not registry skills): {', '.join(foreign)}")
    if args.dry_run:
        display_info("[interactive] dry-run: plan shown, nothing applied")
        return 0
    if not _confirm_apply(tui):
        display_info("[interactive] declined; nothing changed")
        return 0

    rc = 0
    if to_install:
        deploy_args = argparse.Namespace(
            skills=to_install, all=False, targets=args.targets, lock=args.lock,
            refresh=False, remove=False, list=False, remote=None, into=args.into,
            hard_copy=args.hard_copy, mode=args.mode, force=args.force,
            dry_run=False)
        rc |= cmd_skill(deploy_args, registry, jobs, set())
    if to_remove:
        remove_args = argparse.Namespace(
            skills=to_remove, all=False, targets=args.targets, dry_run=False,
            force=args.force, no_backup=args.no_backup)
        rc |= cmd_skill_remove(remove_args, registry, into)
    return rc


VIBER_MANIFEST = Path("../../projects/viber/viber.json")


def viber_plan(registry: Path) -> list[dict[str, Any]]:
    """Resolve the viber census into rows: phase, name, status, entry label, path (None = not in registry)."""
    manifest_file = registry / VIBER_MANIFEST
    if not manifest_file.is_file():
        raise ManagerError(f"viber manifest not found: {manifest_file}")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManagerError(f"cannot read {manifest_file}: {exc}") from exc
    known = registry_skills(registry)
    manifest_dir = manifest_file.resolve().parent
    step_info: dict[str, dict[str, str]] = {}
    for step in manifest.get("lifecycle", []):
        for name in step.get("commands", []):
            step_info[name] = {"phase": step.get("step", "-"), "status": "command"}
    for name, entry in manifest.get("skills", {}).items():
        serves = entry.get("fit", {}).get("serves", [])
        if serves and name not in step_info:
            step_info[name] = {"phase": ", ".join(serves), "status": "mandatory"}
    rows: list[dict[str, Any]] = []
    for name, entry in manifest.get("skills", {}).items():
        info = step_info.get(name, {"phase": "-", "status": "-"})
        base = {"phase": info["phase"], "status": info["status"], "entry": name}
        path_str = entry.get("path")
        if path_str:
            base_dir = manifest_dir if entry.get("owned") else registry
            resolved = (base_dir / path_str).resolve()
            if has_skill(resolved):
                rows.append({**base, "name": name, "path": resolved})
            elif resolved.is_dir():
                for member in sorted(walk_skills(resolved), key=lambda p: p.name):
                    rows.append({**base, "name": member.name, "path": member})
            else:
                rows.append({**base, "name": name, "path": None})
        else:
            rows.append({**base, "name": name, "path": known.get(name)})
    return rows


def cmd_viber(args: argparse.Namespace, registry: Path, jobs: int, invoked: set[str]) -> int:
    rows = viber_plan(registry)
    if args.list:
        display_table(
            ["Phase", "Entry", "Skill", "Status", "Path"],
            [[row["phase"], row["entry"], row["name"], row["status"],
              str(row["path"].relative_to(registry)) if row["path"] and row["path"].is_relative_to(registry)
              else str(row["path"]) if row["path"] else "not in registry"] for row in rows],
            title=f"viber skills ({len({row['path'] for row in rows if row['path']})} installable)",
            always=True,
        )
        return 0
    missing = sorted({row["entry"] for row in rows if row["path"] is None})
    if missing:
        display_warn(f"viber names skills that are not in the registry yet, skipped: {', '.join(missing)}")
    sources: list[Path] = []
    for row in rows:
        if row["path"] is not None and row["path"] not in sources:
            sources.append(row["path"])
    if not sources:
        raise ManagerError("no viber skill resolves to the registry")
    args.skills = [str(path) for path in sources]
    return cmd_skill(args, registry, jobs, invoked)


def sync_copy(record: CopyRecord, registry: Path, *, force: bool, dry_run: bool) -> tuple[str, str]:
    source = Path(record.source)
    target = Path(record.target)
    if not source.exists():
        return "failed", "source no longer exists"
    source_print = fingerprint_path(source)
    if source_print is None:
        return "failed", "source unreadable"

    if is_link_like(target) or not target.exists():
        if not dry_run:
            if target.exists() or is_link_like(target):
                remove_entry(target)
            install_copy(source, target)
            remember_copy(registry, record.skill, source, target)
        return ("would restore" if dry_run else "restored"), f"-> {target}"

    target_print = fingerprint_path(target)
    if target_print is None:
        return "failed", "copy unreadable"
    source_changed = source_print[0] != record.fingerprint
    target_changed = target_print[0] != record.target_fingerprint
    if not source_changed and not target_changed:
        return "unchanged", "in sync"
    if target_changed and not force:
        return "skipped", "copy was modified (use --force to overwrite)"
    if dry_run:
        return "would update", "source changed"
    install_copy(source, target)
    remember_copy(registry, record.skill, source, target)
    return "updated", "source -> copy"


def cmd_refresh(args: argparse.Namespace, registry: Path, jobs: int, into: Path | None) -> int:
    known = registry_skills(registry)
    if not known:
        raise ManagerError(f"no skills found in registry {registry}")
    # Children installed as their own junction resolve through the nested
    # index, so a skill tree moved inside the registry is still repairable.
    repairable = {**nested_skill_index(registry), **known}

    if into is not None:
        roots: list[tuple[str, Path, str | None]] = [(f"into {into}", into, None)]
    else:
        roots = [(agent, agent_skill_dir(agent), agent) for agent in parse_agents(args.targets)]

    if not args.no_backup and not args.dry_run:
        existing = [root for _, root, _ in roots if root.exists()]
        archive = backup_dirs(existing)
        if archive:
            display_info(f"backup: {archive}")

    records = load_records(registry)
    locked = load_lockfile(registry).get("locked", {})
    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0

    for label, root, agent in roots:
        if agent is not None:
            expected = registry / AGENT_SOURCE
            for md_target in agent_md_targets(agent):
                if not is_link_like(md_target):
                    continue
                if md_target.exists() and same_path(md_target, expected):
                    continue
                if not expected.is_file():
                    rows.append([label, "AGENTS.md", "failed", f"source missing: {expected}"])
                    counts["failed"] += 1
                    failures += 1
                    continue
                if not args.dry_run:
                    try:
                        remove_entry(md_target)
                        make_link(expected, md_target)
                    except OSError as exc:
                        rows.append([label, str(md_target), "failed", str(exc)])
                        counts["failed"] += 1
                        failures += 1
                        continue
                rows.append([label, "AGENTS.md", "would relink" if args.dry_run else "relinked",
                             f"{md_target} -> {expected}"])
                counts["would relink" if args.dry_run else "relinked"] += 1
        if not root.exists():
            rows.append([label, "-", "skipped", "skills folder is missing"])
            counts["skipped"] += 1
            continue

        for record in records.values():
            if record.kind == "dir" and is_under(Path(record.target), root):
                status, detail = sync_copy(
                    record, registry, force=args.force, dry_run=args.dry_run
                )
                rows.append([label, record.skill, status, detail])
                counts[status] += 1
                if status == "failed":
                    failures += 1

        if agent is not None:
            for name, per_agent in locked.items():
                if agent not in per_agent or name not in known:
                    continue
                direct = root / name
                if direct.exists() or is_link_like(direct) or _key(direct) in records:
                    continue
                if not args.dry_run:
                    try:
                        make_link(known[name], direct)
                    except OSError as exc:
                        rows.append([label, name, "failed", str(exc)])
                        counts["failed"] += 1
                        failures += 1
                        continue
                rows.append([label, name, "would restore" if args.dry_run else "restored",
                             f"locked -> {known[name]}"])
                counts["restored"] += 1

        for name, places in scan_existing(root, set(repairable)).items():
            direct = root / name
            if _key(direct) in records:
                continue
            source = repairable[name]
            if is_link_like(direct):
                if same_path(direct, source) and direct.exists():
                    rows.append([label, name, "unchanged", f"-> {source}"])
                    counts["unchanged"] += 1
                    continue
                if not args.dry_run:
                    clear_entries(places)
                    clear_entries([direct])
                    make_link(source, direct)
                rows.append([label, name, "would relink" if args.dry_run else "relinked", f"-> {source}"])
                counts["relinked"] += 1
                continue
            if direct.is_dir():
                if agent in MIGRATION_AGENTS or args.force:
                    if not args.dry_run:
                        clear_entries(places)
                        clear_entries([direct])
                        make_link(source, direct)
                    rows.append([label, name, "would replace" if args.dry_run else "replaced",
                                 f"real directory -> {source}"])
                    counts["replaced"] += 1
                else:
                    rows.append([label, name, "skipped", "real directory (use --force)"])
                    counts["skipped"] += 1
                continue
            if not args.dry_run:
                clear_entries(places)
                clear_entries([direct])
                make_link(source, direct)
            rows.append([label, name, "would relink" if args.dry_run else "relinked", f"-> {source}"])
            counts["relinked"] += 1

    display_table(["Target", "Skill", "Status", "Detail"], rows, title="refresh")
    display_counts(counts)
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# instructions command
# ---------------------------------------------------------------------------


def cmd_instructions(args: argparse.Namespace, registry: Path) -> int:
    source = registry / AGENT_SOURCE
    if not source.is_file():
        raise ManagerError(f"source AGENTS.md not found at {source}")

    hard = bool(args.hard_copy or args.mode == "copy")
    agents = parse_agents(args.targets)
    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0

    for agent in agents:
        for target in agent_md_targets(agent):
            status, detail = deploy_agent_file(
                source,
                target,
                hard=hard,
                force=args.force,
                registry=registry,
                dry_run=args.dry_run,
            )
            rows.append([agent, str(target), status, detail])
            counts[status] += 1
            if status == "failed":
                failures += 1

    display_table(["Target", "Instruction file", "Status", "Detail"], rows,
                  title="instruction deployment")
    display_counts(counts)
    return 1 if failures else 0


# ---------------------------------------------------------------------------
# lint command
# ---------------------------------------------------------------------------

FRONTMATTER_RE = re.compile(r"^\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)


def parse_minimal_frontmatter(raw: str) -> dict[str, str]:
    """Tiny YAML subset fallback: scalar keys, quotes and block scalars."""
    data: dict[str, str] = {}
    lines = raw.splitlines()
    index = 0
    while index < len(lines):
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", lines[index])
        if not match:
            index += 1
            continue
        key, value = match.group(1), match.group(2).strip()
        if value in {"|", ">", "|-", ">-", "|+", ">+"}:
            block: list[str] = []
            index += 1
            while index < len(lines):
                line = lines[index]
                if line.strip() and not line.startswith((" ", "\t")):
                    break
                block.append(line.strip())
                index += 1
            joiner = " " if value.startswith(">") else "\n"
            data[key] = joiner.join(block).strip()
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            inner = value[1:-1]
            data[key] = inner.replace("''", "'") if value[0] == "'" else inner
        else:
            data[key] = value
        index += 1
    return data


def read_frontmatter(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return None, f"unreadable ({exc.__class__.__name__})"
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None, "no frontmatter"
    raw = match.group(1)
    if yaml is not None:
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            location = f" at line {mark.line + 2}" if mark is not None else ""
            return None, f"invalid YAML{location}"
        if isinstance(data, dict):
            return data, None
        return None, "frontmatter must be a mapping"
    parsed = parse_minimal_frontmatter(raw)
    return (parsed, None) if parsed else (None, "frontmatter is empty or unparsable")


# `state` and `derived` are status/provenance metadata, not content. The version
# tracker strips them before hashing SKILL.md so changing a lifecycle state never
# looks like an unbumped content edit (see _Docs/skill-state.md).
VERSION_NEUTRAL_LINE_RE = re.compile(r"^(?:state|derived)[ \t]*:.*(?:\r?\n|$)", re.M)


def version_neutral_text(path: Path, text: str) -> str:
    """SKILL.md text with the version-neutral frontmatter keys removed."""
    if path.name != "SKILL.md":
        return text
    match = FRONTMATTER_RE.match(text)
    if not match:
        return text
    raw = match.group(1)
    stripped = VERSION_NEUTRAL_LINE_RE.sub("", raw)
    if stripped == raw:
        return text
    start, end = match.span(1)
    return text[:start] + stripped + text[end:]


def lint_skill_dirs(
    registry: Path,
    extra_roots: Sequence[Path],
    records: Iterable[CopyRecord],
    remote_roots: Sequence[tuple[Path, str]] = (),
) -> list[tuple[str, Path, str]]:
    seen: dict[str, tuple[str, Path, str]] = {}

    def add(name: str, path: Path, label: str) -> None:
        if not has_skill(path):
            return
        key = os.path.normcase(os.path.realpath(path))
        seen.setdefault(key, (name, path, label))

    for record in records:
        if record.kind == "dir":
            add(record.skill, Path(record.target), "hard-copy")
    for path in walk_skills(registry, prune=False):
        add(path.name, path, "registry")
    roots = [(agent_skill_dir(agent), f"target:{agent}") for agent in agent_names()]
    roots.extend((root, f"into:{root}") for root in extra_roots)
    roots.extend(remote_roots)
    for root, label in roots:
        if not root.is_dir():
            continue
        add(root.name, root, label)
        for path in walk_skills(root, prune=False):
            add(path.name, path, label)
        for path in sorted(root.iterdir()):
            if is_link_like(path) and has_skill(path):
                add(path.name, path, label)
                for nested in walk_skills(path, prune=False):
                    add(nested.name, nested, label)
    return list(seen.values())


README_NAME = "README.md"
DOCS_NAME = "_Docs"
DOCS_CATALOG_FILES = ("quick-index.md", "skill-details.md", "archive.md")
STANDALONE_CATEGORY = "Standalone (repository root)"
_README_QI_RE = re.compile(r"^- \[([^\]]+)\]\(([^)]+)\)(?: — (.*))?$")
_README_FIELD_RE = re.compile(r"^- \*\*([^*]+):\*\* (.*)$")
_README_PATH_RE = re.compile(r"\]\(([^)]+)\)")
_README_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")


def _squash(value: Any) -> str:
    return " ".join(str(value).split()) if isinstance(value, str) else ""


def _readme_path(target: str) -> str:
    """A README link target as a registry-relative posix path: decoded, no './', no anchor or title."""
    target = target.strip()
    if ' "' in target:
        target = target.split(' "', 1)[0]
    path = unquote(target.split("#", 1)[0]).replace("\\", "/").strip()
    while path.startswith("./"):
        path = path[2:]
    return path.lstrip("/")


def _path_key(path: str) -> str:
    return _readme_path(path).casefold()


def _resolve_readme_target(rel: str, base: str) -> str:
    """A cleaned (_readme_path'd) link target made registry-relative from a part's base dir."""
    return posixpath.normpath(posixpath.join(base, rel)) if base and rel else rel


def expected_catalog(registry: Path) -> dict[str, dict[str, Any]]:
    """rel SKILL.md path -> what the README must say about that skill."""
    dirs = walk_skills(registry, prune=False)
    catalog: dict[str, dict[str, Any]] = {}
    for path in dirs:
        rel = path.relative_to(registry)
        data, _ = read_frontmatter(path / "SKILL.md")
        data = data or {}
        ancestors = [other for other in dirs if other != path and is_under(path, other)]
        parent = max(ancestors, key=lambda p: len(p.parts)) if ancestors else None
        catalog[(rel / "SKILL.md").as_posix()] = {
            "dir": path,
            "name": data.get("name") if isinstance(data.get("name"), str) else path.name,
            "description": _squash(data.get("description")),
            "use_case": _squash(data.get("when_to_use")),
            "hint": _squash(data.get("argument-hint")),
            "category": rel.parts[1] if rel.parts[0] == "Groups" and len(rel.parts) > 2 else STANDALONE_CATEGORY,
            "parent": parent,
        }
    by_dir = {info["dir"]: info for info in catalog.values()}
    for info in catalog.values():
        info["parent_name"] = by_dir[info["parent"]]["name"] if info["parent"] in by_dir else None
        info["children"] = sorted(
            other["name"] for other in catalog.values() if other["parent"] == info["dir"]
        )
    return catalog


def readme_parts(registry: Path) -> list[tuple[str, str]] | None:
    """(base_dir, text) parts the catalog is parsed from, in order, or None if README is missing.

    The legacy layout keeps every catalog section inside README.md; the split
    layout keeps only the slim entry point there and carries Quick Index,
    Skill Details and Archive as files under _Docs/ (links rebased ../).
    """
    readme = registry / README_NAME
    if not readme.is_file():
        return None
    text = readme.read_text(encoding="utf-8", errors="replace")
    if "## Quick Index" in text:
        return [("", text)]
    parts = [("", text)]
    for name in DOCS_CATALOG_FILES:
        part = registry / DOCS_NAME / name
        if part.is_file():
            parts.append((DOCS_NAME, part.read_text(encoding="utf-8", errors="replace")))
    return parts


def parse_readme(text: str, base: str = "") -> dict[str, Any]:
    header, _, rest = text.partition("## Quick Index")
    quick, _, rest = rest.partition("## Skill Details")
    details_text, _, archive_text = rest.partition("## Archive")
    parsed: dict[str, Any] = {"header": header, "quick": [], "details": [], "archive": []}

    category = None
    for line in quick.splitlines():
        if line.startswith("### "):
            category = line[4:].strip()
        elif match := _README_QI_RE.match(line):
            parsed["quick"].append({"name": match[1], "path": _resolve_readme_target(_readme_path(match[2]), base), "summary": match[3] or "", "category": category})

    category, block = None, None
    for line in details_text.splitlines():
        if line.startswith("#### "):
            block = {"name": line[5:].strip().strip("`"), "category": category, "fields": {}, "base": base}
            parsed["details"].append(block)
        elif line.startswith("### "):
            category, block = line[4:].strip(), None
        elif block is not None and (match := _README_FIELD_RE.match(line)):
            block["fields"][match[1].strip()] = match[2].strip()

    for line in archive_text.splitlines():
        if match := _README_QI_RE.match(line):
            parsed["archive"].append({"name": match[1], "path": _resolve_readme_target(_readme_path(match[2]), base)})
    return parsed


def check_readme(registry: Path) -> list[tuple[str, str, str]]:
    """Return (skill, section, issue) rows where README.md/_Docs disagree with the skills on disk."""
    parts = readme_parts(registry)
    if parts is None:
        return [("-", "readme", f"{README_NAME} not found in {registry}")]
    issues: list[tuple[str, str, str]] = []
    legacy = len(parts) == 1 and "## Quick Index" in parts[0][1]
    if not legacy:
        for name in DOCS_CATALOG_FILES:
            if not (registry / DOCS_NAME / name).is_file():
                issues.append(("-", "readme", f"catalog file missing: {DOCS_NAME}/{name}"))
    header = parts[0][1].partition("## Quick Index")[0]
    if legacy:
        sub = parse_readme(parts[0][1])
    else:
        # _Docs carries the three sections in order; parse them as one flow.
        sub = parse_readme("\n".join(part_text for _, part_text in parts[1:]), DOCS_NAME)
    parsed: dict[str, Any] = {"header": header, "quick": sub["quick"], "details": sub["details"], "archive": sub["archive"]}
    catalog = expected_catalog(registry)

    archive_root = next(
        (registry / name for name in ("_Archive", "Archive") if (registry / name).is_dir()),
        registry / "Archive",
    )
    archived = sorted(
        (path / "SKILL.md").relative_to(registry).as_posix()
        for path in walk_skills(archive_root, prune=False)
    ) if archive_root.is_dir() else []
    standalone = sum(1 for info in catalog.values() if info["category"] == STANDALONE_CATEGORY)
    groups = len({info["category"] for info in catalog.values()} - {STANDALONE_CATEGORY})
    claims = [
        (r"Total active skills: \*\*(\d+)\*\*", len(catalog), "active skills"),
        (r"(\d+) standalone", standalone, "standalone skills"),
        (r"(\d+) topic groups", groups, "topic groups"),
        (r"(\d+) archived", len(archived), "archived skills"),
    ]
    for pattern, actual, label in claims:
        match = re.search(pattern, parsed["header"])
        if match is None:
            issues.append(("-", "header", f"no count of {label} (on disk: {actual})"))
        elif int(match[1]) != actual:
            issues.append(("-", "header", f"claims {match[1]} {label}, on disk: {actual}"))

    quick_by_path: dict[str, dict[str, Any]] = {}
    for entry in parsed["quick"]:
        if _path_key(entry["path"]) in quick_by_path:
            issues.append((entry["name"], "quick-index", f"listed twice ({entry['path']})"))
        quick_by_path[_path_key(entry["path"])] = entry
    details_by_path: dict[str, dict[str, Any]] = {}
    for block in parsed["details"]:
        match = _README_PATH_RE.search(block["fields"].get("Path", ""))
        if match is None:
            issues.append((block["name"], "details", "detail block has no Path link"))
            continue
        block["path"] = _resolve_readme_target(_readme_path(match[1]), block.get("base", ""))
        if _path_key(block["path"]) in details_by_path:
            issues.append((block["name"], "details", f"listed twice ({block['path']})"))
        details_by_path[_path_key(block["path"])] = block

    def check_case(name: str, section: str, listed: str, actual: str) -> None:
        if listed != actual:
            issues.append((name, section, f"path case differs: README has {listed}, disk has {actual}"))

    for rel, info in sorted(catalog.items()):
        name = info["name"]
        entry = quick_by_path.get(_path_key(rel))
        if info["parent"] is None:
            if entry is None:
                issues.append((name, "quick-index", f"missing ({rel})"))
            else:
                check_case(name, "quick-index", entry["path"], rel)
                if entry["category"] != info["category"]:
                    issues.append((name, "quick-index", f"under '{entry['category']}', expected '{info['category']}'"))
                if entry["name"] != name:
                    issues.append((name, "quick-index", f"listed as '{entry['name']}'"))
                summary = _squash(entry["summary"]).rstrip("…").rstrip()
                if summary and not info["description"].startswith(summary):
                    issues.append((name, "quick-index", "summary does not match the current description"))
        elif entry is not None:
            issues.append((name, "quick-index", f"nested under '{info['parent_name']}'; only top-level skills belong here"))

        block = details_by_path.get(_path_key(rel))
        if block is None:
            issues.append((name, "details", f"missing ({rel})"))
            continue
        check_case(name, "details", block["path"], rel)
        fields = block["fields"]
        if block["name"] != name:
            issues.append((name, "details", f"headed '{block['name']}'"))
        if block["category"] != info["category"]:
            issues.append((name, "details", f"under '{block['category']}', expected '{info['category']}'"))
        if _squash(fields.get("Description")) != info["description"]:
            issues.append((name, "details", "description differs from SKILL.md"))
        if _squash(fields.get("Use-case")) != info["use_case"]:
            issues.append((name, "details", "use-case differs from when_to_use"))
        usage = _squash(fields.get("Usage")).strip("`")
        expected_usage = f"/{name} {info['hint']}" if info["hint"] else ""
        if usage != expected_usage:
            issues.append((name, "details", "usage differs from argument-hint"))
        if (fields.get("Parent") or "").strip("`") != (info["parent_name"] or ""):
            issues.append((name, "details", f"parent should be '{info['parent_name'] or 'none'}'"))
        listed_children = sorted(part.strip().strip("`") for part in fields.get("Sub-skills", "").split(",") if part.strip())
        if listed_children != info["children"]:
            issues.append((name, "details", f"sub-skills should be {', '.join(info['children']) or 'none'}"))

    active_keys = {_path_key(rel) for rel in catalog}
    for key, entry in quick_by_path.items():
        if key not in active_keys:
            issues.append((entry["name"], "quick-index", f"stale entry: no active skill at {entry['path']}"))
    for key, block in details_by_path.items():
        if key not in active_keys:
            issues.append((block["name"], "details", f"stale entry: no active skill at {block['path']}"))

    listed_archive = {_path_key(entry["path"]): entry for entry in parsed["archive"]}
    archived_keys = {_path_key(rel): rel for rel in archived}
    for key, rel in archived_keys.items():
        entry = listed_archive.get(key)
        if entry is None:
            issues.append((Path(rel).parent.name, "archive", f"missing ({rel})"))
        else:
            check_case(entry["name"], "archive", entry["path"], rel)
    for key, entry in listed_archive.items():
        if key not in archived_keys:
            issues.append((entry["name"], "archive", f"stale entry: no archived skill at {entry['path']}"))

    reported = set(quick_by_path) | set(details_by_path) | set(listed_archive)
    scan = list(parts)
    docs_dir = registry / DOCS_NAME
    if docs_dir.is_dir():
        catalog_names = set(DOCS_CATALOG_FILES)
        for doc in sorted(docs_dir.glob("*.md")):
            if doc.name not in catalog_names:
                scan.append((DOCS_NAME, doc.read_text(encoding="utf-8", errors="replace")))
    for base, part_text in scan:
        for match in _README_LINK_RE.finditer(part_text):
            target = match[1].strip()
            if not target or target.startswith("#") or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            rel = _resolve_readme_target(_readme_path(target), base)
            if _path_key(rel) not in reported and not (registry / rel).exists():
                issues.append(("-", "links", f"broken link: {DOCS_NAME}/{target}" if base == DOCS_NAME else f"broken link: {target}"))
    return issues


_HINT_INTERFACE_RE = re.compile(r"\b(?:sub-?)?(?:commands?|modes?)\b", re.I)
_HINT_NOISE_RE = re.compile(r"\b(?:than|via|without|needs?|need|step|why|adding|every|each)\b", re.I)
_HINT_ENUM_RE = re.compile(
    r"\b(?:one|two|three|four|five|six|both|several)\s+(?:distinct\s+)?(?:sub-?)?(?:commands?|modes?)\b",
    re.I)
_HINT_MODE_LETTER_RE = re.compile(r"\b[Mm]odes?\s+[A-Z]\b")
_HINT_COLON_LABEL_RE = re.compile(r"^\s*[-*]?\s*\**\s*(?:sub-?)?(?:commands?|modes?)\s*:\**", re.M | re.I)


def command_surface_evidence(skill_md: Path, name: str) -> str:
    """Evidence that a skill presents user-facing commands or modes; '' when none.

    Strong (fires alone): an interface heading naming commands/modes, or use of the
    skill's own slash address with an argument (`/name <thing>`). Weak (two needed):
    enumeration of N commands/modes, Mode A/Mode B letters, bold Commands:/Modes: labels.
    Prose vocabulary ("dark mode", "shell commands", doc-outline headings) never counts:
    the signals are structural - headings, self-slash usage, explicit enumerations.
    """
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    body = text.split("---", 2)[2] if text.count("---") >= 2 else text
    strong: list[str] = []
    weak = 0
    for line in body.splitlines():
        title = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*$", line)
        if title:
            words = re.findall(r"[\w'’.-]+", title.group(1))
            if (len(words) <= 7
                    and not (re.match(r"^\d+[.)]\s", title.group(1)) and len(words) >= 5)
                    and _HINT_INTERFACE_RE.search(title.group(1))
                    and not _HINT_NOISE_RE.search(title.group(1))):
                strong.append(f'heading "{title.group(1)}"')
    for pat, label, kind in (
        (re.compile(rf"(?:^|[\s|`(])/{''.join(re.escape(c) for c in name)}(?=\s+[^\s`])[^`\n]*`?"),
         "self-slash usage", "strong"),
        (_HINT_ENUM_RE, "command/mode enumeration", "weak"),
        (_HINT_MODE_LETTER_RE, None, "weak"),
        (_HINT_COLON_LABEL_RE, "commands/modes label", "weak"),
    ):
        hits = pat.findall(body)
        if not hits:
            continue
        if kind == "strong":
            strong.append(f"{label} x{len(hits)}")
        elif label is None:
            letters = {h.split()[-1].upper() for h in hits}
            if len(letters) >= 2:
                strong.append(f"mode letters {sorted(letters)}")
        else:
            weak += 1
    if strong:
        return "; ".join(strong[:3])
    return f"enumeration+label x{weak}" if weak >= 2 else ""


def specialized_problem(data: dict[str, Any]) -> str | None:
    if "specialized" not in data or data["specialized"] is None:
        return "missing specialized (one technology, or none)"
    value = data["specialized"]
    items = [item.strip() for item in value.split(",")] if isinstance(value, str) else []
    if (not items or any(not SPECIALIZED_RE.fullmatch(item) or item in SPECIALIZED_REJECTED
                         for item in items)
            or (len(items) > 1 and SPECIALIZED_GENERAL in items)):
        return (f"invalid specialized {value!r} (one lowercase technology such as "
                f"'scss' or 'react-native', or '{SPECIALIZED_GENERAL}')")
    if len(items) > 1:
        return f"specialized lists {len(items)} technologies; prefer one per skill"
    canonical = SPECIALIZED_ALIASES.get(items[0])
    if canonical:
        return f"specialized {items[0]!r} is an alias; use {canonical!r}"
    return None


def in_archive_folder(path: Path) -> bool:
    """True when any path segment is an Archive folder (`Archive` or `_Archive`)."""
    return any(part.casefold() in ARCHIVE_DIR_NAMES for part in path.parts)


def state_problem(data: dict[str, Any], archived: bool) -> str | None:
    """Validate the `state` key; Archive-folder skills must declare `archive`."""
    expected = ", ".join(SKILL_STATES)
    if "state" not in data or data["state"] is None:
        example = "archive" if archived else "stable"
        return f"missing state (one of {expected}); use {example} here"
    value = data["state"]
    if not isinstance(value, str) or value.strip() not in SKILL_STATES:
        return f"invalid state {value!r} (expected one of {expected})"
    state = value.strip()
    if archived and state != "archive":
        return (f"state '{state}' under an Archive folder; archived skills must "
                "declare state: archive")
    if not archived and state == "archive":
        return ("state 'archive' outside an Archive folder; move the skill under "
                "_Archive/ or mark it deprecated instead")
    return None


DERIVED_NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*")


def derived_problem(data: dict[str, Any], own_name: str,
                    known_names: set[str]) -> str | None:
    """Validate the optional `derived` key: one known source skill, never self."""
    raw = data.get("derived")
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if not isinstance(raw, str):
        return f"invalid derived {raw!r} (one source skill name, or leave it empty)"
    source = raw.strip()
    if not DERIVED_NAME_RE.fullmatch(source):
        return f"invalid derived {source!r} (one lowercase source skill name)"
    if source == own_name:
        return "derived must name another skill, not the skill itself"
    if source not in known_names:
        return f"derived source {source!r} is not a known skill"
    return None


def archive_roots(root: Path) -> list[Path]:
    """Archive folders anywhere under the registry, matched case-insensitively."""
    found: list[Path] = []
    skip = SKIP_NAMES | {"_Docs", "_Test", "_Scripts"}
    for dirpath, dirnames, _files in os.walk(root):
        keep: list[str] = []
        for name in dirnames:
            if name.casefold() in ARCHIVE_DIR_NAMES:
                found.append(Path(dirpath) / name)
            elif name not in skip and not name.startswith("."):
                keep.append(name)
        dirnames[:] = keep
    return sorted(found)


def archive_state_findings(registry: Path) -> list[tuple[Path, dict[str, Any], str]]:
    """State findings for archived skills, which normal lint deliberately skips."""
    findings: list[tuple[Path, dict[str, Any], str]] = []
    seen: set[str] = set()
    for root in archive_roots(registry):
        for path in walk_skills(root, prune=False):
            key = os.path.normcase(os.path.realpath(path))
            if key in seen:
                continue
            seen.add(key)
            data, _error = read_frontmatter(path / "SKILL.md")
            if data is None:
                continue
            problem = state_problem(data, archived=True)
            if problem:
                findings.append((path, data, problem))
    return findings


def skill_size(path: Path) -> tuple[int, bool]:
    """SKILL.md line count and whether the skill is nothing but that file."""
    try:
        files = list(iter_files(path))
    except OSError:
        return 0, False
    solo = len(files) == 1 and files[0].name == "SKILL.md"
    try:
        text = (path / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0, solo
    return len(text.splitlines()), solo


def lint_acceptances(data: dict[str, Any] | None) -> tuple[dict[str, str], list[str]]:
    """Parse `lint-accept` (rule id -> reason). Returns (accepted, problems)."""
    raw = (data or {}).get("lint-accept")
    if raw is None:
        return {}, []
    if not isinstance(raw, dict):
        return {}, ["lint-accept must be a mapping of rule id to reason"]
    accepted: dict[str, str] = {}
    problems: list[str] = []
    for rule, reason in raw.items():
        if rule not in LINT_RULE_IDS:
            problems.append(f"lint-accept names unknown rule '{rule}'")
        elif not isinstance(reason, str) or not reason.strip():
            problems.append(f"lint-accept for '{rule}' needs a non-empty reason")
        else:
            accepted[rule] = reason.strip()
    return accepted, problems


def battery_module_findings(
    skill_dir: Path, modules: Sequence[Path]
) -> list[tuple[str, str]]:
    """Lint findings for a battery's internal modules.

    Two rules protect the router contract:

    * ``battery-method`` - every module is a routing target and needs a
      ``method.md`` entrypoint.
    * ``battery-reference`` - the parent ``SKILL.md`` body must name every
      module folder, so an agent reading the root can find the method. The
      frontmatter description is excluded: it fires the skill, it does not
      route within it.

    Returns ``(rule id, reason)`` pairs, one entry per violated rule and module.
    """
    if not modules:
        return []
    try:
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    match = FRONTMATTER_RE.match(text)
    body = text[match.end():] if match else text
    findings: list[tuple[str, str]] = []
    for module in modules:
        relative = module.relative_to(skill_dir).as_posix()
        if not (module / "method.md").is_file():
            findings.append((
                "battery-method",
                f"module '{relative}/' is missing method.md",
            ))
        token = re.compile(rf"(?<![\w-]){re.escape(module.name)}(?![\w-])", re.IGNORECASE)
        if not token.search(body):
            findings.append((
                "battery-reference",
                f"module '{relative}/' is not routed in SKILL.md",
            ))
    return findings


def _skill_top(path: Path) -> Path:
    """Outermost ancestor skill, so a sub-skill is judged against its whole skill.

    Nested skills are addressed by their own ``SKILL.md`` but their references
    may live in an ancestor's support folders; scanning the top tree keeps a
    shared reference from looking orphaned.
    """
    top = path
    parent = path.parent
    while parent != parent.parent and has_skill(parent):
        top = parent
        parent = parent.parent
    return top


def _orphan_documents(root: Path) -> list[tuple[Path, str]]:
    """Text documents that can reference a file, bounded by size and suffix."""
    documents: list[tuple[Path, str]] = []
    for path in iter_files(root):
        if path.suffix.lower() not in ORPHAN_TEXT_SUFFIXES:
            continue
        try:
            if path.stat().st_size > ORPHAN_MAX_BYTES:
                continue
            documents.append((path, path.read_text(encoding="utf-8-sig", errors="replace")))
        except OSError:
            continue
    return documents


def _orphan_exempt(path: Path, scope: Path) -> bool:
    """Entry and navigational documents are structural, not stray content."""
    name = path.name.casefold()
    if path.name.startswith("."):
        return True
    if name in {"skill.md", "index.md", "readme.md", "method.md"}:
        return True
    if path.parent.name.casefold() == "agents" and name == "openai.yaml":
        return True
    return path.parent == scope and name in ORPHAN_ROOT_DOCS


def _orphan_mentioned(path: Path, scope: Path, documents: Sequence[tuple[Path, str]]) -> bool:
    """Whether any document other than the file itself names this file.

    The full filename and the scope-relative path always count. A bare stem
    counts for non-document files (scripts, images, data), where prose commonly
    says "the logo" instead of "logo.png"; a document must be named with its
    extension, so ordinary words cannot silence a stray Markdown file.

    An ancestor folder written with a trailing slash (``references/``) routes
    everything below it, so a bundle linked as a directory is not reported file
    by file. The folder must be below the owner scope: a parent that routes to a
    sub-skill or module does not excuse a stray file inside it.
    """
    names = {path.name.casefold(), path.relative_to(scope).as_posix().casefold()}
    patterns = [re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w.-])", re.IGNORECASE)
                for name in names]
    if path.suffix.lower() not in REFERENCE_SUFFIXES and len(path.stem) >= 3:
        patterns.append(re.compile(rf"(?<![\w.-]){re.escape(path.stem)}(?![\w.-])",
                                   re.IGNORECASE))
    folder = path.parent
    while folder != scope and is_under(folder, scope):
        relative = folder.relative_to(scope).as_posix()
        patterns.append(re.compile(rf"(?<![\w.-]){re.escape(relative)}[/\\]",
                                   re.IGNORECASE))
        folder = folder.parent
    for document, text in documents:
        if document == path:
            continue
        if any(pattern.search(text) for pattern in patterns):
            return True
    return False


def _skill_scopes(
    skill_dir: Path, structure: SkillStructure
) -> list[tuple[str, Path, tuple[Path, ...]]]:
    """``(owner label, scope dir, excluded subtrees)`` for composition-aware lint.

    A plain Skill owns every file below it, a Battery-Skill's modules own their
    own files, and a Meta-Skill's children are excluded from the parent because
    each child lints itself.
    """
    scopes: list[tuple[str, Path, tuple[Path, ...]]] = [
        ("", skill_dir, (*structure.children, *structure.modules)),
    ]
    for module in structure.modules:
        scopes.append((module.relative_to(skill_dir).as_posix(), module, ()))
    return scopes


def orphan_file_findings(
    skill_dir: Path, structure: SkillStructure
) -> list[tuple[str, Path, str]]:
    """``(owner label, owner dir, reason)`` for files no document references.

    Ownership follows composition, so a stray file is attributed to its direct
    parent instead of the grandparent:

    * a plain Skill owns every file below it;
    * a Battery-Skill's modules own their own files (reported as ``battery/module``);
    * a Meta-Skill owns its root files, while each child Skill is linted as its
      own skill and owns its subtree.

    Only files with no mention in the whole skill tree are reported.
    """
    if not skill_dir.is_dir():
        return []
    documents = _orphan_documents(_skill_top(skill_dir))
    findings: list[tuple[str, Path, str]] = []
    for owner, scope, excluded in _skill_scopes(skill_dir, structure):
        for path in iter_files(scope):
            if any(is_under(path, other) for other in excluded):
                continue
            if _orphan_exempt(path, scope) or _orphan_mentioned(path, scope, documents):
                continue
            findings.append((
                owner,
                scope,
                f"file '{path.relative_to(scope).as_posix()}' is not mentioned or "
                "referenced by any document in the skill",
            ))
    findings.sort(key=lambda item: (item[0], item[2]))
    return findings


def _absolute_path_tokens(line: str) -> list[str]:
    """Absolute path tokens on one line, skipping placeholders and regex fragments."""
    found: list[tuple[int, str]] = []
    for pattern, kind in (
        (ABS_PATH_DRIVE_RE, "drive"),
        (ABS_PATH_UNC_RE, "unc"),
        (ABS_PATH_POSIX_RE, "posix"),
    ):
        for match in pattern.finditer(line):
            token = match.group(0)
            if any(char in ABS_PATH_META for char in token):
                continue
            if kind == "drive":
                rest = match.group(1)
                if not rest or not (rest[0].isalnum() or rest[0] == "_"):
                    continue
            elif kind == "posix":
                rest = match.group(1)
                if not rest or len(rest) < 2:
                    continue
                segment = rest[1:].split("/", 1)[0]
                if (not segment or segment[0] in ABS_PATH_BAD_FIRST
                        or not any(char.isalnum() for char in segment)):
                    continue
            found.append((match.start(), token))
    found.sort()
    return [token for _start, token in found]


def _absolute_path_hits(path: Path) -> list[tuple[int, str]]:
    """``(line, token)`` for machine-specific paths in a text document."""
    try:
        if path.stat().st_size > ORPHAN_MAX_BYTES:
            return []
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    hits: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#!"):
            continue
        for token in _absolute_path_tokens(line):
            hits.append((number, token))
    return hits


def absolute_path_findings(
    skill_dir: Path, structure: SkillStructure
) -> list[tuple[str, Path, str]]:
    """``(owner label, owner dir, reason)`` for documents naming machine paths.

    A relative path or a self-resolving variable works on every machine; a
    drive letter, a UNC share, or a POSIX home/temp/mount path only works on the
    one machine that wrote it. Ownership follows composition, like orphan-file.
    """
    if not skill_dir.is_dir():
        return []
    findings: list[tuple[str, Path, str]] = []
    for owner, scope, excluded in _skill_scopes(skill_dir, structure):
        for path in iter_files(scope):
            if any(is_under(path, other) for other in excluded):
                continue
            if (path.suffix.lower() not in ORPHAN_TEXT_SUFFIXES
                    or path.name.startswith(".")):
                continue
            if path.parent.name.casefold() == "agents" and path.name.casefold() == "openai.yaml":
                continue
            hits = _absolute_path_hits(path)
            if not hits:
                continue
            first: dict[str, int] = {}
            for line, token in hits:
                first.setdefault(token, line)
            shown = list(first.items())[:3]
            detail = ", ".join(f"'{token}' (line {line})" for token, line in shown)
            if len(first) > 3:
                detail += f" and {len(first) - 3} more"
            findings.append((
                owner,
                scope,
                f"file '{path.relative_to(scope).as_posix()}' has absolute "
                f"path{'s' if len(first) > 1 else ''} {detail}; use a relative path "
                "or a self-resolving variable (%USERPROFILE%, $HOME)",
            ))
    findings.sort(key=lambda item: (item[0], item[2]))
    return findings


def _fence_language(info: str) -> str | None:
    """Language family named by a fence info string, or None when uncounted.

    The first recognizable token wins, so ``python linenos``, ``{.ts .numbered}``
    and ``c++`` all resolve. Markup, data, diagram, output and unlabeled fences
    resolve to None: they are not paradigm examples, or their language cannot
    be proven.
    """
    for token in CODE_FENCE_INFO_RE.findall(info):
        token = token.lstrip(".").lower()
        stem = token.split(".", 1)[0]
        for candidate in (token, stem, stem.rstrip("0123456789")):
            family = CODE_FENCE_LANGUAGES.get(candidate)
            if family:
                return family
    return None


def single_language_findings(
    skill_dir: Path, structure: SkillStructure
) -> list[str]:
    """``single-language`` reasons: a general skill mono-lingual in its examples.

    Only the skill's own documents count: nested skills (Meta-Skill children)
    are linted as skills in their own right, while Battery-Skill modules stay
    inside the parent's tree and share its ``specialized`` value. The finding
    fires when at least ``SINGLE_LANGUAGE_MIN_BLOCKS`` labeled code fences all
    land in one language family — the shape the polyglot skill warns against
    for a skill that declares ``specialized: none``.
    """
    if not skill_dir.is_dir():
        return []
    excluded = tuple(structure.children)
    counts: Counter[str] = Counter()
    for path in iter_files(skill_dir):
        if path.suffix.lower() not in {".md", ".mdx"}:
            continue
        if any(is_under(path, child) for child in excluded):
            continue
        try:
            if path.stat().st_size > ORPHAN_MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for match in CODE_FENCE_RE.finditer(text):
            family = _fence_language(match.group("info"))
            if family:
                counts[family] += 1
    total = sum(counts.values())
    if total < SINGLE_LANGUAGE_MIN_BLOCKS or len(counts) != 1:
        return []
    family = next(iter(counts))
    return [
        f"all {total} labeled code blocks are {family} while the skill declares "
        "specialized: none; add polyglot examples across paradigm families or "
        "declare the technology binding (see the polyglot skill)"
    ]


def _lint_entry(path: Path) -> str:
    """The entry file shown for a lint finding: SKILL.md, module method.md, or the folder."""
    for entry in ("SKILL.md", "method.md"):
        if (path / entry).is_file():
            return str(path / entry)
    return str(path)


def cmd_lint(args: argparse.Namespace, registry: Path, jobs: int, issues: Sequence[SyncIssue]) -> int:
    limit = args.max_description
    if limit <= 0:
        raise ManagerError("--max-description must be a positive number")
    extra_roots = [resolve_into(value) for value in (args.into or [])]
    remote_roots: list[tuple[Path, str]] = []
    if getattr(args, "remote", False):
        for info in remotes_all().values():
            root = remote_root(info)
            if root is not None:
                remote_roots.append((root, f"remote:{info['name']}"))
            else:
                display_warn(f"remote '{info['name']}' is not fetched yet; skipped "
                             "(run `manager.py remote --update`)")
    records = list(load_records(registry).values())
    skills = lint_skill_dirs(registry, extra_roots, records, remote_roots)
    if not skills:
        display_warn(f"no SKILL.md files found in {registry} or the configured skill folders")
    registry_skill_names = {name for name, _path, label in skills if label == "registry"}

    frontmatters = map_concurrent(
        lambda item: read_frontmatter(item[1] / "SKILL.md"), skills, jobs
    )
    sizes = map_concurrent(lambda item: skill_size(item[1]), skills, jobs)
    warnings: list[tuple[str, str, Path, int | None, str]] = []
    accepted: list[tuple[str, str, Path, str, str, str]] = []
    checked_rows: list[list[str]] = []
    registry_names: dict[str, Path] = {}
    type_counts: Counter[str] = Counter()
    tracked_paths = set(registry_skills(registry).values())
    total_checked = 0
    if yaml is None:
        warnings.append(("-", "environment", registry, None, "YAML validation unavailable; install PyYAML for full validation"))
    for (name, path, label), (data, error), (lines, solo) in zip(skills, frontmatters, sizes):
        total_checked += 1
        structure = inspect_directory(path)
        skill_type = SKILL_TYPES[structure.kind]
        type_counts[structure.kind] += 1
        accept, accept_problems = lint_acceptances(data)

        def emit(rule: str, reason: str, length: int | None = None,
                 owner: Path | None = None, owner_name: str | None = None) -> None:
            shown_name = owner_name or name
            if rule in accept:
                accepted.append((shown_name, label, owner or path, reason, rule, accept[rule]))
            else:
                warnings.append((shown_name, label, owner or path, length, reason))

        for problem in accept_problems:
            warnings.append((name, label, path, None, problem))
        for issue in structure.issues:
            emit("mixed-composition", issue)
        if label == "registry" or label.startswith(("into:", "remote:")):
            if structure.kind == "battery-skill":
                for rule, reason in battery_module_findings(path, structure.modules):
                    emit(rule, reason)
            for owner, owner_path, reason in orphan_file_findings(path, structure):
                emit("orphan-file", reason, owner=owner_path,
                     owner_name=f"{name}/{owner}" if owner else None)
            for owner, owner_path, reason in absolute_path_findings(path, structure):
                emit("absolute-path", reason, owner=owner_path,
                     owner_name=f"{name}/{owner}" if owner else None)
        if data is not None and not args.no_version and path not in tracked_paths:
            version = _norm_version(data.get("version"))
            if version is None or SEMVER_RE.fullmatch(version) is None:
                emit("version", "missing or invalid version (expected semver X.Y.Z)")
        if data is None:
            emit("frontmatter", error or "missing frontmatter")
            checked_rows.append([name, skill_type, label, "missing", "missing", str(path)])
            continue
        state_issue = state_problem(data, in_archive_folder(path)) if label == "registry" else None
        if state_issue:
            emit("state", state_issue)
        if label == "registry":
            problem = specialized_problem(data)
            if problem:
                emit("specialized", problem)
            spec = data.get("specialized")
            if isinstance(spec, str) and spec.strip() == SPECIALIZED_GENERAL:
                for reason in single_language_findings(path, structure):
                    emit("single-language", reason)
            if not solo and lines >= SKILL_LENGTH_LIMIT:
                emit("skill-length",
                     f"SKILL.md has {lines} lines (limit {SKILL_LENGTH_LIMIT}); "
                     "split depth into references/ or modules")
            if not str(data.get("argument-hint") or "").strip():
                evidence = command_surface_evidence(
                    path / "SKILL.md", str(data.get("name") or path.name))
                if evidence:
                    emit("argument-hint",
                         f"presents commands/modes ({evidence}); declare argument-hint")
        skill_name = data.get("name")
        if not isinstance(skill_name, str) or not re.fullmatch(r"[a-z0-9-]+", skill_name):
            emit("name", "missing or invalid name (use lowercase letters, digits and hyphens)")
        else:
            if skill_name != path.name:
                emit("name-mismatch", f"name '{skill_name}' does not match folder '{path.name}'")
            if label == "registry":
                previous = registry_names.setdefault(skill_name, path)
                if previous != path:
                    emit("duplicate-name", f"duplicate name '{skill_name}' also at {previous}")
        derived_issue = derived_problem(
            data, skill_name if isinstance(skill_name, str) else path.name,
            registry_skill_names) if label == "registry" else None
        if derived_issue:
            emit("derived", derived_issue)
        description = data.get("description")
        if not isinstance(description, str) or not description.strip():
            emit("description", "missing description")
            checked_rows.append([name, skill_type, label, "missing", "missing", str(path)])
            continue
        if "\n" in description.strip() or "\r" in description.strip():
            emit("description-multiline", "description must be a single-line string")
        tags = DESCRIPTION_TAG_RE.findall(description)
        if tags:
            found = ", ".join(sorted(set(tags)))
            emit("description-markup",
                 f"description contains XML tags ({found}); use plain text or {{placeholder}}")
        length = len(description)
        size_state = "over" if length > limit else "ok"
        checked_rows.append([name, skill_type, label, str(length), size_state, str(path)])
        if length > limit:
            emit("description-length", "over limit", length)

    for archived_path, archived_data, reason in archive_state_findings(registry):
        accept, _problems = lint_acceptances(archived_data)
        if "state" in accept:
            accepted.append((archived_path.name, "registry", archived_path / "SKILL.md",
                             reason, "state", accept["state"]))
        else:
            warnings.append((archived_path.name, "registry", archived_path / "SKILL.md",
                             None, reason))

    version_warnings: list[tuple[str, str, str, str, str]] = []
    version_stats: Counter = Counter()
    if not args.no_version:
        version_warnings, version_stats = check_versions(registry, jobs)

    if version_warnings:
        display_table(
            ["Skill", "Version", "Suggested bump", "Reason", "Path"],
            [[n, ver, sugg, reason, str(registry / rel / "SKILL.md")]
             for n, ver, sugg, reason, rel in version_warnings],
            title=f"version warnings ({len(version_warnings)})",
            always=True,
        )
    if _DISPLAY.verbose and version_stats:
        display_kv(
            [(k, str(v)) for k, v in sorted(version_stats.items())],
            title="version tracking", always=True,
        )

    if warnings:
        rows = []
        for name, label, path, length, reason in warnings:
            rows.append([name, label, str(length) if length is not None else "-", reason, _lint_entry(path)])
        display_table(
            ["Skill", "Location", "Chars", "Issue", "Path"],
            rows,
            title=f"skill warnings ({len(warnings)})",
            always=True,
        )
    if _DISPLAY.verbose and accepted:
        display_table(
            ["Skill", "Location", "Rule", "Finding", "Accepted because"],
            [[n, lab, rule, reason, why] for n, lab, _p, reason, rule, why in accepted],
            title=f"accepted findings ({len(accepted)})",
            always=True,
        )
    if _DISPLAY.verbose and checked_rows:
        display_table(
            ["Skill", "Type", "Location", "Chars", "State", "Path"],
            checked_rows,
            title="all checked skills",
            always=True,
        )
    if issues:
        display_table(
            ["Skill", "State", "Target", "Detail"],
            [[issue.skill, issue.state, issue.target, issue.detail] for issue in issues],
            title=f"synchronization issues ({len(issues)})",
            always=True,
        )
    readme_issues = check_readme(registry) if args.readme else []
    if readme_issues:
        display_table(
            ["Skill", "Section", "Issue"],
            [list(row) for row in readme_issues],
            title=f"README issues ({len(readme_issues)})",
            always=True,
        )

    hard_copies = sum(1 for record in records if record.kind == "dir")
    summary = [
        ("Registry", str(registry)),
        ("Roots scanned", str(1 + len(extra_roots) + sum(
            1 for agent in agent_names() if agent_skill_dir(agent).is_dir()
        ))),
        ("SKILL.md files checked", str(total_checked)),
        *[(title, str(type_counts[kind])) for kind, title in SKILL_TYPES.items()],
        ("Hard copies tracked", str(hard_copies)),
        ("Skill warnings", str(len(warnings))),
        ("Accepted findings", str(len(accepted))),
        ("Synchronization issues", str(len(issues))),
    ]
    if args.readme:
        summary.append(("README issues", str(len(readme_issues))))
    if not args.no_version:
        summary.append(("Version warnings", str(len(version_warnings))))
    summary.append(("Description limit", f"{limit} characters"))
    display_kv(summary, title="lint summary", always=True)
    if not warnings and not issues and not readme_issues and not version_warnings:
        tail = " and README.md matches the registry" if args.readme else ""
        display_ok(
            f"all {total_checked} SKILL.md files passed metadata checks and no synchronization issues were found{tail}"
        )

    return 1 if (args.strict and (warnings or issues or readme_issues or version_warnings)) else 0


# ---------------------------------------------------------------------------
# Skill versions: git-aware change tracking and bump suggestions
# ---------------------------------------------------------------------------


def load_versions(registry: Path) -> dict[str, Any]:
    data = kv_get(registry, "versions")
    if not isinstance(data, dict):
        return {"version": 1, "skills": {}}
    data.setdefault("version", 1)
    if not isinstance(data.get("skills"), dict):
        data["skills"] = {}
    return data


def save_versions(registry: Path, data: dict[str, Any]) -> None:
    kv_set(registry, "versions", data)


def _git(cwd: Path, *args: str, strip: bool = True) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() if strip else proc.stdout


def git_root(registry: Path) -> Path | None:
    out = _git(registry, "rev-parse", "--show-toplevel")
    return Path(out) if out else None


def git_head(registry: Path) -> str | None:
    return _git(registry, "rev-parse", "HEAD")


def git_status_map(registry: Path) -> dict[str, str]:
    """Working-tree changes keyed by path relative to the registry."""
    root = git_root(registry)
    if root is None:
        return {}
    out = _git(root, "status", "--porcelain", strip=False)
    if not out:
        return {}
    try:
        reg_rel = registry.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        reg_rel = "."
    prefix = "" if reg_rel == "." else reg_rel.rstrip("/") + "/"
    changes: dict[str, str] = {}
    for line in out.splitlines():
        if len(line) < 4:
            continue
        code, path = line[:2], line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip().strip('"')
        if prefix:
            if not path.startswith(prefix):
                continue
            path = path[len(prefix):]
        changes[path] = code
    return changes


def git_last_commit(registry: Path, rel: str) -> str | None:
    out = _git(registry, "log", "-1", "--format=%h %cs", "--", rel)
    return out or None


def skill_git_state(rel: str, status_map: dict[str, str]) -> str:
    if not status_map:
        return "clean"
    prefix = rel.rstrip("/") + "/"
    codes = [code for path, code in status_map.items() if path == rel or path.startswith(prefix)]
    if not codes:
        return "clean"
    if all(code == "??" for code in codes):
        return "untracked"
    if any(code == "??" for code in codes):
        return "mixed"
    return "modified"


def skill_snapshot(path: Path) -> dict[str, Any]:
    files: dict[str, str] = {}
    for file_path in iter_files(path):
        rel = file_path.relative_to(path).as_posix()
        if rel == "SKILL.md":
            try:
                with file_path.open("r", encoding="utf-8", errors="replace",
                                    newline="") as handle:
                    text = handle.read()
            except OSError:
                files[rel] = "unreadable"
                continue
            files[rel] = hashlib.sha256(
                version_neutral_text(file_path, text).encode("utf-8")
            ).hexdigest()
        else:
            files[rel] = hash_file(file_path) or "unreadable"
    combined = hashlib.sha256(
        "\n".join(f"{rel}:{files[rel]}" for rel in sorted(files)).encode("utf-8")
    ).hexdigest()
    return {"files": files, "fingerprint": combined, "file_count": len(files)}


def classify_change(old_files: dict[str, str], new_files: dict[str, str]) -> tuple[str | None, str]:
    """Suggest a semver bump from a per-file hash diff. Returns (suggestion, reason).

    Rules: edited/renamed files -> patch; new files -> minor; files both added and
    removed (a merge or rewrite) -> major. Renames are paired by identical hash so
    they read as patch, not as add+remove. This is a suggestion, never an auto-bump.
    """
    old_keys, new_keys = set(old_files), set(new_files)
    added = new_keys - old_keys
    deleted = old_keys - new_keys
    modified = {k for k in old_keys & new_keys if old_files[k] != new_files[k]}
    added_by_hash: dict[str, list[str]] = {}
    for k in added:
        added_by_hash.setdefault(new_files[k], []).append(k)
    renames: list[tuple[str, str]] = []
    remaining_deleted: set[str] = set()
    for k in deleted:
        bucket = added_by_hash.get(old_files[k])
        if bucket:
            renames.append((k, bucket.pop()))
        else:
            remaining_deleted.add(k)
    remaining_added = {k for bucket in added_by_hash.values() for k in bucket}
    if remaining_added and remaining_deleted:
        return "major", "files added and removed (possible merge or rewrite)"
    if remaining_added:
        return "minor", "new files added"
    if remaining_deleted:
        return "minor", "files removed"
    if renames and not modified:
        return "patch", "files renamed"
    if modified or renames:
        return "patch", "files edited"
    return None, "no change"


def _is_rename(old_files: dict[str, str], new_files: dict[str, str]) -> bool:
    """True when two snapshots are the same skill under a new name.

    A rename changes the ``name:`` field in SKILL.md, so the tree fingerprint is not
    identical. Treat it as a rename when the file set matches and every file except
    SKILL.md is byte-identical (SKILL.md may differ only by its name field).
    """
    if not old_files or set(old_files) != set(new_files):
        return False
    return all(old_files[k] == new_files[k] for k in old_files if k != "SKILL.md")


def _build_entry(name: str, rel: str, version: str | None, snap: dict[str, Any],
                 head: str | None, files: dict[str, str] | None = None,
                 fingerprint: str | None = None) -> dict[str, Any]:
    return {
        "version": version,
        "name": name,
        "path": rel,
        "commit": head,
        "fingerprint": fingerprint if fingerprint is not None else snap["fingerprint"],
        "file_count": snap["file_count"],
        "files": files if files is not None else snap["files"],
    }


def _norm_version(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def check_versions(registry: Path, jobs: int) -> tuple[list[tuple[str, str, str, str, str]], Counter]:
    """Track registry skill versions against a stored baseline.

    Warns when a skill changed (committed or working-tree) without a version bump,
    suggesting patch/minor/major from the change shape. A move (same name, new path,
    unchanged content) needs no bump; a rename suggests patch. New skills are recorded
    as a baseline. The state file is updated: bumps and moves rebaseline, unbumped
    changes keep the old baseline so the warning persists.
    """
    skills = registry_skills(registry)
    state = load_versions(registry)
    old_entries = state.get("skills", {})
    head = git_head(registry)
    names = sorted(skills)
    snaps = map_concurrent(lambda n: skill_snapshot(skills[n]), names, jobs)
    frontmatters = map_concurrent(lambda n: read_frontmatter(skills[n] / "SKILL.md"), names, jobs)
    current: dict[str, dict[str, Any]] = {}
    for n, snap, (data, _err) in zip(names, snaps, frontmatters):
        current[n] = {
            "rel": skills[n].relative_to(registry).as_posix(),
            "ver": _norm_version(data.get("version") if isinstance(data, dict) else None),
            "snap": snap,
        }
    by_fp: dict[str, str] = {}
    for n, e in old_entries.items():
        if e.get("fingerprint"):
            by_fp.setdefault(e["fingerprint"], n)
    cur_names = set(current)
    warnings: list[tuple[str, str, str, str, str]] = []
    stats: Counter = Counter()
    new_entries: dict[str, Any] = {}
    consumed: set[str] = set()

    for n in names:
        c = current[n]
        snap, rel, ver = c["snap"], c["rel"], c["ver"]
        valid = ver is not None and SEMVER_RE.match(ver) is not None
        if ver is None:
            warnings.append((n, "-", f"set {INITIAL_VERSION}", "missing version", rel))
            stats["missing_version"] += 1
        elif not valid:
            warnings.append((n, ver, "fix to X.Y.Z", "invalid version (expected semver X.Y.Z)", rel))
            stats["invalid_version"] += 1

        if n in old_entries:
            match, kind = n, "name"
        else:
            match, kind = None, "new"
            fp_name = by_fp.get(snap["fingerprint"])
            if fp_name and fp_name not in cur_names and fp_name not in consumed:
                match, kind = fp_name, "rename"
            else:
                for sn in sorted(old_entries):
                    if sn in cur_names or sn in consumed:
                        continue
                    if _is_rename(old_entries[sn].get("files", {}), snap["files"]):
                        match, kind = sn, "rename"
                        break

        if kind == "new":
            stats["new"] += 1
            new_entries[n] = _build_entry(n, rel, ver, snap, head)
            continue

        consumed.add(match)
        e = old_entries[match]
        old_ver = _norm_version(e.get("version"))
        old_files = e.get("files", {})
        old_fp = e.get("fingerprint")
        old_path = e.get("path")
        sugg, reason = classify_change(old_files, snap["files"])
        path_changed = old_path != rel
        bumped = valid and ver != old_ver

        if kind == "rename":
            if bumped:
                stats["bumped"] += 1
                sv, sf, sfp = ver, snap["files"], snap["fingerprint"]
            else:
                stats["unbumped"] += 1
                warnings.append((n, ver or "-", "patch", "skill renamed", rel))
                sv, sf, sfp = old_ver, old_files, old_fp
        elif sugg is None and path_changed:
            stats["moved"] += 1
            sv, sf, sfp = (ver if valid else old_ver), snap["files"], snap["fingerprint"]
        elif sugg is None:
            stats["unchanged"] += 1
            sv, sf, sfp = (ver if valid else old_ver), snap["files"], snap["fingerprint"]
        elif bumped:
            stats["bumped"] += 1
            sv, sf, sfp = ver, snap["files"], snap["fingerprint"]
        else:
            stats["unbumped"] += 1
            extra = f"; moved from {old_path}" if path_changed else ""
            warnings.append((n, ver or "-", sugg or "patch", reason + extra, rel))
            sv, sf, sfp = old_ver, old_files, old_fp
        new_entries[n] = _build_entry(n, rel, sv, snap, head, files=sf, fingerprint=sfp)

    for n in old_entries:
        if n not in consumed:
            stats["deleted"] += 1

    new_state = {"version": 1, "skills": new_entries}
    if new_state != state:
        save_versions(registry, new_state)
    return warnings, stats


def cmd_report(args: argparse.Namespace, registry: Path, jobs: int) -> int:
    roots: list[tuple[str, Path]] = [("", registry)]
    upstream_links = upstream_all()
    if getattr(args, "remote", False):
        for info in remotes_all().values():
            root = remote_root(info)
            if root is None:
                display_warn(f"remote '{info['name']}' is not fetched yet; skipped "
                             "(run `manager.py remote --update`)")
                continue
            roots.append((f"remote:{info['name']}/", root))

    wanted = set(args.skills)
    missing = set(wanted)
    rows: list[dict[str, Any]] = []
    counted_files: set[Path] = set()
    heads: list[tuple[str, str | None]] = []
    for prefix, base in roots:
        inventory = walk_skills(base, prune=False)
        if prefix and has_skill(base):
            inventory.insert(0, base)
        paths = [p for p in inventory if p.name in wanted] if wanted else list(inventory)
        for path in paths:
            missing.discard(path.name)
        status_map = git_status_map(base)
        head = git_head(base)
        heads.append((prefix.rstrip("/") or "registry", head))
        frontmatters = map_concurrent(lambda path: read_frontmatter(path / "SKILL.md"), paths, jobs)
        snaps = map_concurrent(skill_snapshot, paths, jobs)
        for path, (data, _err), snap in zip(paths, frontmatters, snaps):
            ver, desc_len = "-", 0
            if isinstance(data, dict):
                v = data.get("version")
                ver = str(v) if v is not None else "-"
                d = data.get("description")
                desc_len = len(d) if isinstance(d, str) else 0
            structure = inspect_directory(path)
            parent = skill_parent(path, inventory)
            rel = path.relative_to(base).as_posix()
            counted_files.update(path / name for name in snap["files"])
            row = {
                "name": path.name, "type": structure.kind,
                "parent": parent.relative_to(base).as_posix() if parent else None,
                "children": [child.relative_to(path).as_posix() for child in structure.children],
                "modules": [module.relative_to(path).as_posix() for module in structure.modules],
                "issues": list(structure.issues),
                "version": ver, "files": snap["file_count"], "desc": desc_len,
                "solo": snap["file_count"] == 1 and "SKILL.md" in snap["files"],
                "git": skill_git_state(rel, status_map), "path": prefix + rel,
                "upstream": upstream_links.get(path.name, {}).get("url"),
            }
            if _DISPLAY.verbose:
                row["last_commit"] = git_last_commit(base, rel) or "-"
            rows.append(row)
    if wanted:
        for name in sorted(missing):
            hint = skill_suggestion_hint(name, Path.cwd(), registry)
            display_warn(f"no {'registry or remote ' if len(roots) > 1 else 'registry '}skill named '{name}'"
                         + (f" - {hint}" if hint else ""))
    head = heads[0][1] if heads else None
    sort_key = args.sort
    rows.sort(key=lambda r: r[sort_key] if sort_key != "name" else r["name"].lower(),
              reverse=args.reverse)
    type_counts = {kind: sum(row["type"] == kind for row in rows) for kind in SKILL_TYPES}
    if args.json:
        print(json.dumps({"registry": str(registry), "head": head, "skills": rows,
                          "types": type_counts, "total_files": len(counted_files),
                          "remote_heads": {label: h for label, h in heads[1:]}}, indent=2))
        return 0
    headers = ["Skill", "Type", "Parent", "Version", "Files", "SKILL.md only", "Desc chars", "Git", "Path"]
    table_rows = [[r["name"], SKILL_TYPES[r["type"]], r["parent"] or "-", r["version"],
                   str(r["files"]), "yes" if r["solo"] else "-", str(r["desc"]), r["git"], r["path"]]
                  for r in rows]
    if any(r["upstream"] for r in rows):
        headers.append("Upstream")
        for r, tr in zip(rows, table_rows):
            tr.append(r["upstream"] or "-")
    if _DISPLAY.verbose:
        headers.append("Last commit")
        for r, tr in zip(rows, table_rows):
            tr.append(r.get("last_commit", "-"))
    display_table(headers, table_rows, title=f"skill report ({len(rows)})", always=True)
    display_table(["Skill", "Issue"], [[r["path"], issue] for r in rows for issue in r["issues"]],
                  title="composition warnings", always=True)
    avg_desc = round(sum(r["desc"] for r in rows) / len(rows)) if rows else 0
    summary = [
        ("Skills", str(len(rows))),
        *[(title, str(type_counts[kind])) for kind, title in SKILL_TYPES.items()],
        ("Total files (unique)", str(len(counted_files))),
        ("Solo SKILL.md skills", str(sum(1 for r in rows if r["solo"]))),
        ("Avg description chars", str(avg_desc)),
        ("Sorted by", f"{sort_key}{' (desc)' if args.reverse else ' (asc)'}"),
        ("Git HEAD", head or "-"),
        *[("Git HEAD " + label, h or "-") for label, h in heads[1:]],
    ]
    display_kv(summary, title="report summary", always=True)
    return 0


def cmd_find(args: argparse.Namespace, registry: Path, jobs: int) -> int:
    removed = prune_installs(registry)
    if removed:
        display_info(f"[installs] pruned {len(removed)} stale --into record(s)")
    locked = load_lockfile(registry).get("locked", {})
    upstream = upstream_all()
    locations: list[tuple[str, Path]] = []
    structures: dict[Path, SkillStructure] = {}

    def structure(path: Path) -> SkillStructure:
        if path not in structures:
            structures[path] = inspect_directory(path)
        return structures[path]

    def add_tree(label: str, root: Path, include_root: bool = True) -> None:
        paths = walk_skills(root, prune=False)
        if include_root:
            paths.insert(0, root)
        for path in paths:
            locations.append((label, path))
            for module in structure(path).modules:
                locations.append((label, module))
            for parent in path.parents:
                if parent == root or not is_under(parent, root):
                    break
                locations.append((label, parent))

    add_tree("registry", registry, include_root=False)
    for archive in archive_roots(registry):
        add_tree("archive", archive)
    for agent in agent_names():
        directory = agent_skill_dir(agent)
        if directory.is_dir():
            for entry in sorted(directory.iterdir()):
                if entry.is_dir() or is_link_like(entry):
                    add_tree(f"target:{agent}", entry)
    for entry in load_installs(registry).get("into", {}).values():
        add_tree("into (recorded)", Path(entry["target"]))
    if getattr(args, "remote", False):
        for info in remotes_all().values():
            root = remote_root(info)
            if root is None:
                display_warn(f"remote '{info['name']}' is not fetched yet; skipped "
                             "(run `manager.py remote --update`)")
                continue
            add_tree(f"remote:{info['name']}", root)

    found_any = False
    for item in dict.fromkeys(args.skills):
        candidate = Path(os.path.abspath(Path(item).expanduser()))
        explicit = candidate.is_dir() or is_link_like(candidate)
        query = candidate.name if explicit else item
        segments = skill_query_segments(query)
        if len(segments) == 1:
            wanted_key = skill_name_key(segments[0])
            matches = [(label, path) for label, path in locations
                       if skill_name_key(path.name) == wanted_key]
        else:
            wanted_parts = [segment.casefold() for segment in segments]
            matches = [
                (label, path) for label, path in locations
                if [part.casefold() for part in path.parts[-len(wanted_parts):]]
                == wanted_parts
            ]
        if explicit:
            matches.append(("path argument", candidate))
        rows: list[list[str]] = []
        seen: set[str] = set()
        for label, path in matches:
            key = _key(path)
            if key in seen:
                continue
            seen.add(key)
            info = structure(path)
            kind = SKILL_TYPES.get(info.kind, info.kind)
            notes: list[str] = []
            parent = skill_parent(path, (p for p in path.parents if has_skill(p)))
            if info.kind in SKILL_TYPES:
                if parent:
                    notes.append(f"sub-skill of {parent.name}")
                if info.children:
                    notes.append(f"{len(info.children)} independent sub-skill(s)")
                if info.modules:
                    notes.append(f"{len(info.modules)} internal module(s), not independent")
            elif info.kind == "group":
                notes.append(f"not a skill; holds {len(info.children)} skill(s)")
            elif info.kind == "plain":
                if parent and path in structure(parent).modules:
                    notes.append(f"internal module of {parent.name}; not an independent skill")
                else:
                    notes.append("no SKILL.md; not a skill")
            else:
                notes.append("BROKEN link; no live skill verified")
            if is_link_like(path):
                link_kind = "symlink" if path.is_symlink() else "junction"
                notes.append(f"{link_kind} -> {os.path.realpath(path)}")
            elif label.startswith("target:") and info.kind in SKILL_TYPES:
                notes.append("hard copy")
            if label == "archive":
                notes.append("archived; not linked or synced")
            notes.extend(info.issues)
            if path.name in upstream:
                notes.append(f"upstream: {upstream[path.name]['url']}")
            shown = path.relative_to(registry).as_posix() if is_under(path, registry) else str(path)
            rows.append([label, kind, shown, "; ".join(notes)])
        leaf_key = skill_name_key(segments[-1]) if segments else ""
        for db_name in sorted(n for n in locked if n and skill_name_key(n) == leaf_key):
            rows.append(["database", "lock record", ", ".join(sorted(locked[db_name])),
                         "record only; not proof of a live skill"])
        for db_name in sorted(n for n in upstream if n and skill_name_key(n) == leaf_key):
            rows.append(["database", "upstream link", upstream[db_name]["url"],
                         f"linked {upstream[db_name]['linked_at']}; "
                         "`manager.py upstream --status` checks it"])
        if rows:
            found_any = True
            display_table(["Where", "Type", "Path", "Note"], rows,
                          title=f"find: {item} ({len(rows)} match(es))", always=True)
        else:
            hint = location_suggestion_hint(item, locations, [*locked, *upstream])
            display_warn(f"find: '{item}' not in the registry, target folders, or recorded --into installs"
                         + (f" - {hint}" if hint else ""))
    return 0 if found_any else 1


def scan_crossreferences(registry: Path, skills: Sequence[Path]) -> dict[str, Any]:
    index: dict[str, list[Path]] = {}
    for skill in skills:
        index.setdefault(skill.name.casefold(), []).append(skill)
    skill_set = set(skills)
    owners: dict[Path, Path | None] = {}
    edges: dict[tuple[Path, Path], dict[str, Any]] = {}
    ambiguous: dict[tuple[Path, str], dict[str, Any]] = {}
    errors: list[dict[str, str]] = []
    files_scanned = characters_scanned = 0

    def walk_error(error: OSError) -> None:
        errors.append({"file": str(error.filename), "error": str(error)})

    for dirpath, dirnames, filenames in os.walk(registry, onerror=walk_error):
        directory = Path(dirpath)
        dirnames[:] = sorted(name for name in dirnames
                             if name not in SKIP_NAMES and not name.startswith(".")
                             and not is_link_like(directory / name))
        owner = directory if directory in skill_set else owners.get(directory.parent)
        owners[directory] = owner
        if owner is None:
            continue
        source = owner.relative_to(registry).as_posix()
        owner_name = owner.name.casefold()
        for filename in sorted(filenames):
            path = directory / filename
            if filename.startswith(".") or path.suffix.lower() not in REFERENCE_SUFFIXES or is_link_like(path):
                continue
            relative = path.relative_to(registry).as_posix()
            try:
                with path.open(encoding="utf-8-sig") as stream:
                    for line_number, line in enumerate(stream, 1):
                        characters_scanned += len(line)
                        seen: set[str] = set()
                        for match in REFERENCE_TOKEN_RE.finditer(line):
                            name = match.group().casefold()
                            if name in seen or name == owner_name:
                                continue
                            seen.add(name)
                            targets = index.get(name)
                            if not targets:
                                continue
                            start = max(0, match.start() - 80)
                            end = max(start + 240, match.end())
                            evidence = {"file": relative, "line": line_number,
                                        "text": line[start:end].strip()}
                            if len(targets) > 1:
                                key = (owner, name)
                                if key not in ambiguous:
                                    ambiguous[key] = {
                                        "source": source, "name": name,
                                        "candidates": [p.relative_to(registry).as_posix() for p in targets],
                                        "evidence": [],
                                    }
                                record = ambiguous[key]
                            else:
                                target = targets[0]
                                edge_key = (owner, target)
                                if edge_key not in edges:
                                    edges[edge_key] = {
                                        "from": owner.name, "to": target.name, "source": source,
                                        "target": target.relative_to(registry).as_posix(), "evidence": [],
                                    }
                                record = edges[edge_key]
                            record["evidence"].append(evidence)
                files_scanned += 1
            except (OSError, UnicodeError) as error:
                errors.append({"file": relative, "error": str(error)})

    for (source, target), edge in edges.items():
        edge["mutual"] = (target, source) in edges
        edge["count"] = len(edge["evidence"])
    return {
        "edges": sorted(edges.values(), key=lambda edge: (edge["source"], edge["target"])),
        "ambiguous": sorted(ambiguous.values(), key=lambda item: (item["source"], item["name"])),
        "errors": errors,
        "stats": {"skills": len(skills), "files_scanned": files_scanned,
                  "characters_scanned": characters_scanned, "edges": len(edges)},
    }


def cmd_crossreference(args: argparse.Namespace, registry: Path) -> int:
    result = scan_crossreferences(registry, walk_skills(registry, prune=False))
    result["registry"] = str(registry)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        rows = []
        for edge in result["edges"]:
            first = edge["evidence"][0]
            rows.append([edge["from"], edge["to"], str(edge["count"]),
                         "yes" if edge["mutual"] else "no", f"{first['file']}:{first['line']}"])
        display_table(["From", "To", "Mention lines", "Mutual", "First evidence"], rows,
                      title="skill crossreferences (textual mentions, not proven dependencies)", always=True)
        if _DISPLAY.verbose:
            display_table(["From", "To", "Evidence", "Text"],
                          [[edge["from"], edge["to"], f"{item['file']}:{item['line']}", item["text"]]
                           for edge in result["edges"] for item in edge["evidence"]],
                          title="reference evidence", always=True)
        display_table(["Source", "Ambiguous name", "Candidates"],
                      [[item["source"], item["name"], ", ".join(item["candidates"])]
                       for item in result["ambiguous"]], title="ambiguous references", always=True)
        display_table(["File", "Read error"],
                      [[item["file"], item["error"]] for item in result["errors"]],
                      title="incomplete scan", always=True)
        display_kv([(key.replace("_", " "), value) for key, value in result["stats"].items()],
                   title="crossreference summary", always=True)
    return 1 if result["errors"] or result["ambiguous"] else 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-r", "--registry", type=Path, default=None,
        help="registry root (default: the folder containing manager.py)",
    )
    parser.add_argument(
        "-j", "--jobs", type=int, default=None,
        help="concurrent reads for hashing and linting (default: CPU-based)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="suppress reports; warnings still print")
    parser.add_argument("-v", "--verbose", action="store_true", help="show extra detail in reports")
    parser.add_argument("-C", "--no-color", action="store_true", help="plain monochrome ASCII output, disabling Rich and ANSI colors")
    parser.add_argument("-F", "--full", action="store_true", help="disable row limits and middle-truncation on long names and paths")
    parser.add_argument("-n", "--limit", type=int, default=DEFAULT_TABLE_ROW_LIMIT, metavar="N", help=f"max rows shown per table before summarizing; 0 for unlimited (default: {DEFAULT_TABLE_ROW_LIMIT})")


def add_deploy_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("-f", "--force", action="store_true", help="replace real paths or modified copies")
    parser.add_argument("-d", "--dry-run", action="store_true", help="show what would happen, change nothing")


def add_mode_flag(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-M", "--mode", choices=["symlink", "copy"], default="symlink",
        help="legacy alias: 'copy' is the same as --copy (default: symlink)",
    )


def add_hidden_alias(parser: argparse.ArgumentParser, *flags: str, dest: str,
                     action: str | None = None, metavar: str | None = None) -> None:
    """Register a deprecated flag that still writes to the canonical dest."""
    kwargs: dict[str, Any] = {"dest": dest, "default": argparse.SUPPRESS,
                              "help": argparse.SUPPRESS}
    if action:
        kwargs["action"] = action
    if metavar:
        kwargs["metavar"] = metavar
    parser.add_argument(*flags, **kwargs)


def _style_argparse_line(line: str, *, in_examples: bool = False) -> Any:
    """Style a single argparse help line for Rich or ANSI output."""
    stripped = line.strip()
    is_header = (
        not line.startswith(" ")
        and stripped.endswith(":")
        and stripped[:-1].replace(" ", "").isalpha()
    )
    if _rich_on():
        if line.startswith("usage:"):
            t = Text()
            t.append("usage:", style=THEME["header"][0])
            t.append(line[6:], style=THEME["subtitle"][0])
            return t
        if is_header:
            return Text(line, style=THEME["header"][0])
        if in_examples and stripped:
            return Text(line, style=THEME["subtitle"][0])
        m = re.match(r"^(\s{2,})(-[^\s,]+(?:,\s*--[^\s]+)?(?:\s+[A-Z0-9_<>\[\]|.]+)?)(.*)$", line)
        if m:
            t = Text()
            t.append(m.group(1))
            t.append(m.group(2), style=THEME["accent"][0])
            t.append(m.group(3))
            return t
        m_cmd = re.match(r"^(\s{4})([a-z][a-z0-9_-]*)(\s{2,}.*)$", line)
        if m_cmd:
            t = Text()
            t.append(m_cmd.group(1))
            t.append(m_cmd.group(2), style=THEME["accent"][0])
            t.append(m_cmd.group(3))
            return t
        return Text(line)

    if line.startswith("usage:"):
        return _ansi("usage:", "header") + _ansi(line[6:], "subtitle")
    if is_header:
        return _ansi(line, "header")
    if in_examples and stripped:
        return _ansi(line, "subtitle")
    m = re.match(r"^(\s{2,})(-[^\s,]+(?:,\s*--[^\s]+)?(?:\s+[A-Z0-9_<>\[\]|.]+)?)(.*)$", line)
    if m:
        return f"{m.group(1)}{_ansi(m.group(2), 'accent')}{m.group(3)}"
    m_cmd = re.match(r"^(\s{4})([a-z][a-z0-9_-]*)(\s{2,}.*)$", line)
    if m_cmd:
        return f"{m_cmd.group(1)}{_ansi(m_cmd.group(2), 'accent')}{m_cmd.group(3)}"
    return line


def _render_argparse_help(help_text: str, *, stderr: bool = False) -> None:
    """Render argparse help or usage text using Rich when available, else ANSI."""
    in_examples = False
    con = _console(stderr=stderr) if _rich_on() else None
    stream = sys.stderr if stderr else sys.stdout
    for line in help_text.splitlines():
        if not line.startswith(" ") and line.strip().lower() == "examples:":
            in_examples = True
        elif not line.startswith(" ") and line.strip().endswith(":"):
            in_examples = False
        styled = _style_argparse_line(line, in_examples=in_examples)
        if con is not None:
            con.print(styled, highlight=False)
        else:
            print(styled, file=stream)


class _StyledArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that renders help, usage, and errors via Rich or ANSI."""

    def print_usage(self, file: Any = None) -> None:
        _render_argparse_help(self.format_usage(), stderr=(file is sys.stderr))

    def print_help(self, file: Any = None) -> None:
        _render_argparse_help(self.format_help(), stderr=(file is sys.stderr))

    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        display_error(f"{self.prog}: error: {message}")
        self.exit(2)


class _HelpFormatter(argparse.RawDescriptionHelpFormatter, argparse.ArgumentDefaultsHelpFormatter):
    """Raw description/epilog formatting plus '(default: …)' on options.

    Meaningless defaults (False, None, empty string, SUPPRESS) are left out so
    store_true flags don't all shout '(default: False)'.
    """

    def _get_help_string(self, action: argparse.Action) -> str | None:
        if action.help and "(default" in action.help:
            return action.help
        if action.default in (argparse.SUPPRESS, None, False, ""):
            return action.help
        return super()._get_help_string(action)


def _examples(*lines: str) -> str:
    """Build an 'examples:' epilog block for a subcommand."""
    return "examples:\n" + "\n".join(f"  python manager.py {line}" for line in lines)


def build_parser() -> argparse.ArgumentParser:
    parser = _StyledArgumentParser(
        prog="manager.py",
        description="Deploy skills and agent instructions, lint and classify skills, locate installs, and discover crossreferences.",
        formatter_class=_HelpFormatter,
        epilog=(
            "examples:\n"
            "  python manager.py skill avatar\n"
            "  python manager.py avatar mine --targets opencode,gemini\n"
            "  python manager.py skill --all --lock\n"
            "  python manager.py skill avatar --into ./my-project --copy\n"
            "  python manager.py skill --refresh\n"
            "  python manager.py instructions --targets claude,opencode\n"
            "  python manager.py targets --register claude --skills-dir ~/.claude/skills\n"
            "  python manager.py targets --alias agv gemini   # short name usable in --targets/claim\n"
            "  python manager.py lint --strict\n"
            "  python manager.py lint --readme\n"
            "  python manager.py report --sort files --reverse\n"
            "  python manager.py report techstack --json\n"
            "  python manager.py find techstack\n"
            "  python manager.py find pages revoke --quiet\n"
            "  python manager.py crossreference\n"
            "  python manager.py crossreference --json\n"
            "  python manager.py remote --add https://github.com/acme/skills -p skills/\n"
            "  python manager.py skill --remote https://github.com/acme/skills foo bar\n"
            "  python manager.py remote --update\n"
            "  python manager.py upstream --link foo --remote https://github.com/acme/skills\n"
            "  python manager.py upstream --update\n"
            "  python manager.py lint --remote\n"
            "  python manager.py interactive\n"
            "  python manager.py interactive --into ./my-project --copy\n"
            "  python manager.py viber --into ./my-project --copy\n"
        ),
    )
    parser.add_argument(
        "-V", "--version", action="version", version=f"%(prog)s {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", metavar="{skill,instructions,targets,claim,remote,upstream,interactive,lint,viber,report,find,crossreference}")

    skill = subparsers.add_parser(
        "skill",
        help="link, copy, refresh, or remove skills (default command)",
        description="Link or copy named skills into global target folders or a project folder; "
                    "--remove uninstalls them from wherever they are deployed "
                    "(symlinks, junctions, tracked hard copies).",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "skill avatar",
            "avatar mine --targets opencode,gemini    # 'skill' may be omitted (default command)",
            "skill --all --lock",
            "skill avatar --into ./my-project --copy",
            "skill --refresh",
            "skill --remove avatar",
            "skill --remote https://github.com/acme/skills foo bar",
            "skill --list",
        ),
    )
    add_common(skill)
    add_deploy_flags(skill)
    add_mode_flag(skill)
    skill.add_argument("skills", nargs="*", help="skill name(s) or a path to a skill directory")
    skill.add_argument("-a", "--all", action="store_true", help="every skill in the registry")
    skill.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(skill, "-A", "--agents", dest="targets")
    skill.add_argument("-l", "--lock", action="store_true", help="record installs in the manager database")
    skill.add_argument("-R", "--refresh", action="store_true", help="repair existing and locked entries")
    skill.add_argument("-U", "--remove", action="store_true",
                       help="uninstall named skills from target folders (or --into): links and "
                            "junctions are removed without touching sources, tracked hard copies "
                            "are removed (backed up first); unmanaged directories need --force; "
                            "registry sources are always protected")
    skill.add_argument("-i", "--into", default=None, help="project folder to install into instead of target folders")
    skill.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                       help="copy instead of link and track sync")
    add_hidden_alias(skill, "--hard-copy", dest="hard_copy", action="store_true")
    skill.add_argument("-B", "--no-backup", action="store_true", help="skip the backup before --refresh or --remove of hard copies")
    skill.add_argument("-L", "--list", action="store_true", help="list registry skills and exit")
    skill.add_argument("-x", "--remote", metavar="URL", default=None,
                       help="take the named skills from a remote git repo instead of the "
                            "registry: registers the URL if new, fetches it, deploys from the "
                            "cache (links point into the cache; keep fresh with `remote --update`)")

    viber = subparsers.add_parser(
        "viber",
        help="install every skill the Viber lifecycle uses, in one shot",
        description=(
            "Link or copy the whole Viber skill set (listed in Groups/Viber/viber.json) into global "
            "target folders or a project folder. Same flags and behaviour as `skill`; the skill list "
            "comes from the manifest instead of the command line."
        ),
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "viber",
            "viber --into ./my-project --copy",
            "viber -T claude,gemini",
            "viber --list",
        ),
    )
    add_common(viber)
    add_deploy_flags(viber)
    add_mode_flag(viber)
    viber.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(viber, "-A", "--agents", dest="targets")
    viber.add_argument("-l", "--lock", action="store_true", help="record installs in the manager database")
    viber.add_argument("-i", "--into", default=None, help="project folder to install into instead of target folders")
    viber.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                       help="copy instead of link and track sync")
    add_hidden_alias(viber, "--hard-copy", dest="hard_copy", action="store_true")
    viber.add_argument("-L", "--list", action="store_true", help="list the viber skills and where they resolve, then exit")
    viber.set_defaults(skills=[], all=False, refresh=False, no_backup=False, remove=False, remote=None)

    instructions = subparsers.add_parser(
        "instructions",
        help="deploy AGENTS.md into target instruction files",
        description=f"Link or copy the registry's {AGENT_SOURCE.as_posix()} into each selected target's global instruction file.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "instructions --targets claude,opencode",
            "instructions --copy",
        ),
    )
    add_common(instructions)
    add_deploy_flags(instructions)
    add_mode_flag(instructions)
    instructions.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(instructions, "-A", "--agents", dest="targets")
    instructions.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                              help="copy instead of link and track sync")
    add_hidden_alias(instructions, "--hard-copy", dest="hard_copy", action="store_true")

    targets = subparsers.add_parser(
        "targets",
        help="manage the targets table: where each code agent's skills and instructions live",
        description="Code-agent locations are read from the targets table, seeded once from the "
                    "built-in defaults (qoder, junie, gemini, opencode, claude). --register adds or "
                    "updates a row; --unregister removes it without touching deployments on disk. "
                    "Every --targets use in skill/viber/instructions reads this table.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "targets",
            "targets --register foo --skills-dir ~/.foo/skills --instructions ~/.foo/AGENTS.md",
            "targets --unregister foo",
            "targets --alias agv gemini",
            "targets --unalias agv",
            "targets --inventory",
            "targets -J",
        ),
    )
    add_common(targets)
    targets.add_argument("-s", "--register", metavar="NAME", default=None,
                         help="register a new target or update this one")
    add_hidden_alias(targets, "--set", dest="register", metavar="NAME")
    targets.add_argument("-d", "--skills-dir", default=None, metavar="PATH",
                         help="skills folder for --register (relative paths resolve against the current folder)")
    add_hidden_alias(targets, "--skill-dir", dest="skills_dir", metavar="PATH")
    targets.add_argument("-m", "--instructions", action="append", default=None, metavar="PATH",
                         help="instruction file for --register, repeatable; omit to keep existing ones on update")
    add_hidden_alias(targets, "--md-path", dest="instructions", action="append", metavar="PATH")
    targets.add_argument("-x", "--unregister", metavar="NAME", default=None,
                         help="unregister this target; a seeded default stays removed (tombstone row)")
    add_hidden_alias(targets, "--remove", dest="unregister", metavar="NAME")
    targets.add_argument("--alias", nargs=2, metavar=("ALIAS", "TARGET"), default=None,
                         help="point ALIAS at an existing target; usable anywhere a target "
                              "name is accepted (--targets, claim). The alias must not "
                              "already be a target name, another alias, a built-in alias "
                              "or a command name")
    targets.add_argument("--unalias", metavar="ALIAS", default=None,
                         help="remove a user-defined alias")
    targets.add_argument("-f", "--force", action="store_true",
                         help="replace differing existing values or share a skills dir despite the conflict")
    add_hidden_alias(targets, "-O", "--override", dest="force", action="store_true")
    targets.add_argument("-L", "--list", action="store_true",
                         help="show the table explicitly (also the default with no action flag)")
    targets.add_argument("-I", "--inventory", action="store_true",
                         help="list the skills installed in each target folder (name, kind, resolved source)")
    targets.add_argument("-J", "--json", action="store_true", help="print the table as JSON")

    claim = subparsers.add_parser(
        "claim",
        help="claim one target's skill set into another: claim X into Y",
        description="Make Y end with X's skill set. Default mode is OVERRIDE: shared "
                    "names are replaced (unmanaged folders replaced are backed up first), "
                    "missing are added, and Y's extras are removed when manager-owned "
                    "(unmanaged extras are protected unless --force). --append adds only "
                    "what Y lacks, deduped by name, and never touches existing entries. "
                    "X and Y are target names from the targets table or direct folder paths. "
                    "Deployment kind follows the source entry: links link, copies copy.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "claim claude ./skills-backup",
            "claim claude ./skills-backup --append",
            "claim claude ./skills-backup -d",
        ),
    )
    add_common(claim)
    claim.add_argument("from_agent", metavar="FROM", help="source target name or skills folder")
    claim.add_argument("into_agent", metavar="TO", help="destination target name or skills folder")
    claim.add_argument("-a", "--append", action="store_true",
                       help="only add what the destination lacks; existing entries are kept untouched")
    claim.add_argument("-f", "--force", action="store_true",
                       help="override mode also removes UNMANAGED extra folders (backed up first)")
    claim.add_argument("-d", "--dry-run", action="store_true",
                       help="show what would happen, change nothing")
    claim.add_argument("-B", "--no-backup", action="store_true",
                       help="skip the automatic backup zips before replacing/removing real folders")

    remote = subparsers.add_parser(
        "remote",
        help="register and refresh git-backed remote skill sources",
        description="Remotes are git repositories outside this registry whose skills you can "
                    "install with `skill --remote URL`. Manager clones them shallow into its "
                    "cache (next to the database) and owns those copies entirely: a refresh "
                    "re-fetches and hard-resets; --remove deletes the cache with it. --add "
                    "registers + fetches once; --update refreshes one, several or all; with no "
                    "action flag this lists the remotes table and fetched skill counts.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "remote",
            "remote --add https://github.com/acme/skills -p skills/ -N acme -b main",
            "remote --update",
            "remote --update acme",
            "remote --remove acme",
            "remote -J",
        ),
    )
    add_common(remote)
    remote.add_argument("-L", "--list", action="store_true",
                        help="show the remotes table explicitly (default with no action flag)")
    remote.add_argument("-a", "--add", metavar="URL", default=None,
                        help="register a remote git URL (https://, ssh://, git@host:path or a "
                             "local repo path for tests) and fetch it once")
    remote.add_argument("-N", "--name", default=None,
                        help="name for --add (default: derived from the URL/repo or --path slug)")
    remote.add_argument("-p", "--path", default="", metavar="SUBPATH",
                        help="path inside the repo holding the skill(s), e.g. skills/")
    remote.add_argument("-b", "--ref", default="",
                        help="branch or tag to track instead of the repo's default")
    remote.add_argument("-f", "--force", action="store_true",
                        help="--add: re-point an existing name at a different URL")
    remote.add_argument("-u", "--update", action="store_true",
                        help="re-fetch; named remotes follow, all remotes without")
    remote.add_argument("-x", "--remove", metavar="NAME", default=None,
                        help="unregister a remote and delete its manager-owned cache; target "
                             "links left pointing into it are reported, not silently removed")
    remote.add_argument("names", nargs="*", help="remote name(s) for --update")
    remote.add_argument("-J", "--json", action="store_true", help="list mode: JSON instead of a table")

    upstream = subparsers.add_parser(
        "upstream",
        help="record which git repo a local skill came from, then check or pull its updates",
        description="Attach provenance to a skill that is already on disk: `--link NAME "
                    "--remote URL` records the repo (and the skill folder inside it) and stores "
                    "content fingerprints, so later `--status` can say whether the creator "
                    "changed it and `--update` can pull those changes into the local copy. "
                    "Repos are cloned by the same cache as `remote`; URLs accept https://, "
                    "ssh://, git@host:path or a local repo path. With no action flag, prints "
                    "the link table (same as --status).",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "upstream",
            "upstream --link avatar --remote https://github.com/acme/skills --path skills",
            "upstream --link avatar --remote https://github.com/acme/skills "
            "--into ~/.claude/skills/avatar",
            "upstream --status",
            "upstream --status avatar --offline",
            "upstream --update avatar",
            "upstream --update --all",
            "upstream --unlink avatar",
        ),
    )
    add_common(upstream)
    upstream.add_argument("skills", nargs="*", help="skill name(s) for --status/--update")
    upstream.add_argument("-l", "--link", metavar="NAME", default=None,
                          help="attach upstream provenance to this local skill")
    upstream.add_argument("-x", "--remote", metavar="URL", default=None,
                          help="git repo URL the linked skill came from (https://, ssh://, "
                               "git@host:path or a local repo path)")
    upstream.add_argument("-p", "--path", default="", metavar="SUBPATH",
                          help="--link: folder inside the repo holding the skill(s), e.g. skills/")
    upstream.add_argument("-b", "--ref", default="",
                          help="--link: branch or tag to track instead of the default")
    upstream.add_argument("-N", "--name", default=None,
                          help="--link: remote cache name (default: derived from the URL/--path)")
    upstream.add_argument("-i", "--into", default=None, metavar="PATH",
                          help="--link: the skill folder or its parent, when discovery would "
                               "pick a different copy")
    upstream.add_argument("-s", "--status", action="store_true",
                          help="check linked skills against their repos and local copies "
                               "(the default action)")
    upstream.add_argument("-o", "--offline", action="store_true",
                          help="--status: use the recorded state without fetching the remotes")
    upstream.add_argument("-u", "--update", action="store_true",
                          help="pull upstream changes into the recorded local copies; named "
                               "skills follow, every linked skill without")
    upstream.add_argument("-a", "--all", action="store_true",
                          help="--update every linked skill")
    upstream.add_argument("-U", "--unlink", metavar="NAME", default=None,
                          help="forget a skill's provenance (files on disk are not touched)")
    upstream.add_argument("-f", "--force", action="store_true",
                          help="overwrite a locally modified copy, update a registry source, "
                               "or re-point a conflicting remote")
    upstream.add_argument("-B", "--no-backup", action="store_true",
                          help="skip the automatic backup zip before overwriting a copy")
    upstream.add_argument("-d", "--dry-run", action="store_true",
                          help="--update: show what would change without writing")
    upstream.add_argument("-J", "--json", action="store_true", help="emit JSON instead of a table")

    interactive = subparsers.add_parser(
        "interactive",
        help="arrow-key checklist: pick which skills stay installed, confirm with [y/N]",
        description="Multi-select over every registry skill, pre-checked from what the target "
                    "folders currently hold. Space toggles, typing filters the list, ctrl-a "
                    "selects everything, ctrl-i inverts, enter plans: newly checked get "
                    "installed, unchecked-but-installed get uninstalled, everything else is "
                    "left alone. A plan table follows and NOTHING changes until you confirm "
                    "'Apply changes?'. --no-tui (or a piped terminal) falls back to a numbered "
                    "prompt. Uses questionary when it is installed for the coloured picker. "
                    "Skills installed that are not in the registry (hand-made, remote-only) "
                    "are never touched.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "interactive",
            "interactive --into ./my-project --copy",
            "interactive --no-tui",
        ),
    )
    add_common(interactive)
    add_deploy_flags(interactive)
    add_mode_flag(interactive)
    interactive.add_argument("-T", "--targets", default="all", help="comma-separated targets or 'all'")
    add_hidden_alias(interactive, "-A", "--agents", dest="targets")
    interactive.add_argument("-i", "--into", default=None,
                             help="project folder to reconcile instead of target folders")
    interactive.add_argument("-c", "--copy", dest="hard_copy", action="store_true",
                             help="installs copy instead of linking")
    add_hidden_alias(interactive, "--hard-copy", dest="hard_copy", action="store_true")
    interactive.add_argument("-l", "--lock", action="store_true",
                             help="record installs in the manager database")
    interactive.add_argument("-B", "--no-backup", action="store_true",
                             help="skip the backup zips before uninstalling hard copies")
    interactive.add_argument("-N", "--no-tui", action="store_true",
                             help="numbered prompt instead of the arrow-key checklist")

    lint = subparsers.add_parser(
        "lint",
        help="validate skill metadata, state/derived, orphan files, absolute paths, and installation synchronization",
        description="Check all independent SKILL.md metadata, classify Skill / Meta-Skill / "
                    "Battery-Skill, flag mixed independent/internal composition, flag battery "
                    "modules missing method.md or root routing, validate lifecycle `state` and "
                    "derived-skill provenance, flag files no document in their "
                    "skill references (owned by their direct module or child skill), flag "
                    "machine-specific absolute paths in skill documents, and audit installs. "
                    "Support folders and internal modules are not independently linted skills.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "lint",
            "lint --strict --readme",
            "lint --remote",
            "lint -i ./my-project",
            "lint -N",
        ),
    )
    add_common(lint)
    lint.add_argument(
        "-i", "--into", action="append", default=None, metavar="PATH",
        help="extra project folder to scan (repeatable)",
    )
    lint.add_argument(
        "-m", "--max-description", type=int, default=DEFAULT_DESCRIPTION_LIMIT,
        help=f"description character limit (default: {DEFAULT_DESCRIPTION_LIMIT})",
    )
    lint.add_argument(
        "-S", "--strict", action="store_true",
        help="exit 1 on metadata, composition, state/derived, orphan-file, absolute-path, version, sync or README findings",
    )
    lint.add_argument(
        "-R", "--readme", action="store_true",
        help="also check README.md against the registry: counts, entries, categories, "
             "descriptions, usage, nesting, archive list and links",
    )
    lint.add_argument(
        "-N", "--no-version", action="store_true",
        help="skip skill version tracking (missing-version and unbumped-change warnings)",
    )
    lint.add_argument(
        "-x", "--remote", action="store_true",
        help="also lint the skills inside every fetched remote checkout",
    )

    report = subparsers.add_parser(
        "report",
        help="report skill types, parents, file counts, description lengths, versions and git state",
        description="Report every independent skill, including meta children. Meta-Skill has "
                    "nested SKILL.md entrypoints; Battery-Skill has Markdown-backed internal "
                    "module folders without their own SKILL.md; Skill has neither. Standard "
                    "support folders (references, assets, scripts, etc.) do not make a battery. "
                    "Mixed composition is flagged. Per-row file counts include descendants; "
                    "the summary counts unique files. Sortable; optional JSON output.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "report",
            "report --sort files --reverse",
            "report techstack -J",
            "report --remote",
        ),
    )
    add_common(report)
    report.add_argument("skills", nargs="*", help="optional skill names to filter the report")
    report.add_argument(
        "-s", "--sort", choices=["name", "type", "files", "desc", "version"], default="name",
        help="sort column (default: name)",
    )
    report.add_argument("-R", "--reverse", action="store_true", help="sort descending")
    report.add_argument("-J", "--json", action="store_true", help="emit JSON instead of a table")
    report.add_argument("-x", "--remote", action="store_true",
                        help="also report skills from every fetched remote checkout "
                             "(paths prefixed remote:<name>/)")

    find = subparsers.add_parser(
        "find",
        help="locate a skill in the registry, target folders, or recorded --into installs",
        description="Find skills, groups, internal modules and archived skills in this "
                    "registry, global target folders and recorded --into installs, with "
                    "structural skill types. Names ignore case and separator style and "
                    "accept a registry path tail; a miss prints the closest names. Lock "
                    "records are shown separately, not as live skills. Exit 0 when any "
                    "name or path resolves, 1 when none does. No skill files are changed; "
                    "stale --into records are pruned from the database.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "find techstack",
            "find pages revoke --quiet",
            "find typo --remote",
        ),
    )
    add_common(find)
    find.add_argument(
        "skills", nargs="+",
        help="skill/module/group name(s), or directory path(s) to classify",
    )
    find.add_argument("-x", "--remote", action="store_true",
                      help="also search fetched remote checkouts")

    crossreference = subparsers.add_parser(
        "crossreference",
        help="discover directed mentions among all registry skills with file/line evidence",
        description="Compare every active registry skill; takes no skill names. Scan "
                    ".md/.mdx/.txt/.rst documents once using a skill-name hash index. "
                    "Matches whole name tokens, case-insensitively, including slash commands "
                    "and Markdown links. Shows mentions, not proven dependencies. Meta "
                    "children own their files; battery modules belong to their parent. "
                    "Archives, resources outside skills, hidden files and links are skipped. "
                    "No database writes. Exit 1 on ambiguous targets or unreadable content; "
                    "otherwise 0, including an empty graph.",
        formatter_class=_HelpFormatter,
        epilog=_examples(
            "crossreference",
            "crossreference -J",
        ),
    )
    add_common(crossreference)
    crossreference.add_argument("-J", "--json", action="store_true", help="emit all evidence and scan statistics as JSON")

    return parser


VALUE_FLAGS = {
    "-r", "--registry", "-j", "--jobs", "-T", "--targets", "-A", "--agents",
    "-i", "--into", "-m", "--max-description", "--limit", "-n", "-s", "-b",
}


def split_command(argv: Sequence[str]) -> tuple[str, list[str], bool]:
    """Return (command, remaining argv, implicit_default)."""
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in COMMANDS:
            return token, list(argv[:index]) + list(argv[index + 1:]), False
        if token in VALUE_FLAGS:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        break
    return "skill", list(argv), True


def invoked_flags(argv: Sequence[str]) -> set[str]:
    return {token.split("=", 1)[0] for token in argv if token.startswith("-")}


def skill_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.all:
        labels.append("-a/--all")
    if args.targets != "all":
        labels.append("-T/--targets")
    if args.lock:
        labels.append("-l/--lock")
    if args.refresh:
        labels.append("-R/--refresh")
    if args.into:
        labels.append("-i/--into")
    if args.hard_copy:
        labels.append("-c/--copy")
    if args.mode != "symlink":
        labels.append("-M/--mode")
    if args.no_backup:
        labels.append("-B/--no-backup")
    if args.list:
        labels.append("-L/--list")
    if args.remote:
        labels.append("-x/--remote")
    if args.force:
        labels.append("-f/--force")
    if args.dry_run:
        labels.append("-d/--dry-run")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels


def skill_settings(args: argparse.Namespace, registry: Path) -> list[tuple[str, str]]:
    if args.refresh:
        action = "refresh"
    elif args.list:
        action = "list"
    elif args.all:
        action = "all registry skills"
    else:
        action = format_list_compact(args.skills) if args.skills else "none"
    destination = f"into {args.into}" if args.into else f"global targets ({args.targets})"
    mode = "copy" if (args.hard_copy or args.mode == "copy") else "symlink"
    rows = [
        ("Registry", str(registry)),
        ("Destination", destination),
        ("Mode", mode),
        ("Skills", action),
    ]
    if getattr(args, "remote", None):
        rows.insert(1, ("Remote", args.remote))
    return rows


def lint_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.into:
        labels.append("-i/--into")
    if args.max_description != DEFAULT_DESCRIPTION_LIMIT:
        labels.append("-m/--max-description")
    if args.strict:
        labels.append("-S/--strict")
    if args.readme:
        labels.append("--readme")
    if args.no_version:
        labels.append("--no-version")
    if args.remote:
        labels.append("-x/--remote")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels


def report_flag_labels(args: argparse.Namespace) -> list[str]:
    labels: list[str] = []
    if args.skills:
        labels.append("skills filter")
    if args.sort != "name":
        labels.append("--sort")
    if args.reverse:
        labels.append("--reverse")
    if args.json:
        labels.append("--json")
    if args.remote:
        labels.append("-x/--remote")
    if args.quiet:
        labels.append("-q/--quiet")
    if args.verbose:
        labels.append("-v/--verbose")
    if args.no_color:
        labels.append("-C/--no-color")
    return labels


def parse_cli_args(parser: argparse.ArgumentParser, argv: list[str]) -> argparse.Namespace:
    """Parse CLI arguments with helpful diagnostic hints for common shell mistakes."""
    try:
        return parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code != 0:
            try:
                parsed, unknown = parser.parse_known_args(argv)
                hints: list[str] = []
                # Check for unquoted paths with spaces (e.g. --into or -i)
                into_val = getattr(parsed, "into", None)
                if into_val and isinstance(into_val, str) and unknown:
                    candidate = into_val
                    for tok in unknown:
                        candidate += " " + tok
                        if Path(candidate).expanduser().exists():
                            hints.append(
                                f"path argument '{into_val}' contains unquoted spaces and was split by your shell.\n"
                                f"  Wrap the target path in quotes: --into \"{candidate}\""
                            )
                            break
                if any(tok == "manager.py" or tok.endswith("manager.py") for tok in unknown):
                    hints.append("manager.py appeared inside the arguments, likely due to a duplicate pasted command.")
                if hints:
                    sys.stderr.write("\n[hint] " + "\n[hint] ".join(hints) + "\n\n")
            except Exception:
                pass
        raise


def main(argv: Sequence[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    raw = list(sys.argv[1:] if argv is None else argv)
    configure_display(quiet=False, color="--no-color" not in raw, verbose=False)
    parser = build_parser()
    if not raw or raw[0] in {"-h", "--help"}:
        parser.print_help()
        return 0
    if raw[0] in {"-V", "--version"}:
        ver = f"manager.py {__version__}"
        if _rich_on():
            _console().print(_rich_text(ver, "accent"))
        else:
            print(_ansi(ver, "accent"))
        return 0

    command, rest, implicit = split_command(raw)
    command = COMMAND_ALIASES.get(command, command)
    try:
        args = parse_cli_args(parser, [command] + rest)
    except SystemExit as exc:
        return int(exc.code or 0)

    is_json = bool(getattr(args, "json", False))
    configure_display(
        quiet=args.quiet or is_json,
        color=not args.no_color and not os.environ.get("NO_COLOR") and not is_json,
        verbose=args.verbose,
        full=args.full,
        max_rows=args.limit,
    )
    registry = (args.registry or REGISTRY).expanduser().resolve()
    jobs = args.jobs if args.jobs is not None else min(32, (os.cpu_count() or 4) * 4)

    try:
        if not registry.is_dir():
            raise ManagerError(f"registry not found: {registry}")
        if jobs < 1:
            raise ManagerError("--jobs must be 1 or greater")

        invoked = invoked_flags(rest)

        # --list is a fast registry read; do not run the sync audit first.
        if command == "targets":
            return cmd_targets(args)
        if command == "claim":
            return cmd_claim(args, registry)
        if command == "remote":
            return cmd_remote(args)
        if command == "upstream":
            return cmd_upstream(args, registry)
        if command == "interactive":
            return cmd_interactive(args, registry, jobs, invoked)
        if command == "skill" and args.list:
            return cmd_skill(args, registry, jobs, invoked)
        if command == "viber" and args.list:
            return cmd_viber(args, registry, jobs, invoked)

        if command in {"skill", "viber"}:
            settings = skill_settings(args, registry)
            if command == "viber":
                settings[-1] = ("Skills", f"viber set ({VIBER_MANIFEST.as_posix()})")
            display_command_report(
                command,
                settings=settings,
                flags=skill_flag_labels(args),
                implicit=implicit,
            )
        elif command == "instructions":
            display_command_report(
                "instructions",
                settings=[
                    ("Registry", str(registry)),
                    ("Targets", args.targets),
                    ("Source", str(registry / AGENT_SOURCE)),
                    ("Mode", "copy" if (args.hard_copy or args.mode == "copy") else "symlink"),
                ],
                flags=[
                    label for label, active in [
                        ("-T/--targets", args.targets != "all"),
                        ("-c/--copy", args.hard_copy),
                        ("-M/--mode", args.mode != "symlink"),
                        ("-f/--force", args.force),
                        ("-d/--dry-run", args.dry_run),
                        ("-q/--quiet", args.quiet),
                        ("-v/--verbose", args.verbose),
                        ("-C/--no-color", args.no_color),
                    ] if active
                ],
                implicit=implicit,
            )
        elif command == "report":
            display_command_report(
                "report",
                settings=[
                    ("Registry", str(registry)),
                    ("Skills", ", ".join(args.skills) if args.skills else "all registry skills"),
                    ("Sort", f"{args.sort}{' (desc)' if args.reverse else ' (asc)'}"),
                ],
                flags=report_flag_labels(args),
                implicit=implicit,
            )
            return cmd_report(args, registry, jobs)
        elif command == "find":
            display_command_report(
                "find",
                settings=[
                    ("Registry", str(registry)),
                    ("Skills", ", ".join(args.skills)),
                ],
                flags=[
                    label for label, active in [
                        ("-x/--remote", args.remote),
                        ("-q/--quiet", args.quiet),
                        ("-v/--verbose", args.verbose),
                        ("-C/--no-color", args.no_color),
                    ] if active
                ],
                implicit=implicit,
            )
            return cmd_find(args, registry, jobs)
        elif command == "crossreference":
            return cmd_crossreference(args, registry)
        else:
            display_command_report(
                "lint",
                settings=[
                    ("Registry", str(registry)),
                    ("Extra roots", ", ".join(args.into) if args.into else "none"),
                    ("Description limit", f"{args.max_description} characters"),
                ],
                flags=lint_flag_labels(args),
                implicit=implicit,
            )

        issues = audit_all(registry, agent_names(), jobs)
        display_sync_banner(issues)

        if command == "skill":
            return cmd_skill(args, registry, jobs, invoked)
        if command == "viber":
            return cmd_viber(args, registry, jobs, invoked)
        if command == "instructions":
            return cmd_instructions(args, registry)
        return cmd_lint(args, registry, jobs, issues)
    except ManagerError as exc:
        display_error(str(exc))
        return 1
    except KeyboardInterrupt:
        display_error("interrupted")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())




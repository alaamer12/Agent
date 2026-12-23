"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from pathlib import Path
import re

__version__ = "2.19.0"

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
    "last-updated",
    "name", "name-mismatch", "duplicate-name", "folder-name",
    "description", "description-multiline", "description-markup", "description-length",
    "skill-length", "argument-hint", "orphan-file", "absolute-path",
    "single-language", "package-manager", "portable-scripts",
}
# `npm`/`npx` are banned *commands* in this registry: package work goes through
# bun/bunx. The match is deliberately narrow so legitimate mentions survive:
# `npx` is always a command runner, while `npm` only counts when followed by a
# real subcommand — that keeps `cdn.jsdelivr.net/npm/...` URLs, `"npm"` icon
# names, `npm registry`/`npm packages` prose and `npm_config` identifiers out.
NPM_SUBCOMMANDS = (
    "access", "add", "adduser", "a", "audit", "bugs", "cache", "ci", "clean",
    "completion", "config", "create", "dedupe", "deprecate", "diff", "dist-tag",
    "docs", "doctor", "edit", "exec", "explain", "explore", "find", "fund",
    "get", "hash", "help", "h", "home", "i", "info", "init", "install", "issues",
    "la", "link", "list", "ll", "ln", "login", "logout", "ls", "org", "outdated",
    "owner", "pack", "ping", "pkg", "prefix", "profile", "prune", "publish",
    "query", "rb", "rebuild", "repo", "restart", "root", "run", "run-script",
    "s", "sbom", "search", "set", "shrinkwrap", "star", "stars", "start", "stop",
    "t", "team", "test", "token", "u", "un", "uninstall", "unlink", "unpublish",
    "unstar", "up", "update", "upgrade", "version", "view", "whoami", "x",
    "workspace", "workspaces", "y",
)
PACKAGE_MANAGER_RE = re.compile(
    r"\bnpx(?=\s+[@\w./])|\bnpm(?=\s+(?:" + "|".join(NPM_SUBCOMMANDS) + r")\b)",
    re.IGNORECASE,
)
# POSIX shell scripts only run on Unix-likes; skills must ship portable
# scripts (Python/JavaScript) instead. `.ps1`/`.bat`/`.cmd` are the Windows
# mirror of the same problem and are banned for the same reason.
SHELL_SCRIPT_SUFFIXES = {".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat", ".cmd"}
SKILL_FOLDER_NAME_RE = re.compile(r"[a-z]+(-[a-z]+)*")
GROUP_FOLDER_NAME_RE = re.compile(r"[A-Z][a-z]+")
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
                      "research", "docs", "tests", "evals", "fixtures", "data", "resources", "legacy",
                      "modes"}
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

REGISTRY = Path(__file__).resolve().parents[2]
COMMAND_ALIASES = {"agent": "instructions", "agents": "targets", "collections": "collection"}
COMMANDS = {"skill", "instructions", "agent", "targets", "agents", "claim", "remote",
            "upstream", "interactive", "lint", "viber", "report", "find", "crossreference",
            "collection", "collections", "git", "specs", "projects"}


class ManagerError(Exception):
    """A user-facing error; main() prints it without a traceback."""




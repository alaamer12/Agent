"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from collections import Counter
from pathlib import Path
import argparse
import os
import posixpath
import re
from datetime import datetime
from urllib.parse import unquote

# ---------------------------------------------------------------------------
# lint command
# ---------------------------------------------------------------------------

from .audit import SyncIssue
from .copies import CopyRecord
from .skills import SkillStructure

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

# `state`, `derived` and `last_updated_at` are status/provenance metadata, not
# content. The version tracker strips them before hashing SKILL.md so changing a
# lifecycle state or the update date never looks like an unbumped content edit
# (see _Docs/skill-state.md and _Docs/last-updated.md).
VERSION_NEUTRAL_LINE_RE = re.compile(r"^(?:state|derived|last_updated_at)[ \t]*:.*(?:\r?\n|$)", re.M)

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

LAST_UPDATED_RE = re.compile(r"^\d{4}/\d{2}/\d{2}$")

def last_updated_problem(data: dict[str, Any]) -> str | None:
    """Validate the `last_updated_at` key: a real calendar day as YYYY/MM/DD."""
    if "last_updated_at" not in data or data["last_updated_at"] is None:
        return "missing last_updated_at (expected a day as YYYY/MM/DD)"
    value = data["last_updated_at"]
    if not isinstance(value, str) or not LAST_UPDATED_RE.fullmatch(value.strip()):
        return f"invalid last_updated_at {value!r} (expected a day as YYYY/MM/DD)"
    try:
        datetime.strptime(value.strip(), "%Y/%m/%d")
    except ValueError:
        return f"invalid last_updated_at {value!r} (not a real calendar day)"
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

def archive_state_findings(registry: Path) -> list[tuple[Path, dict[str, Any], str, str]]:
    """Metadata findings for archived skills, which normal lint deliberately skips."""
    findings: list[tuple[Path, dict[str, Any], str, str]] = []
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
            for rule, problem in (("state", state_problem(data, archived=True)),
                                  ("last-updated", last_updated_problem(data))):
                if problem:
                    findings.append((path, data, rule, problem))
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

def package_manager_findings(skill_dir: Path) -> list[tuple[str, str]]:
    """``(relative file, reason)`` for files still using npm/npx commands.

    Every text file in the skill folder is scanned — the ban covers scripts,
    references and assets, not just SKILL.md. One finding per file lists the
    offending line numbers so the report stays compact.
    """
    if not skill_dir.is_dir():
        return []
    findings: list[tuple[str, str]] = []
    for path in iter_files(skill_dir):
        if path.suffix.lower() not in ORPHAN_TEXT_SUFFIXES:
            continue
        try:
            if path.stat().st_size > ORPHAN_MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        hits: list[str] = []
        for lineno, line in enumerate(text.splitlines(), 1):
            tokens = {m.group(0).lower() for m in PACKAGE_MANAGER_RE.finditer(line)}
            if tokens:
                hits.append(f"{lineno}({'/'.join(sorted(tokens))})")
        if hits:
            shown = ", ".join(hits[:8])
            extra = f" +{len(hits) - 8} more" if len(hits) > 8 else ""
            rel = path.relative_to(skill_dir).as_posix()
            findings.append((
                rel,
                f"{rel} uses npm/npx at line(s) {shown}{extra}; "
                "use bun/bunx instead",
            ))
    return findings

def portable_script_findings(skill_dir: Path) -> list[tuple[str, str]]:
    """``(relative file, reason)`` for platform-locked script files.

    POSIX shell scripts do not run on Windows and Windows script hosts do not
    run on POSIX — a skill that ships either locks its audience to one OS.
    Portable scripts (Python, JavaScript/TypeScript run through bun) are the
    fix; the finding names the file so it can be ported or removed.
    """
    if not skill_dir.is_dir():
        return []
    findings: list[tuple[str, str]] = []
    for path in iter_files(skill_dir):
        if path.suffix.lower() not in SHELL_SCRIPT_SUFFIXES:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        findings.append((
            rel,
            f"{rel} is a platform-specific script ({path.suffix}); "
            "port it to a portable script (Python or JavaScript via bun) "
            "or remove it",
        ))
    return findings

LINT_ENV_PREFIX = "MANAGER_LINT_"
LINT_ENV_OFF_VALUES = {"0", "false", "off", "no", "disable", "disabled"}

def lint_disabled_rules() -> set[str]:
    """Rule ids disabled through per-rule env vars: MANAGER_LINT_<RULE>=0.

    The env name is the rule id uppercased with '-' -> '_', e.g. the
    `orphan-file` rule is toggled by MANAGER_LINT_ORPHAN_FILE and
    `folder-name` by MANAGER_LINT_FOLDER_NAME. A rule is off only when the
    variable is set to an explicit off value (0/false/off/no/disable/
    disabled); unset or any other value keeps the default (enabled).
    """
    disabled: set[str] = set()
    for rule in LINT_RULE_IDS:
        raw = os.environ.get(LINT_ENV_PREFIX + rule.upper().replace("-", "_"))
        if raw is not None and raw.strip().lower() in LINT_ENV_OFF_VALUES:
            disabled.add(rule)
    return disabled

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
    extra_roots = [resolve_into(value, no_aliasing=getattr(args, "no_aliasing", False),
                                registry=registry)
                   for value in (args.into or [])]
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
    disabled_rules = lint_disabled_rules()
    suppressed: Counter[str] = Counter()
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
            if rule in disabled_rules:
                suppressed[rule] += 1
                return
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
            for rel, reason in package_manager_findings(path):
                emit("package-manager", reason)
            for rel, reason in portable_script_findings(path):
                emit("portable-scripts", reason)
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
        updated_issue = last_updated_problem(data) if label == "registry" else None
        if updated_issue:
            emit("last-updated", updated_issue)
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
        if label == "registry":
            rel_parts = path.relative_to(registry).parts
            if len(rel_parts) > 2 and rel_parts[0] == "Groups":
                group = rel_parts[1]
                if not GROUP_FOLDER_NAME_RE.fullmatch(group):
                    emit("folder-name",
                         f"group folder '{group}' must be Upper case "
                         "(letters only, e.g. 'Agent', 'Audit')")
            if not SKILL_FOLDER_NAME_RE.fullmatch(path.name):
                emit("folder-name",
                     f"skill folder '{path.name}' allows lowercase english "
                     "letters and hyphens only - no digits or special characters")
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

    for archived_path, archived_data, rule, reason in archive_state_findings(registry):
        if rule in disabled_rules:
            suppressed[rule] += 1
            continue
        accept, _problems = lint_acceptances(archived_data)
        if rule in accept:
            accepted.append((archived_path.name, "registry", archived_path / "SKILL.md",
                             reason, rule, accept[rule]))
        else:
            warnings.append((archived_path.name, "registry", archived_path / "SKILL.md",
                             None, reason))

    version_warnings: list[tuple[str, str, str, str, str]] = []
    version_stats: Counter = Counter()
    if not args.no_version and "version" not in disabled_rules:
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
    if disabled_rules:
        summary.append(("Disabled lint rules",
                        ", ".join(sorted(disabled_rules))))
        summary.append(("Findings suppressed", str(sum(suppressed.values()))))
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

from .audit import iter_files, map_concurrent
from .compat import yaml
from .constants import (
    ABS_PATH_BAD_FIRST,
    ABS_PATH_DRIVE_RE,
    ABS_PATH_META,
    ABS_PATH_POSIX_RE,
    ABS_PATH_UNC_RE,
    ARCHIVE_DIR_NAMES,
    CODE_FENCE_INFO_RE,
    CODE_FENCE_LANGUAGES,
    CODE_FENCE_RE,
    DESCRIPTION_TAG_RE,
    GROUP_FOLDER_NAME_RE,
    LINT_RULE_IDS,
    ManagerError,
    ORPHAN_MAX_BYTES,
    ORPHAN_ROOT_DOCS,
    ORPHAN_TEXT_SUFFIXES,
    PACKAGE_MANAGER_RE,
    REFERENCE_SUFFIXES,
    SEMVER_RE,
    SHELL_SCRIPT_SUFFIXES,
    SINGLE_LANGUAGE_MIN_BLOCKS,
    SKILL_FOLDER_NAME_RE,
    SKILL_LENGTH_LIMIT,
    SKILL_STATES,
    SKILL_TYPES,
    SKIP_NAMES,
    SPECIALIZED_ALIASES,
    SPECIALIZED_GENERAL,
    SPECIALIZED_RE,
    SPECIALIZED_REJECTED,
)
from .copies import is_under, load_records
from .display import (
    _DISPLAY,
    display_kv,
    display_ok,
    display_table,
    display_warn,
)
from .remotes import remote_root, remotes_all
from .skill_command import resolve_into
from .skills import inspect_directory, registry_skills, walk_skills
from .targets import agent_names, agent_skill_dir
from .upstream import has_skill, is_link_like
from .versions import _norm_version, check_versions


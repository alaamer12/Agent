"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# skill collections: named, user-defined bundles deployed into project folders
# ---------------------------------------------------------------------------

COLLECTIONS_DIR = Path("_Resources") / "collections"
COLLECTION_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
COLLECTION_ACTIONS = ("create", "install", "list", "show", "remove")
COLLECTION_SUFFIXES = (".jsonc", ".json")
# keys _collection_save owns; anything else in the file is user data and is
# carried over untouched so hand-written annotations survive a rewrite
_COLLECTION_OWN_KEYS = {"name", "description", "skills", "created", "updated"}


def _strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments plus trailing commas, honouring strings.

    Just enough JSONC for hand-edited collection files: comments anywhere
    outside a quoted string are dropped before json.loads sees the text.
    Two passes - comments first, then trailing commas - so a comma followed
    by a comment and then a closer is still recognised.
    """
    # pass 1: strip comments
    out: list[str] = []
    i, n = 0, len(text)
    in_str = False
    esc = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    out.append("\n")  # keep line numbers stable for errors
                i += 1
            i = min(i + 2, n)
            continue
        out.append(ch)
        i += 1
    cleaned = "".join(out)

    # pass 2: drop trailing commas (comma whose next non-space char closes a
    # container), again honouring strings so '",}"' inside a value survives
    out = []
    i, n = 0, len(cleaned)
    in_str = False
    esc = False
    while i < n:
        ch = cleaned[i]
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == ",":
            j = i + 1
            while j < n and cleaned[j] in " \t\r\n":
                j += 1
            if j < n and cleaned[j] in "}]":
                i += 1
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _jsonc_loads(text: str, source: str) -> Any:
    try:
        return json.loads(_strip_jsonc(text))
    except json.JSONDecodeError as exc:
        raise ManagerError(
            f"{source}: invalid JSON/JSONC at line {exc.lineno}, column "
            f"{exc.colno}: {exc.msg}") from exc


_COLLECTION_HEADER = """\
// Skill collection file (JSONC - comments and trailing commas allowed).
//
//   name         unique id, lowercase [a-z0-9._-], becomes the file name
//   description  one-line summary shown by `collection list`
//   skills       registry skill names, resolved when `collection install` runs
//   created      ISO timestamp, stamped on first save
//   updated      ISO timestamp, refreshed on every save
//
// Any extra top-level keys are preserved verbatim across rewrites - use them
// for your own annotations (e.g. "ecosystem", "notes"). Files whose name
// starts with '_' are ignored by `collection list` (templates live here).
//
// Deploy with:  python manager.py collection install <name> --into <project>
"""


def _jsonc_dumps(data: dict[str, Any]) -> str:
    body = json.dumps(data, indent=2, ensure_ascii=False)
    return _COLLECTION_HEADER + body + "\n"


def _collections_root(registry: Path) -> Path:
    return registry / COLLECTIONS_DIR


def _collection_file(registry: Path, name: str) -> Path:
    """Existing file wins (.jsonc preferred); default for new saves is .jsonc."""
    root = _collections_root(registry)
    for suffix in COLLECTION_SUFFIXES:
        candidate = root / f"{name}{suffix}"
        if candidate.is_file():
            return candidate
    return root / f"{name}.jsonc"


def _read_collection_file(path: Path, label: str) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManagerError(f"cannot read {label}: {exc}") from exc
    data = _jsonc_loads(raw, str(path))
    if not isinstance(data, dict):
        raise ManagerError(f"{label} is not a JSON object")
    return data


def _check_name(name: str) -> str:
    name = (name or "").strip()
    if not COLLECTION_NAME_RE.match(name):
        raise ManagerError(
            f"invalid collection name '{name}': use lowercase letters, digits, "
            "'.', '_' or '-' (max 64 chars, starting alphanumeric)")
    return name


def _validate_collection(data: dict[str, Any], source: str) -> list[str]:
    """Schema problems in one loaded collection; empty list means valid."""
    problems: list[str] = []
    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append("'name' is missing or not a string")
    elif not COLLECTION_NAME_RE.match(name.strip()):
        problems.append(
            f"'name' '{name}' is invalid: lowercase letters, digits, '.', '_' "
            "or '-' only, max 64 chars, starting alphanumeric")
    description = data.get("description", "")
    if description is not None and not isinstance(description, str):
        problems.append("'description' must be a string")
    skills = data.get("skills")
    if not isinstance(skills, list):
        problems.append("'skills' must be a list of skill-name strings")
    else:
        if not skills:
            problems.append("'skills' is empty - a collection needs at least one skill")
        for index, skill in enumerate(skills):
            if not isinstance(skill, str) or not skill.strip():
                problems.append(f"skills[{index}] must be a non-empty string, got {skill!r}")
        counts: dict[str, int] = {}
        for s in skills:
            if isinstance(s, str) and s.strip():
                key = s.strip()
                counts[key] = counts.get(key, 0) + 1
        dupes = sorted(k for k, v in counts.items() if v > 1)
        if dupes:
            problems.append(f"duplicate skill entries: {', '.join(dupes)}")
    return problems


def collections_all(registry: Path) -> dict[str, dict[str, Any]]:
    """Every readable collection file, keyed by its declared name.

    Both .jsonc (preferred, comments allowed) and plain .json are picked up;
    files whose stem starts with '_' or '.' are skipped so templates and
    scratch files can live next to the real collections. Invalid files and
    duplicate declared names are reported, never silently merged.
    """
    out: dict[str, dict[str, Any]] = {}
    root = _collections_root(registry)
    if not root.is_dir():
        return out
    paths = sorted(p for suffix in COLLECTION_SUFFIXES
                   for p in root.glob(f"*{suffix}"))
    owners: dict[str, Path] = {}
    for path in paths:
        if path.stem.startswith(("_", ".")):
            continue
        try:
            data = _read_collection_file(path, str(path))
        except ManagerError as exc:
            display_warn(f"skipping {path}: {exc}")
            continue
        declared = data.get("name")
        name = declared.strip() if isinstance(declared, str) and declared.strip() \
            else path.stem
        problems = _validate_collection(data, str(path))
        # a missing name falls back to the file stem; everything else is an error
        hard = [p for p in problems if "'name' is missing" not in p]
        if hard:
            display_warn(f"skipping {path}: {'; '.join(hard)}")
            continue
        if name != path.stem:
            display_warn(
                f"{path}: 'name' '{name}' differs from the file name "
                f"'{path.stem}' - rename the file or the field so "
                "`collection install` can find it")
        if name in owners:
            display_warn(
                f"duplicate collection name '{name}': declared by both "
                f"{owners[name]} and {path}; using {owners[name]}")
            continue
        owners[name] = path
        out[name] = data
    return out


def _find_collection_file(registry: Path, name: str) -> Path | None:
    """Locate the file declaring `name`, even when file name != 'name' field."""
    direct = _collection_file(registry, name)
    if direct.is_file():
        return direct
    root = _collections_root(registry)
    if not root.is_dir():
        return None
    for path in sorted(p for suffix in COLLECTION_SUFFIXES
                       for p in root.glob(f"*{suffix}")):
        if path.stem.startswith(("_", ".")):
            continue
        try:
            data = _read_collection_file(path, str(path))
        except ManagerError:
            continue
        declared = data.get("name")
        if isinstance(declared, str) and declared.strip() == name:
            return path
    return None


def collection_load(registry: Path, name: str) -> dict[str, Any]:
    name = _check_name(name)
    path = _find_collection_file(registry, name)
    if path is None:
        known = ", ".join(sorted(collections_all(registry))) or "none"
        raise ManagerError(
            f"collection '{name}' not found "
            f"(available: {known}; see `collection list`)")
    data = _read_collection_file(path, f"collection '{name}' ({path})")
    problems = _validate_collection(data, f"collection '{name}'")
    if problems:
        raise ManagerError(f"collection '{name}' is invalid: "
                           + "; ".join(problems))
    return data


def _collection_save(registry: Path, data: dict[str, Any]) -> Path:
    root = _collections_root(registry)
    root.mkdir(parents=True, exist_ok=True)
    name = data["name"]
    # overwrite the file that actually declares this name, even when its
    # file name differs from the 'name' field
    path = _find_collection_file(registry, name) or _collection_file(registry, name)
    now = datetime.now().isoformat(timespec="seconds")
    # carry over user keys the schema does not own (annotations, ecosystem, ...):
    # keys already on `data` (e.g. from a --from import) win over the old file's
    extras: dict[str, Any] = {}
    if path.is_file():
        try:
            previous = _read_collection_file(path, str(path))
            extras = {k: v for k, v in previous.items()
                      if k not in _COLLECTION_OWN_KEYS}
        except ManagerError:
            pass
    extras.update({k: v for k, v in data.items() if k not in _COLLECTION_OWN_KEYS})
    ordered = {
        "name": name,
        "description": data.get("description", ""),
        "skills": list(data.get("skills", [])),
        "created": data.get("created") or now,
        "updated": now,
        **extras,
    }
    path.write_text(_jsonc_dumps(ordered), encoding="utf-8")
    return path


def _normalize_collection(raw: Any, fallback_name: str | None = None,
                          source: str = "import") -> dict[str, Any]:
    """Coerce one imported entry into {name, description, skills}."""
    if isinstance(raw, str):
        raise ManagerError(f"{source}: skill lists must be objects or arrays, got a bare string")
    if isinstance(raw, list):
        if not fallback_name:
            raise ManagerError(f"{source}: a bare skill list needs a 'name' key")
        raw = {"name": fallback_name, "skills": raw}
    if not isinstance(raw, dict):
        raise ManagerError(f"{source}: expected an object, got {type(raw).__name__}")
    name = _check_name(str(raw.get("name") or fallback_name or ""))
    skills = raw.get("skills", raw.get("skill", []))
    if isinstance(skills, str):
        skills = [s for s in re.split(r"[,\s]+", skills) if s]
    if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
        raise ManagerError(f"{source} '{name}': 'skills' must be a list of skill names")
    description = str(raw.get("description") or "").strip()
    cleaned: list[str] = []
    seen: set[str] = set()
    for skill in skills:
        key = skill.strip()
        if key and key not in seen:
            seen.add(key)
            cleaned.append(key)
    if not cleaned:
        raise ManagerError(f"{source} '{name}': 'skills' must name at least one skill")
    out = {"name": name, "description": description, "skills": cleaned}
    # keep unknown keys (ecosystem, notes, ...) so imports round-trip them
    out.update({k: v for k, v in raw.items()
                if k not in {"name", "description", "skills", "skill"}})
    return out


def _import_collections(raw: Any, source: str) -> list[dict[str, Any]]:
    """Accept {name: def}, {collections: [...]}, or a single collection object."""
    if isinstance(raw, dict) and isinstance(raw.get("collections"), list):
        return [_normalize_collection(item, source=f"{source} collections[{i}]")
                for i, item in enumerate(raw["collections"])]
    if isinstance(raw, dict) and "name" in raw and (
            "skills" in raw or "skill" in raw):
        return [_normalize_collection(raw, source=source)]
    if isinstance(raw, dict):
        # mapping form: {"typescript": ["a","b"], "blog": {"description": ..., "skills": [...]}}
        out = []
        for key, value in raw.items():
            out.append(_normalize_collection(value, fallback_name=str(key),
                                            source=f"{source} '{key}'"))
        return out
    raise ManagerError(
        f"{source}: expected a collection object, a {{\"collections\": [...]}} "
        "wrapper, or a {name: skills} mapping")


def _prompt(label: str, *, validate: Any = None) -> str:
    while True:
        try:
            raw = input(f"{label}: ").strip()
        except EOFError:
            raise ManagerError("input ended; collection not created") from None
        if not raw:
            print("  (required)")
            continue
        problem = validate(raw) if validate else None
        if problem:
            print(f"  ? {problem}")
            continue
        return raw


def _create_wizard(registry: Path) -> int:
    """Step-by-step collection builder: name, description, skill picker."""
    display_info("[collection] create wizard (ctrl-c to abort)")

    existing = collections_all(registry)

    def name_problem(raw: str) -> str | None:
        try:
            _check_name(raw)
        except ManagerError as exc:
            return str(exc)
        if raw in existing:
            return f"'{raw}' already exists (use --force to overwrite)"
        return None

    name = _prompt("collection name", validate=name_problem)
    try:
        description = input("description (optional): ").strip()
    except EOFError:
        raise ManagerError("input ended; collection not created") from None

    known = registry_skills(registry)
    if not known:
        raise ManagerError("the registry holds no skills to pick from")
    names = sorted(known, key=str.lower)
    tui = sys.stdin.isatty() and sys.stdout.isatty()
    if tui:
        chosen = _pick_tui(names, set(), set())
    else:
        chosen = _pick_fallback(names, set(), set())
    if chosen is None:
        display_info("[collection] cancelled; nothing saved")
        return 0
    if not chosen:
        raise ManagerError("no skills selected; collection not created")

    data = {"name": name, "description": description,
            "skills": sorted(chosen, key=str.lower)}
    display_table(["Skill", "Resolves to"],
                  [[s, str(known[s].relative_to(registry)) if known[s].is_relative_to(registry)
                    else str(known[s])] for s in data["skills"]],
                  title=f"collection '{name}': {len(data['skills'])} skills", always=True)
    if not _confirm_apply(tui):
        display_info("[collection] declined; nothing saved")
        return 0
    path = _collection_save(registry, data)
    display_ok(f"collection '{name}' saved -> {path}")
    return 0


def _warn_unknown_skills(registry: Path, skills: list[str], label: str) -> None:
    """Warn about members that do not resolve today; install would fail on them."""
    unknown: list[str] = []
    for skill in dict.fromkeys(skills):
        try:
            resolve_skill(skill, Path.cwd(), registry)
        except ManagerError:
            unknown.append(skill)
    if unknown:
        display_warn(f"{label}: not resolvable registry skills yet "
                     f"(install will fail on them): {', '.join(unknown)}")


def _create_from_file(args: argparse.Namespace, registry: Path) -> int:
    path = Path(args.from_file).expanduser()
    if not path.is_file():
        raise ManagerError(f"--from file not found: {path}")
    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ManagerError(f"cannot read {path}: {exc}") from exc
    raw = _jsonc_loads(raw_text, str(path))
    items = _import_collections(raw, path.name)
    if not items:
        raise ManagerError(f"{path} defines no collections")

    # duplicate names inside one import file are a user error - report, don't merge
    seen_names: set[str] = set()
    dupes: list[str] = []
    for item in items:
        if item["name"] in seen_names and item["name"] not in dupes:
            dupes.append(item["name"])
        seen_names.add(item["name"])
    dupes.sort()
    if dupes:
        raise ManagerError(
            f"{path} defines collection name(s) more than once: "
            f"{', '.join(dupes)} - rename them before importing")

    _warn_unknown_skills(registry, [s for i in items for s in i["skills"]],
                         f"{path.name}")

    existing = collections_all(registry)
    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    for item in items:
        name = item["name"]
        if name in existing and not args.force:
            rows.append([name, "skipped", str(len(item["skills"])), "already exists (use --force)"])
            counts["skipped"] += 1
            continue
        _collection_save(registry, item)
        rows.append([name, "saved", str(len(item["skills"])), item["description"] or "-"])
        counts["saved"] += 1
    display_table(["Collection", "Status", "Skills", "Description"], rows,
                  title=f"collection import ({path.name})", always=True)
    display_counts(counts)
    return 0


def _create_args(args: argparse.Namespace, registry: Path) -> int:
    if args.from_file:
        if args.name or args.skills:
            raise ManagerError("--from imports whole files; drop the name/skills arguments")
        return _create_from_file(args, registry)
    if not args.name:
        return _create_wizard(registry)
    name = _check_name(args.name)
    if name in collections_all(registry) and not args.force:
        raise ManagerError(
            f"collection '{name}' already exists; use --force to overwrite or pick another name")
    if not args.skills:
        raise ManagerError(
            "name at least one skill after the collection name, "
            "or run bare `collection create` for the picker")
    skills: list[str] = []
    for skill in args.skills:
        key = skill.strip()
        if key and key not in skills:
            skills.append(key)
    _warn_unknown_skills(registry, skills, f"collection '{name}'")
    data = {"name": name, "description": (args.description or "").strip(),
            "skills": skills}
    path = _collection_save(registry, data)
    display_ok(f"collection '{name}' saved -> {path} ({len(data['skills'])} skills)")
    return 0


def cmd_collection_list(args: argparse.Namespace, registry: Path) -> int:
    items = collections_all(registry)
    if args.json:
        print(json.dumps({"collections": [
            {"name": name, "description": str(data.get("description", "")),
             "skills": list(data.get("skills", []))}
            for name, data in sorted(items.items())]}, indent=2, ensure_ascii=False))
        return 0
    if not items:
        display_info("no collections yet; create one with `collection create`")
        return 0
    rows = [[name, str(len(data.get("skills", []))),
             str(data.get("description") or "-"),
             str((_find_collection_file(registry, name) or
                  _collection_file(registry, name)).relative_to(registry))]
            for name, data in sorted(items.items())]
    display_table(["Collection", "Skills", "Description", "File"], rows,
                  title=f"{len(items)} collection(s)", always=True)
    return 0


def cmd_collection_show(args: argparse.Namespace, registry: Path) -> int:
    if not args.name:
        raise ManagerError("show needs a collection name: `collection show NAME`")
    data = collection_load(registry, args.name)
    name = str(data.get("name") or args.name)
    skills = [str(s) for s in data.get("skills", [])]
    if args.json:
        print(json.dumps({"name": name,
                          "description": str(data.get("description", "")),
                          "skills": skills,
                          "created": data.get("created"),
                          "updated": data.get("updated"),
                          "extra": {k: v for k, v in data.items()
                                    if k not in _COLLECTION_OWN_KEYS}},
                         indent=2, ensure_ascii=False))
        return 0
    display_kv([
        ("Name", name),
        ("Description", str(data.get("description") or "-")),
        ("Skills", str(len(skills))),
        ("File", str((_find_collection_file(registry, name) or
                      _collection_file(registry, name)).relative_to(registry))),
    ], title=f"collection '{name}'", always=True)
    known = registry_skills(registry)
    rows = []
    for skill in skills:
        try:
            resolved = resolve_skill(skill, Path.cwd(), registry)
            rel = resolved.relative_to(registry).as_posix() \
                if resolved.is_relative_to(registry) else str(resolved)
            status = "ok"
        except ManagerError:
            rel = "-"
            status = "missing"
        rows.append([skill, status, rel])
    display_table(["Skill", "Status", "Path"], rows,
                  title=f"collection '{name}' skills", always=True)
    return 0


def cmd_collection_remove(args: argparse.Namespace, registry: Path) -> int:
    if not args.name:
        raise ManagerError("remove needs a collection name: `collection remove NAME`")
    name = _check_name(args.name)
    path = _find_collection_file(registry, name)
    if path is None:
        raise ManagerError(f"collection '{name}' not found")
    if not args.dry_run:
        path.unlink()
    display_info(f"collection '{name}' {'would be removed' if args.dry_run else 'removed'} ({path})")
    return 0


def cmd_collection_install(args: argparse.Namespace, registry: Path,
                           invoked: set[str]) -> int:
    if not args.name:
        raise ManagerError("install needs a collection name: `collection install NAME --into PATH`")
    if not args.into:
        raise ManagerError(
            "collection install requires --into <project folder>: collections deploy "
            "into local projects, not global agent targets")
    if {"-T", "--targets", "-A", "--agents"} & invoked:
        raise ManagerError("--into targets one folder; drop --targets")
    into = resolve_into(args.into, no_aliasing=getattr(args, "no_aliasing", False),
                        registry=registry)

    hard = bool(args.hard_copy or args.mode == "copy")
    if args.hard_copy and args.mode == "symlink" and ("-M", "--mode") & invoked:
        raise ManagerError("--copy and --mode symlink contradict each other")
    mode = "hard-copy" if hard else "symlink"

    data = collection_load(registry, args.name)
    skills = [str(s) for s in data.get("skills", [])]
    sources: list[Path] = []
    failures = 0
    for skill in skills:
        try:
            sources.append(resolve_skill(skill, Path.cwd(), registry))
        except ManagerError as exc:
            display_error(str(exc))
            failures += 1
    if not sources:
        return 1

    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    existed = into.exists()
    if not existed and not args.dry_run:
        try:
            into.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            display_error(f"cannot create {into}: {exc}")
            return 1
    if not existed:
        rows.append([f"into {into}", "-", mode,
                     "would create" if args.dry_run else "created", str(into)])

    for source in sources:
        status, detail = deploy_skill(
            source, into / source.name,
            mode=mode, force=args.force, agent=None,
            registry=registry, dry_run=args.dry_run,
        )
        rows.append([f"into {into}", source.name, mode, status, detail])
        counts[status] += 1
        if status == "failed":
            failures += 1

    display_table(["Target", "Skill", "Mode", "Status", "Detail"], rows,
                  title=f"collection '{args.name}' install", always=True)
    display_counts(counts)
    return 1 if failures else 0


def cmd_collection(args: argparse.Namespace, registry: Path,
                   invoked: set[str] | None = None) -> int:
    action = getattr(args, "action", None) or "list"
    if action == "create":
        return _create_args(args, registry)
    if action == "install":
        return cmd_collection_install(args, registry, invoked or set())
    if action == "show":
        return cmd_collection_show(args, registry)
    if action == "remove":
        return cmd_collection_remove(args, registry)
    return cmd_collection_list(args, registry)


from .constants import ManagerError
from .deploy import deploy_skill
from .display import (
    display_counts,
    display_error,
    display_info,
    display_kv,
    display_ok,
    display_table,
    display_warn,
)
from .interactive import _confirm_apply, _pick_fallback, _pick_tui
from .skill_command import resolve_into
from .skills import registry_skills, resolve_skill

"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from pathlib import Path
from dataclasses import dataclass
import difflib
import os
import re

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

    # Archived skills stay invisible to the active registry (SKIP_NAMES prunes
    # _Archive/Archive from walk_skills), but they remain installable on
    # demand: an exact name/path-tail match inside the archive resolves here,
    # ahead of typo repair and fuzzy suggestions. Active skills always win —
    # the archive is only consulted after every active root missed.
    for archive in (registry_root / name for name in ("_Archive", "Archive")):
        if not archive.is_dir():
            continue
        matches = skill_suffix_matches(raw, archive)
        if len(matches) == 1:
            display_info(
                f"'{matches[0].name}' is archived "
                f"({_relative_label(matches[0], registry_root)}) — resolving from the archive"
            )
            return matches[0].resolve()
        if len(matches) > 1:
            listing = "\n  ".join(
                _relative_label(path, registry_root, cwd) for path in matches
            )
            raise ManagerError(
                f"'{raw}' matches {len(matches)} archived skills:\n  {listing}\n"
                f"Pass more of the path (for example '_Archive/{matches[0].name}') "
                f"to pick one."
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


from .audit import iter_files
from .constants import (
    ManagerError,
    SKILL_SUPPORT_DIRS,
    SKIP_NAMES,
    TYPO_AFFIX_MIN,
    TYPO_AUTOFIX_MARGIN,
    TYPO_AUTOFIX_RATIO,
    TYPO_PREFIX_BASE,
    TYPO_PREFIX_BONUS,
    TYPO_SUBSTRING_BASE,
    TYPO_SUBSTRING_BONUS,
    TYPO_SUBSTRING_MIN,
    TYPO_SUGGEST_LIMIT,
    TYPO_SUGGEST_RATIO,
    TYPO_SUGGEST_SPREAD,
    TYPO_TOKEN_MIN_KEY,
    TYPO_TOKEN_MIN_RATIO,
    TYPO_TOKEN_PENALTY,
)
from .copies import is_under
from .display import display_info
from .targets import agent_aliases_all, agent_names, resolve_target_name
from .upstream import has_skill, is_link_like, same_path


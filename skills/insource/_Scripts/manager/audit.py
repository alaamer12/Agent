"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import os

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
    viber_core = viber_core_skill(registry)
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
            source = (
                known.get(name)
                or nested.get(name)
                or remote_index.get(name)
                or (viber_core if name == "viber" else None)
            )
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


from .constants import AGENT_SOURCE, SKIP_NAMES
from .copies import _key, load_records
from .display import _DISPLAY, display_banner
from .interactive import viber_core_skill
from .lockfile import load_lockfile
from .remotes import remote_skill_index
from .skills import nested_skill_index, registry_skills, walk_skills
from .targets import agent_md_targets, agent_skill_dir
from .upstream import has_skill, is_link_like, same_path


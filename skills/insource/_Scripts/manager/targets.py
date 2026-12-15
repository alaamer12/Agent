"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from collections import Counter
from pathlib import Path
import argparse
from datetime import datetime
import json
import os
import re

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


from .constants import (
    AGENT_SKILL_SUBDIRS,
    ALIASES,
    COMMANDS,
    ManagerError,
    REGISTRY,
)
from .copies import drop_record, get_record, is_under
from .deploy import deploy_skill
from .display import display_counts, display_info, display_table
from .lockfile import backup_dirs
from .store import db_connect
from .upstream import (
    has_skill,
    is_link_like,
    remove_entry,
    remove_tree_local,
    same_path,
    upstream_all,
)


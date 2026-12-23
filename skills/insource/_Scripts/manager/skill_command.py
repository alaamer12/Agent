"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import argparse
import os

# ---------------------------------------------------------------------------
# skill command
# ---------------------------------------------------------------------------


# Conventional per-project skills directories, checked in order when ``--into``
# resolves to a project root rather than a skills folder itself.
PROJECT_SKILLS_DIRS = (
    ".agents/skills", ".claude/skills", ".junie/skills", ".qoder/skills",
    ".config/opencode/skills", ".gemini/config/skills",
)


def resolve_into(raw: str, *, no_aliasing: bool = False,
                 registry: Path | None = None) -> Path:
    """Resolve an ``--into`` argument: literal path or smart project alias.

    ``--into`` names the skills folder links land in. When it resolves to a
    project root that contains exactly one conventional skills directory
    (``.agents/skills`` etc.), deploy there instead of littering the root."""
    from .projects import resolve_project_path
    path = resolve_project_path(raw, no_aliasing=no_aliasing, registry=registry)
    if not path.is_dir() or (path / "SKILL.md").exists():
        return path
    found = [path / rel for rel in PROJECT_SKILLS_DIRS if (path / rel).is_dir()]
    if len(found) == 1:
        display_info(f"[into] '{path}' looks like a project root; "
                     f"using {found[0]}")
        return found[0]
    if len(found) > 1:
        display_warn(f"[into] '{path}' contains several skills dirs "
                     f"({', '.join(str(d) for d in found)}); using it literally — "
                     "pass the skills folder explicitly")
    return path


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

    into = resolve_into(args.into, no_aliasing=getattr(args, "no_aliasing", False),
                        registry=registry) if args.into else None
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


from .constants import ManagerError
from .copies import drop_install, drop_record, get_record, is_under
from .deploy import deploy_skill
from .display import (
    display_counts,
    display_error,
    display_info,
    display_table,
    display_warn,
)
from .installs import prune_installs
from .interactive import cmd_refresh
from .lockfile import backup_dirs, load_lockfile, record_locks, save_lockfile
from .remotes import (
    derive_remote_name,
    remote_checkout,
    remote_fetch,
    remote_get,
    remote_skill_dirs,
    remote_upsert,
)
from .skills import parse_agents, registry_skills, resolve_skill, skill_suggestion_hint
from .targets import agent_skill_dir
from .upstream import (
    has_skill,
    is_link_like,
    is_reparse,
    remove_entry,
    remove_tree_local,
    same_path,
)


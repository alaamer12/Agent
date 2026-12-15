"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from pathlib import Path
import argparse
from datetime import datetime
import json
import os
import shutil
import stat
import subprocess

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


from .audit import fingerprint_path
from .constants import ManagerError
from .copies import is_under
from .deploy import install_copy, remember_copy
from .display import display_error, display_info, display_table, display_warn
from .installs import load_installs
from .lockfile import backup_dirs
from .remotes import (
    derive_remote_name,
    remote_checkout,
    remote_fetch,
    remote_get,
    remote_skill_dirs,
    remote_upsert,
)
from .skills import resolve_skill
from .store import db_connect
from .targets import agent_names, agent_skill_dir


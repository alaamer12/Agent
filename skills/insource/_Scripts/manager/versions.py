"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess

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


from .audit import hash_file, iter_files, map_concurrent
from .constants import (
    INITIAL_VERSION,
    REFERENCE_SUFFIXES,
    REFERENCE_TOKEN_RE,
    SEMVER_RE,
    SKILL_TYPES,
    SKIP_NAMES,
)
from .copies import _key, is_under
from .display import (
    _DISPLAY,
    display_info,
    display_kv,
    display_table,
    display_warn,
)
from .installs import load_installs, prune_installs
from .lint import archive_roots, read_frontmatter, version_neutral_text
from .lockfile import load_lockfile
from .remotes import remote_root, remotes_all
from .skills import (
    SkillStructure,
    inspect_directory,
    location_suggestion_hint,
    registry_skills,
    skill_name_key,
    skill_parent,
    skill_query_segments,
    skill_suggestion_hint,
    walk_skills,
)
from .store import kv_get, kv_set
from .targets import agent_names, agent_skill_dir
from .upstream import has_skill, is_link_like, upstream_all


"""Git history search and restore for registry skills.

``manager.py git --find PATTERN`` walks commits from ``--from`` (default
HEAD) towards ``--until`` and reports the newest commits where paths
matching PATTERN still exist in the tree. ``--restore`` extracts the newest
match (or ``--commit``) into ``--into``.

A bare name like ``shard`` is matched like ``manager.py find``: every
basename that ever existed in the searched history is scored with the same
typo-tolerant similarity (``skill_name_similarity``), so ``serch`` finds
``search-deeply`` and ``shard`` finds both a ``shard/`` directory and a
``shard.zip`` archive. Patterns containing ``/`` or glob characters are
treated as literal git pathspecs instead.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence
import argparse
import fnmatch
import io
import json
import shutil
import subprocess
import zipfile

GIT_TIMEOUT = 60
MAX_SUGGESTIONS = 5
# Bare-name searches only consider skill-shaped history entries: directories
# that contained a SKILL.md and packed skill archives. This keeps common
# folder names (assets, shared, src) from flooding the results.
SKILL_ARCHIVE_SUFFIXES = (".zip", ".tar", ".gz", ".tgz", ".7z", ".rar")
SKILL_NAME_SPECS = [
    ":(icase)*skill.md", ":(icase)*method.md",
    ":(icase)*.zip", ":(icase)*.tar", ":(icase)*.gz", ":(icase)*.tgz",
    ":(icase)*.7z", ":(icase)*.rar",
]


def _git_text(cwd: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=GIT_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _git_bytes(cwd: Path, *args: str) -> bytes | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True, timeout=GIT_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _has_glob(spec: str) -> bool:
    return any(char in spec for char in "*?[")


def _is_bare_name(pattern: str) -> bool:
    spec = pattern.strip().strip("/")
    return bool(spec) and "/" not in spec and not _has_glob(spec)


def _pathspec_match(path: str, spec: str) -> bool:
    """Git pathspec semantics: a literal spec matches the path or a leading
    directory of it; a glob spec may match the path or any leading dir."""
    spec = spec.rstrip("/")
    if not spec:
        return False
    if not _has_glob(spec):
        return path == spec or path.startswith(spec + "/")
    parts = path.split("/")
    for end in range(len(parts), 0, -1):
        if fnmatch.fnmatchcase("/".join(parts[:end]), spec):
            return True
    return False


def _explicit_specs(pattern: str, inside: str) -> list[str]:
    spec = pattern.strip().strip("/")
    if inside:
        spec = f"{inside}/{spec}"
    return [spec]


def _topmost(paths: Sequence[str]) -> list[str]:
    """Drop paths nested inside another matched path."""
    unique = sorted(set(paths))
    return [p for p in unique
            if not any(p != other and p.startswith(other + "/") for other in unique)]


def _rev_args(args: argparse.Namespace, from_ref: str | None,
              until_ref: str | None) -> tuple[list[str], str]:
    """git-log revision arguments plus a label for reports."""
    if getattr(args, "all", False):
        if until_ref:
            return ["--all", "--not", until_ref], "all refs"
        return ["--all"], "all refs"
    rev = f"{until_ref}..{from_ref}" if until_ref else (from_ref or "HEAD")
    return [rev], from_ref or "HEAD"


def _skill_candidates(registry: Path, rev_args: Sequence[str],
                      baseline: str) -> set[str]:
    """Registry-relative skill-shaped paths that existed in the searched
    history: directories that held a SKILL.md plus packed skill archives.

    ``git log --name-only`` paths are repository-root-relative and are
    filtered to the registry prefix; the baseline ``ls-tree`` listing is
    already registry-relative."""
    prefix = (_git_text(registry, "rev-parse", "--show-prefix") or "").strip()
    raw: set[str] = set()
    out = _git_text(registry, "log", "--format=", "--name-only",
                    *rev_args, "--", *SKILL_NAME_SPECS)
    if out:
        for line in out.splitlines():
            path = line.strip().strip('"')
            if not path:
                continue
            if prefix:
                if not path.startswith(prefix):
                    continue
                path = path[len(prefix):]
            if path:
                raw.add(path)
    out = _git_text(registry, "ls-tree", "-r", "--name-only", baseline)
    if out:
        for line in out.splitlines():
            path = line.strip()
            if path:
                raw.add(path)
    candidates: set[str] = set()
    for path in raw:
        leaf = path.rsplit("/", 1)[-1]
        if leaf.lower() in {"skill.md", "method.md"}:
            parent = path.rsplit("/", 1)[0] if "/" in path else ""
            if parent:
                candidates.add(parent)
        elif path.lower().endswith(SKILL_ARCHIVE_SUFFIXES):
            candidates.add(path)
    return candidates


def _fuzzy_specs(registry: Path, rev_args: Sequence[str], baseline: str,
                 pattern: str, inside: str) -> tuple[list[str], list[tuple[float, str]]]:
    """Literal pathspecs for every skill-shaped history path whose basename
    is similar enough to the bare-name query, plus the scored list for hints."""
    key = skill_name_key(pattern)
    if not key:
        return [], []
    scored: list[tuple[float, str]] = []
    for path in _skill_candidates(registry, rev_args, baseline):
        if inside and not (path == inside or path.startswith(inside + "/")):
            continue
        leaf = path.rsplit("/", 1)[-1]
        ratio = skill_name_similarity(key, leaf)
        if ratio > 0:
            scored.append((ratio, path))
    scored.sort(key=lambda item: (-item[0], item[1]))
    specs = [path for ratio, path in scored
             if ratio >= TYPO_SUGGEST_RATIO]
    return specs, scored


def _entries_at_commit(registry: Path, commit: str, specs: Sequence[str],
                       ignore_case: bool = False) -> dict[str, list[str]]:
    """Directories and files present in COMMIT's tree that match the specs.

    ``git ls-tree`` glob pathspecs are unreliable across versions, so the full
    tree listing is filtered here with git-compatible pathspec semantics.
    Files inside a matched directory are covered by the directory match and
    are not reported separately.
    """
    out = _git_text(registry, "ls-tree", "-r", "-t",
                    "--format=%(objecttype) %(path)", commit)
    if out is None:
        return {"dirs": [], "files": []}
    wanted = [s.lower() for s in specs] if ignore_case else list(specs)
    dirs: list[str] = []
    blobs: list[str] = []
    for line in out.splitlines():
        otype, _, path = line.partition(" ")
        candidate = path.lower() if ignore_case else path
        if not any(_pathspec_match(candidate, spec) for spec in wanted):
            continue
        if otype == "tree":
            dirs.append(path)
        elif otype == "blob":
            blobs.append(path)
    dirs = _topmost(dirs)
    files = [b for b in blobs
             if not any(b == d or b.startswith(d + "/") for d in dirs)]
    return {"dirs": dirs, "files": sorted(set(files))}


def _resolve_ref(registry: Path, ref: str, label: str) -> str:
    out = _git_text(registry, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    resolved = (out or "").strip()
    if not resolved:
        raise ManagerError(f"unknown {label}: '{ref}'")
    return resolved


def _scan_history(registry: Path, specs: Sequence[str], rev_args: Sequence[str],
                  max_count: int, ignore_case: bool = False) -> list[dict[str, Any]]:
    """Newest-first commits where a matching path exists in the tree.
    ``git log -- pathspec`` only visits commits that touched the path, so
    deletion commits are checked and skipped when the path is already gone."""
    out = _git_text(registry, "log", "--format=%H%x1f%ad%x1f%s", "--date=short",
                    *rev_args, "--", *specs)
    if out is None:
        raise ManagerError(f"git log failed for range '{' '.join(rev_args)}'")
    results: list[dict[str, Any]] = []
    for line in out.splitlines():
        parts = line.split("\x1f")
        if len(parts) != 3:
            continue
        commit, date, subject = parts
        entries = _entries_at_commit(registry, commit, specs, ignore_case)
        if not entries["dirs"] and not entries["files"]:
            continue
        results.append({"commit": commit, "date": date, "subject": subject,
                        "dirs": entries["dirs"], "files": entries["files"]})
        if max_count and len(results) >= max_count:
            break
    return results


def _require_pattern(args: argparse.Namespace) -> str:
    pattern = (args.pattern or "").strip()
    if not pattern:
        raise ManagerError("a search pattern is required, e.g. "
                           "`manager.py git --find shard`")
    return pattern


def _inside(args: argparse.Namespace) -> str:
    inside = (args.inside or "").strip().strip("/")
    if ".." in inside.split("/"):
        raise ManagerError(f"--in must stay inside the registry: '{args.inside}'")
    return inside


def _check_actions(args: argparse.Namespace) -> None:
    if args.find == args.restore:
        raise ManagerError("choose exactly one action: --find or --restore")
    if args.find and (args.commit or args.name):
        raise ManagerError("--commit and --name only apply to --restore")


def _resolve_range(args: argparse.Namespace, registry: Path) -> tuple[list[str], str, str | None, str]:
    """(rev_args, from_label, until_ref, baseline_ref).

    ``baseline_ref`` is the commit whose tree seeds the fuzzy-match universe:
    ``--from`` for ranged searches, HEAD for ``--all``."""
    until_ref = None
    if args.until_ref:
        until_ref = _resolve_ref(registry, args.until_ref, "--until")
    if getattr(args, "all", False):
        rev_args, label = _rev_args(args, None, until_ref)
        return rev_args, label, until_ref, "HEAD"
    from_ref = _resolve_ref(registry, args.from_ref, "--from")
    rev_args, label = _rev_args(args, from_ref, until_ref)
    return rev_args, label, until_ref, from_ref


def _specs_for(registry: Path, pattern: str, inside: str,
               rev_args: Sequence[str], baseline: str) -> tuple[list[str], list[tuple[float, str]]]:
    """Pathspecs for the search plus scored near-misses for suggestions."""
    if _is_bare_name(pattern):
        return _fuzzy_specs(registry, rev_args, baseline, pattern, inside)
    return _explicit_specs(pattern, inside), []


def _suggestion_note(scored: Sequence[tuple[float, str]]) -> str:
    hints = []
    seen: set[str] = set()
    for _ratio, path in scored:
        leaf = path.rsplit("/", 1)[-1]
        if leaf in seen:
            continue
        seen.add(leaf)
        hints.append(path)
        if len(hints) >= MAX_SUGGESTIONS:
            break
    if not hints:
        return ""
    return " - closest history paths: " + ", ".join(hints)


def _cmd_find(args: argparse.Namespace, registry: Path) -> int:
    pattern = _require_pattern(args)
    inside = _inside(args)
    rev_args, from_label, until_ref, baseline_ref = _resolve_range(args, registry)
    baseline = _resolve_ref(registry, baseline_ref, "baseline")
    specs, scored = _specs_for(registry, pattern, inside, rev_args,
                               baseline)
    results = _scan_history(registry, specs, rev_args,
                            args.max_count if args.max_count > 0 else 0,
                            args.ignore_case) if specs else []
    payload = {
        "pattern": pattern, "from": from_label, "until": until_ref,
        "inside": inside or None, "specs": specs, "results": results,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0 if results else 1
    rows = []
    for hit in results:
        matches = list(hit["dirs"]) + [f"{f} (file)" for f in hit["files"]]
        shown = ", ".join(matches[:8]) + (f", +{len(matches) - 8} more" if len(matches) > 8 else "")
        rows.append([hit["commit"][:10], hit["date"], hit["subject"], shown])
    if rows:
        display_table(["Commit", "Date", "Subject", "Matches"], rows,
                      title=f"git find: {pattern} ({len(rows)} commit(s))", always=True)
    else:
        display_warn(f"git find: '{pattern}' not found in history "
                     f"({from_label}" + (f"..{until_ref[:10]}" if until_ref else "") + ")"
                     + (_suggestion_note(scored) if scored else ""))
    display_kv([
        ("From", from_label if from_label == "all refs" else from_label[:10]),
        ("Until", until_ref[:10] if until_ref else "(none)"),
        ("Search", ", ".join(specs[:10]) + (f", +{len(specs) - 10} more" if len(specs) > 10 else "")),
        ("Matches", str(len(results))),
    ], title="git find summary", always=True)
    return 0 if results else 1


def _pick_restore_target(dirs: Sequence[str], files: Sequence[str],
                         where: str) -> tuple[str, str]:
    targets = ([("directory", d) for d in dirs]
               + [("file", f) for f in files])
    if not targets:
        raise ManagerError(f"no path matching the pattern exists at {where}")
    if len(targets) > 1:
        listing = "\n".join(f"  {kind}  {path}" for kind, path in targets[:20])
        raise ManagerError(
            f"{len(targets)} paths match at {where}; narrow the pattern or "
            f"--in, or pass --commit:\n{listing}")
    return targets[0]


def _cmd_restore(args: argparse.Namespace, registry: Path) -> int:
    pattern = _require_pattern(args)
    inside = _inside(args)
    rev_args, _from_label, _until_ref, baseline_ref = _resolve_range(args, registry)
    baseline = _resolve_ref(registry, baseline_ref, "baseline")
    specs, _scored = _specs_for(registry, pattern, inside, rev_args,
                                baseline)

    if args.commit:
        commit = _resolve_ref(registry, args.commit, "--commit")
        entries = _entries_at_commit(registry, commit, specs, args.ignore_case)
        kind, target = _pick_restore_target(entries["dirs"], entries["files"],
                                            commit[:10])
    else:
        if not specs:
            display_warn(f"git restore: '{pattern}' not found in history")
            return 1
        results = _scan_history(registry, specs, rev_args, 1, args.ignore_case)
        if not results:
            display_warn(f"git restore: '{pattern}' not found in history")
            return 1
        hit = results[0]
        kind, target = _pick_restore_target(hit["dirs"], hit["files"],
                                            hit["commit"][:10])
        commit = hit["commit"]

    if kind == "directory":
        out = _git_text(registry, "ls-tree", "-r", "--name-only", commit,
                        "--", target)
        if out is None:
            raise ManagerError(f"git ls-tree failed at {commit[:10]} for '{target}'")
        prefix = target.rstrip("/") + "/"
        units = [(f"{target}/{line[len(prefix):]}", line[len(prefix):])
                 for line in out.splitlines()
                 if line.startswith(prefix) and len(line) > len(prefix)]
    else:
        units = [(target, "")]
    if not units:
        raise ManagerError(f"'{target}' has no files at {commit[:10]}")

    unpack = (kind == "file" and target.lower().endswith(".zip")
              and getattr(args, "unpack", False))
    if unpack and args.name:
        raise ManagerError("--name does not apply to --unpack; the archive's "
                           "own structure decides the folder names")
    from .projects import resolve_project_path
    into_root = resolve_project_path(
        args.into, no_aliasing=getattr(args, "no_aliasing", False), registry=registry)
    if unpack:
        dest = into_root
    else:
        name = args.name or target.rsplit("/", 1)[-1]
        if not name or name in {".", ".."} or "/" in name or "\\" in name:
            raise ManagerError(f"invalid --name: '{args.name}'")
        dest = (into_root / name).resolve()
    try:
        dest.relative_to(registry.resolve())
        inside_registry = True
    except ValueError:
        inside_registry = False

    if args.dry_run:
        display_kv([
            ("Commit", commit[:10]),
            ("Kind", kind),
            ("Source", target),
            ("Destination", str(dest)),
            ("Files", str(len(units))),
        ], title="git restore (dry run)", always=True)
        if args.verbose:
            for repo_path, rel in units[:50]:
                display_info(f"  {rel or repo_path}")
            if len(units) > 50:
                display_info(f"  … {len(units) - 50} more")
        return 0

    if unpack:
        return _restore_zip(registry, commit, units[0][0], dest, args)

    if dest.exists():
        if not args.force:
            raise ManagerError(f"destination exists: {dest} (use --force to replace)")
        if dest.is_dir() and not dest.is_symlink():
            shutil.rmtree(dest)
        else:
            dest.unlink()
    if kind == "directory":
        dest.mkdir(parents=True, exist_ok=True)
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)

    written = skipped = 0
    for repo_path, rel in units:
        data = _git_bytes(registry, "show", f"{commit}:./{repo_path}")
        if data is None:
            display_warn(f"could not read {repo_path} at {commit[:10]}; skipped")
            skipped += 1
            continue
        target_file = dest / rel if rel else dest
        if rel:
            target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_bytes(data)
        written += 1

    display_kv([
        ("Commit", commit[:10]),
        ("Kind", kind),
        ("Source", target),
        ("Destination", str(dest)),
        ("Files written", str(written)),
        ("Skipped", str(skipped)),
    ], title="git restore", always=True)
    if inside_registry:
        display_info("restored inside the registry; run `manager.py lint` to validate it")
    return 0 if written else 1


def _restore_zip(registry: Path, commit: str, repo_path: str, dest: Path,
                 args: argparse.Namespace) -> int:
    """Extract a restored .zip skill pack into DEST, refusing zip-slip."""
    data = _git_bytes(registry, "show", f"{commit}:./{repo_path}")
    if data is None:
        raise ManagerError(f"could not read {repo_path} at {commit[:10]}")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ManagerError(f"{repo_path} at {commit[:10]} is not a valid zip")
    entries = []
    skipped = 0
    for info in archive.infolist():
        rel = info.filename.replace("\\", "/").lstrip("/")
        parts = [part for part in rel.split("/") if part not in ("", ".")]
        if not parts or ".." in parts:
            skipped += 1
            continue
        entries.append((info, dest.joinpath(*parts)))
    conflicts = [target for _info, target in entries
                 if not _info.is_dir() and target.exists()]
    if conflicts and not args.force:
        raise ManagerError(
            f"{len(conflicts)} file(s) already exist under {dest} "
            "(use --force to overwrite)")
    dest.mkdir(parents=True, exist_ok=True)
    written = 0
    for info, target in entries:
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info) as src, target.open("wb") as out:
            shutil.copyfileobj(src, out)
        written += 1
    display_kv([
        ("Commit", commit[:10]),
        ("Kind", "file (.zip, unpacked)"),
        ("Source", repo_path),
        ("Destination", str(dest)),
        ("Files written", str(written)),
        ("Skipped", str(skipped)),
    ], title="git restore", always=True)
    if dest.resolve().is_relative_to(registry.resolve()):
        display_info("restored inside the registry; run `manager.py lint` to validate it")
    return 0 if written else 1


def cmd_git(args: argparse.Namespace, registry: Path) -> int:
    _check_actions(args)
    inside_git = _git_text(registry, "rev-parse", "--is-inside-work-tree")
    if (inside_git or "").strip() != "true":
        raise ManagerError(f"not a git work tree: {registry}")
    if args.find:
        return _cmd_find(args, registry)
    return _cmd_restore(args, registry)


from .constants import (
    TYPO_SUGGEST_RATIO,
    ManagerError,
)
from .display import (
    display_info,
    display_kv,
    display_table,
    display_warn,
)
from .skills import skill_name_key, skill_name_similarity

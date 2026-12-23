"""Smart auto-aliasing for local projects (``--into`` targets).

Two-factor project identity:

- **fs**  — a stat-only manifest (``relpath|size`` lines) plus a content hash of
  identity *anchor* files (project manifests like ``*.sln``/``package.json``).
  No full-tree content hashing on the hot path.
- **git** — a snapshot of anchor commits taken at registration. Verification is
  *ancestry survival*: stored anchors must remain ancestors of ``HEAD``. New
  commits never break the fingerprint; rebases/rewrites do.

Confidence tiers (never a bare score): CONFIRMED resolves silently,
LIKELY resolves with a warning, SUSPECT/WEAK always ask (or refuse to guess
when there is no interactive terminal).
"""
from __future__ import annotations

from pathlib import Path
from datetime import datetime
import hashlib
import json
import os
import stat
import subprocess
from typing import Any, Iterable, Sequence

from .constants import ManagerError
from .display import display_info, display_warn, display_error
from .store import db_connect
from .upstream import same_path

FP_VERSION = 1
MAX_MANIFEST_ENTRIES = 50_000
ANCHOR_CONTENT_CAP = 2 * 1024 * 1024  # skip anchor files larger than 2 MiB
MAX_GIT_HISTORY = 200_000             # above this, anchor sampling still works via --skip

DEFAULT_EXCLUDES = frozenset({
    ".git", "node_modules", "bin", "obj", "dist", "build", ".next", "out",
    "target", "__pycache__", ".venv", "venv", "env", ".env", "vendor",
    "coverage", ".idea", ".vs", ".gradle", ".dart_tool", "Pods", ".terraform",
    ".angular", ".svelte-kit", "tmp", "temp", "logs",
})

ANCHOR_NAMES = frozenset({
    "package.json", "go.mod", "go.work", "cargo.toml", "pyproject.toml",
    "setup.py", "setup.cfg", "pubspec.yaml", "gemfile", "pom.xml",
    "build.gradle", "settings.gradle", "build.gradle.kts", "settings.gradle.kts",
    "composer.json", "deno.json", "deno.jsonc", "mix.exs", "stack.yaml",
    "cabal.project", "packages.config", "paket.dependencies", "pubspec.lock",
})
ANCHOR_SUFFIXES = frozenset({".sln", ".slnx", ".csproj", ".fsproj", ".vbproj", ".proj"})

MIN_PROJECT_FILES = 3  # below this the fs factor is too weak to identify anything


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def _norm(path: Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _load_json(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return default


# ---------------------------------------------------------------------------
# filesystem fingerprint (stat-only manifest + anchor content)
# ---------------------------------------------------------------------------


def _excludes() -> frozenset[str]:
    """Default volatile-dir excludes plus optional per-registry overrides from
    the ``projects-config`` kv store: ``{"exclude_extra": [...], "include": [...]}``."""
    from .constants import REGISTRY
    from .store import kv_get
    extra = set(DEFAULT_EXCLUDES)
    try:
        cfg = kv_get(REGISTRY, "projects-config") or {}
    except Exception:
        cfg = {}
    if isinstance(cfg, dict):
        for name in cfg.get("exclude_extra") or []:
            if isinstance(name, str) and name:
                extra.add(name)
        for name in cfg.get("include") or []:
            if isinstance(name, str) and name:
                extra.discard(name)
    return frozenset(extra)


def iter_manifest_files(root: Path) -> tuple[list[tuple[Path, int]], bool]:
    """All regular files under root minus volatile dirs.
    Returns ((path, size) pairs, truncated). One cached DirEntry.stat per
    entry — no per-file path.stat() round-trips."""
    files: list[tuple[Path, int]] = []
    truncated = False
    excludes = _excludes()
    stack = [root]
    reparse_attr = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    while stack and not truncated:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                entries = sorted(it, key=lambda e: e.name.lower())
        except OSError:
            continue
        for entry in entries:
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            mode = st.st_mode
            # Skip symlinks and (on Windows) junctions/reparse points: a linked
            # dir would otherwise be double-counted or escape the root.
            if stat.S_ISLNK(mode) or (getattr(st, "st_file_attributes", 0) & reparse_attr):
                continue
            if stat.S_ISDIR(mode):
                if entry.name not in excludes:
                    stack.append(Path(entry.path))
            elif stat.S_ISREG(mode):
                files.append((Path(entry.path), st.st_size))
                if len(files) >= MAX_MANIFEST_ENTRIES:
                    truncated = True
                    break
    return files, truncated


def _is_anchor(rel: str, name: str) -> bool:
    low = name.lower()
    if low in ANCHOR_NAMES:
        return True
    return any(low.endswith(suf) for suf in ANCHOR_SUFFIXES)


def _anchor_content_hash(path: Path) -> str | None:
    try:
        if path.stat().st_size > ANCHOR_CONTENT_CAP:
            return None
        data = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    except OSError:
        return None
    return _sha256_bytes(data)


def fs_fingerprint(root: Path) -> dict[str, Any]:
    """Stat-only manifest hash + selective anchor content hash."""
    files, truncated = iter_manifest_files(root)
    manifest_lines: list[str] = []
    anchor_lines: list[str] = []
    for f, size in files:
        try:
            rel = f.relative_to(root).as_posix()
        except ValueError:
            continue
        manifest_lines.append(f"{rel}|{size}")
        name = f.name
        if _is_anchor(rel, name):
            digest = _anchor_content_hash(f)
            if digest:
                anchor_lines.append(f"{rel}|{digest}")
    manifest_lines.sort()
    anchor_lines.sort()
    return {
        "manifest_hash": _sha256_bytes("\n".join(manifest_lines).encode("utf-8")),
        "anchor_hash": _sha256_bytes("\n".join(anchor_lines).encode("utf-8")) if anchor_lines else "",
        "file_count": len(manifest_lines),
        "anchor_count": len(anchor_lines),
        "truncated": truncated,
    }


# ---------------------------------------------------------------------------
# git fingerprint (anchor-commit ancestry snapshot)
# ---------------------------------------------------------------------------


def _git(root: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _git_state(root: Path) -> tuple[bool, bool, str, str] | None:
    """(inside_work_tree, shallow, head, refname) from ONE rev-parse call.
    ``refname`` is ``HEAD`` when detached, else e.g. ``refs/heads/main``.
    None when the path is not a usable work tree (or HEAD is unborn)."""
    out = _git(root, "rev-parse", "--is-inside-work-tree",
               "--is-shallow-repository", "HEAD", "--symbolic-full-name", "HEAD")
    if out is None:
        return None
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    if len(lines) < 4 or lines[0] != "true":
        return None
    return True, lines[1] == "true", lines[2], lines[3]


def _reachable_set(root: Path) -> set[str] | None:
    """All commits reachable from HEAD as a set, or None when git cannot
    decide (not a repo, shallow clone, unborn HEAD, error)."""
    info = _git_state(root)
    if info is None:
        return None
    _, shallow, _, _ = info
    if shallow:
        return None
    listing = _git(root, "rev-list", "HEAD")
    if listing is None:
        return None
    return {line.strip() for line in listing.splitlines() if line.strip()}


def _sample_positions(count: int, samples: int = 8) -> list[int]:
    """Evenly spaced 0-based positions from oldest(0) to newest(count-1)."""
    if count <= 0:
        return []
    if count <= samples:
        return list(range(count))
    step = (count - 1) / (samples - 1)
    return sorted({round(i * step) for i in range(samples)})


def git_snapshot(root: Path) -> dict[str, Any]:
    """Snapshot the repo's identity anchors. New commits never invalidate it;
    only unreachable/rewritten anchors do. ``reachable`` carries the full
    commit set (<= MAX_GIT_HISTORY) so callers can verify candidates without
    another git round-trip; it is never persisted."""
    snap: dict[str, Any] = {
        "state": "absent", "head": "", "root": "", "anchors": [],
        "count": 0, "remote": "", "shallow": False, "reachable": None,
    }
    info = _git_state(root)
    if info is None:
        # Inside a work tree but HEAD unborn -> empty repo, not "absent".
        if _git(root, "rev-parse", "--is-inside-work-tree") == "true":
            snap["state"] = "empty"
        return snap
    _, snap["shallow"], snap["head"], refname = info
    snap["state"] = "detached" if refname == "HEAD" else "ok"
    snap["remote"] = _git(root, "remote", "get-url", "origin") or ""
    roots = _git(root, "rev-list", "--max-parents=0", "HEAD")
    snap["root"] = (roots.splitlines() or [""])[0].strip() if roots else ""
    count_raw = _git(root, "rev-list", "--count", "HEAD")
    try:
        count = int(count_raw or "0")
    except ValueError:
        count = 0
    snap["count"] = count
    anchors: list[str] = []
    if count <= MAX_GIT_HISTORY:
        listing = _git(root, "rev-list", "HEAD") or ""
        commits = [line.strip() for line in listing.splitlines() if line.strip()]
        snap["count"] = len(commits)
        snap["reachable"] = set(commits)
        # rev-list is newest-first; anchors span the whole history
        for pos in _sample_positions(len(commits)):
            anchors.append(commits[pos])
    else:
        for pos in _sample_positions(count):
            skip = count - 1 - pos  # pos is oldest-indexed
            commit = _git(root, "rev-list", f"--skip={skip}", "--max-count=1", "HEAD")
            if commit:
                anchors.append(commit)
    if snap["root"] and snap["root"] not in anchors:
        anchors.append(snap["root"])
    snap["anchors"] = sorted(set(anchors))
    return snap


def _git_factor(stored: dict[str, Any], reachable: set[str] | None) -> str:
    """"evolved" / "rewritten" / "unavailable" from a precomputed reachable set."""
    anchors = stored.get("anchors") or []
    state = stored.get("state") or ""
    if not anchors or state in ("", "absent", "empty"):
        return "unavailable"
    if reachable is None:
        return "unavailable"
    return "evolved" if all(a in reachable for a in anchors) else "rewritten"


def git_verify(root: Path, stored: dict[str, Any]) -> str:
    """""evolved" (all anchors still ancestors), "rewritten" (an anchor is not),
    or "unavailable" (cannot decide: no git now, shallow, no stored anchors)."""
    return _git_factor(stored, _reachable_set(root))


# ---------------------------------------------------------------------------
# projects table (global, like agents/remotes/upstream)
# ---------------------------------------------------------------------------


def _ensure_projects_table(conn) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS projects ("
        "alias TEXT PRIMARY KEY, current_path TEXT NOT NULL, "
        "registration_path TEXT NOT NULL, "
        "manifest_hash TEXT NOT NULL DEFAULT '', anchor_hash TEXT NOT NULL DEFAULT '', "
        "deep_hash TEXT NOT NULL DEFAULT '', "
        "head_at_reg TEXT NOT NULL DEFAULT '', root_commit TEXT NOT NULL DEFAULT '', "
        "git_anchors TEXT NOT NULL DEFAULT '[]', commit_count_reg INTEGER NOT NULL DEFAULT 0, "
        "git_remote TEXT NOT NULL DEFAULT '', git_state TEXT NOT NULL DEFAULT '', "
        "fingerprint_version INTEGER NOT NULL DEFAULT 1, "
        "registered_at TEXT NOT NULL, last_verified_at TEXT NOT NULL DEFAULT '', "
        "verification_status TEXT NOT NULL DEFAULT 'unverified', "
        "known_locations TEXT NOT NULL DEFAULT '[]', identity_notes TEXT NOT NULL DEFAULT '[]')"
    )
    conn.commit()


def _connect():
    conn = db_connect()
    _ensure_projects_table(conn)
    return conn


def _row_to_project(row) -> dict[str, Any]:
    keys = [
        "alias", "current_path", "registration_path", "manifest_hash", "anchor_hash",
        "deep_hash", "head_at_reg", "root_commit", "git_anchors", "commit_count_reg",
        "git_remote", "git_state", "fingerprint_version", "registered_at",
        "last_verified_at", "verification_status", "known_locations", "identity_notes",
    ]
    data = dict(zip(keys, row))
    data["git_anchors"] = _load_json(data["git_anchors"], [])
    data["known_locations"] = _load_json(data["known_locations"], [])
    data["identity_notes"] = _load_json(data["identity_notes"], [])
    return data


def projects_all() -> list[dict[str, Any]]:
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT alias, current_path, registration_path, manifest_hash, anchor_hash, "
            "deep_hash, head_at_reg, root_commit, git_anchors, commit_count_reg, "
            "git_remote, git_state, fingerprint_version, registered_at, last_verified_at, "
            "verification_status, known_locations, identity_notes FROM projects"
        ).fetchall()
        return [_row_to_project(r) for r in rows]
    finally:
        conn.close()


def _find_by_path(records: list[dict[str, Any]], path: Path) -> dict[str, Any] | None:
    target = _norm(path)
    for rec in records:
        if _norm(rec["current_path"]) == target:
            return rec
        if any(_norm(loc) == target for loc in rec["known_locations"]):
            return rec
    return None


def project_by_path(path: Path) -> dict[str, Any] | None:
    return _find_by_path(projects_all(), path)


def _insert_project(rec: dict[str, Any]) -> None:
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO projects (alias, current_path, registration_path, manifest_hash, "
            "anchor_hash, deep_hash, head_at_reg, root_commit, git_anchors, commit_count_reg, "
            "git_remote, git_state, fingerprint_version, registered_at, last_verified_at, "
            "verification_status, known_locations, identity_notes) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rec["alias"], rec["current_path"], rec["registration_path"],
             rec["manifest_hash"], rec["anchor_hash"], rec["deep_hash"],
             rec["head_at_reg"], rec["root_commit"], json.dumps(rec["git_anchors"]),
             rec["commit_count_reg"], rec["git_remote"], rec["git_state"],
             FP_VERSION, rec["registered_at"], rec.get("last_verified_at", ""),
             rec.get("verification_status", "confirmed"),
             json.dumps(rec.get("known_locations", [])),
             json.dumps(rec.get("identity_notes", []))),
        )
        conn.commit()
    finally:
        conn.close()


def _update_project(alias: str, **fields: Any) -> None:
    if not fields:
        return
    for key in ("git_anchors", "known_locations", "identity_notes"):
        if key in fields and not isinstance(fields[key], str):
            fields[key] = json.dumps(fields[key])
    cols = ", ".join(f"{k} = ?" for k in fields)
    conn = _connect()
    try:
        conn.execute(f"UPDATE projects SET {cols} WHERE alias = ?",
                     (*fields.values(), alias))
        conn.commit()
    finally:
        conn.close()


def project_delete(alias: str) -> bool:
    conn = _connect()
    try:
        cur = conn.execute("DELETE FROM projects WHERE alias = ?", (alias,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def _alias_base(path: Path) -> str:
    name = path.name.strip() or "project"
    cleaned = "".join(c if (c.isalnum() or c in "-_.") else "-" for c in name).strip("-.")
    return cleaned or "project"


def _unique_alias(path: Path) -> str:
    base = _alias_base(path)
    existing = {p["alias"] for p in projects_all()}
    if base not in existing:
        return base
    n = 2
    while f"{base}-{n}" in existing:
        n += 1
    return f"{base}-{n}"


# ---------------------------------------------------------------------------
# confidence model
# ---------------------------------------------------------------------------

CONFIRMED, LIKELY, SUSPECT, WEAK = "confirmed", "likely", "suspect", "weak"


def _fs_status(stored: dict[str, Any], current: dict[str, Any]) -> str:
    if (stored.get("manifest_hash") == current["manifest_hash"]
            and stored.get("anchor_hash") == current["anchor_hash"]):
        return "match"
    if stored.get("anchor_hash") and stored["anchor_hash"] == current["anchor_hash"]:
        return "anchors-only"   # identity anchors survived; tree evolved
    return "changed"


def _confidence(fs: str, git: str) -> str:
    if fs == "match" and git == "evolved":
        return CONFIRMED
    if fs == "anchors-only" and git == "evolved":
        return LIKELY                        # identity anchors + history survived; tree evolved
    if fs == "match":                       # git rewritten/unavailable
        return LIKELY
    if git == "evolved":                    # fs changed, git survived
        return SUSPECT
    return WEAK                             # both moved, or git unusable


# ---------------------------------------------------------------------------
# identification & registration
# ---------------------------------------------------------------------------


def _fingerprint(path: Path) -> dict[str, Any]:
    fs = fs_fingerprint(path)
    git = git_snapshot(path)
    return {"fs": fs, "git": git}


def _register(path: Path, fp: dict[str, Any], *, status: str = "confirmed") -> dict[str, Any]:
    alias = _unique_alias(path)
    now = _now()
    rec = {
        "alias": alias,
        "current_path": str(path),
        "registration_path": str(path),
        "manifest_hash": fp["fs"]["manifest_hash"],
        "anchor_hash": fp["fs"]["anchor_hash"],
        "deep_hash": "",
        "head_at_reg": fp["git"]["head"],
        "root_commit": fp["git"]["root"],
        "git_anchors": fp["git"]["anchors"],
        "commit_count_reg": fp["git"]["count"],
        "git_remote": fp["git"]["remote"],
        "git_state": fp["git"]["state"],
        "registered_at": now,
        "last_verified_at": now,
        "verification_status": status,
        "known_locations": [str(path)],
        "identity_notes": [],
    }
    _insert_project(rec)
    return rec


def _touch_verified(alias: str) -> None:
    _update_project(alias, last_verified_at=_now())


def _stored_fp(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "manifest_hash": rec["manifest_hash"],
        "anchor_hash": rec["anchor_hash"],
        "anchors": rec["git_anchors"],
        "state": rec["git_state"],
    }


def _compare_candidate(rec: dict[str, Any], fp: dict[str, Any],
                       reachable: set[str] | None) -> tuple[str, str]:
    """Return (tier, detail) for a registered project vs a fresh fingerprint.
    ``reachable`` is the path's commit set, computed once for all candidates."""
    fs = _fs_status(_stored_fp(rec), fp["fs"])
    git = _git_factor(_stored_fp(rec), reachable)
    return _confidence(fs, git), f"fs={fs} git={git}"


# ---------------------------------------------------------------------------
# interactive prompts (only on a real terminal; otherwise callers must cope)
# ---------------------------------------------------------------------------


def _ask_yes_no(question: str, default: bool = False) -> bool | None:
    suffix = "[Y/n]" if default else "[y/N]"
    try:
        answer = input(f"{question} {suffix} ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return None
    if not answer:
        return default
    return answer in ("y", "yes")


def _choose(prompt: str, options: Sequence[str]) -> str | None:
    try:
        for i, opt in enumerate(options, 1):
            print(f"  {i}) {opt}")
        answer = input(f"{prompt} [1-{len(options)}] ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if answer.isdigit() and 1 <= int(answer) <= len(options):
        return options[int(answer) - 1]
    return None


# ---------------------------------------------------------------------------
# public resolution API
# ---------------------------------------------------------------------------


def resolve_project_path(raw: str, *, no_aliasing: bool = False,
                         registry: Path | None = None) -> Path:
    """Resolve an ``--into`` argument: literal path, project alias, or a
    fingerprinted registration/identification of an existing directory."""
    if no_aliasing:
        return _literal(raw)
    text = raw.strip()
    # Clearly-a-path inputs (separators, dots, drives, UNC, ~) never hit the
    # alias table; only bare names do.
    looks_like_path = (
        any(sep in text for sep in ("/", "\\"))
        or text in (".", "..")
        or text.startswith(("~", "/"))
        or (len(text) >= 2 and text[1] == ":")
    )
    candidate = Path(text).expanduser()
    if candidate.exists() and candidate.is_dir():
        if registry is not None and (same_path(candidate, registry)
                                     or _is_under(candidate, registry)):
            return _literal(raw)
        return _identify_or_register(candidate.resolve(), registry)
    if looks_like_path:
        return _literal(raw)
    # Bare name: exact alias first.
    all_projects = projects_all()
    rec = next((p for p in all_projects if p["alias"] == text), None)
    if rec is not None:
        target = Path(rec["current_path"])
        if target.exists():
            _maybe_verify_alias(rec, target)
            return target
        # Alias matched but its directory is gone: never fall through to a
        # literal path — that would create <cwd>/<alias> (possibly inside the
        # registry itself). The project must be re-registered explicitly.
        raise ManagerError(
            f"registered project '{rec['alias']}' points at missing path "
            f"{target}. Re-register it by passing its current location as a "
            "full --into path.")
    # Suffix/case-insensitive alias candidates.
    low = text.lower()
    matches = [p for p in all_projects
               if p["alias"].lower() == low
               or Path(p["current_path"]).name.lower() == low]
    live = [p for p in matches if Path(p["current_path"]).exists()]
    if len(live) == 1:
        rec = live[0]
        display_info(f"[alias] '{text}' -> '{rec['alias']}' ({rec['current_path']})")
        return Path(rec["current_path"])
    if len(live) > 1:
        options = [f"{p['alias']} -> {p['current_path']}" for p in live]
        pick = _choose(f"[alias] '{text}' is ambiguous:", options)
        if pick:
            rec = next(p for p in live if f"{p['alias']} -> {p['current_path']}" == pick)
            return Path(rec["current_path"])
        raise ManagerError(
            f"--into '{text}' matches {len(live)} registered projects: "
            + "; ".join(p["alias"] for p in live)
            + ". Use the full path or the exact alias.")
    # Unknown bare name: never invent a relative directory — a typo'd alias
    # must not silently create <cwd>/<name> (or a dir inside the registry).
    # An existing directory still works as an explicit relative path; to
    # create a new one, use a path with a separator ('./name', 'dir/name').
    if candidate.exists():
        display_warn(f"[alias] no registered project '{text}'; "
                     "using the existing directory literally")
        return _literal(raw)
    aliases = ", ".join(sorted(p["alias"] for p in all_projects)) or "none"
    raise ManagerError(
        f"--into '{text}': no registered project alias and no directory "
        f"'{candidate}' exists. Registered aliases: {aliases}. "
        "Pass a full path, or './name' for a relative directory.")


def _literal(raw: str) -> Path:
    path = Path(raw).expanduser()
    if path.exists() and not path.is_dir():
        raise ManagerError(f"--into path is not a directory: {path}")
    return path.resolve()


def _is_under(child: Path, parent: Path) -> bool:
    try:
        return os.path.commonpath([_norm(child), _norm(parent)]) == _norm(parent)
    except ValueError:
        return False


def _maybe_verify_alias(rec: dict[str, Any], target: Path) -> None:
    """Cheap sanity check on an exact-alias hit: warn on git rewrite."""
    git = git_verify(target, _stored_fp(rec))
    if git == "rewritten":
        display_warn(f"[alias] git history of '{rec['alias']}' appears rewritten "
                     "(rebase/amend?) since registration — alias kept, baseline unchanged")
        _offer_git_rebaseline(rec, target)
    elif git == "evolved":
        _touch_verified(rec["alias"])


def _offer_git_rebaseline(rec: dict[str, Any], path: Path) -> None:
    answer = _ask_yes_no(
        f"Update '{rec['alias']}'s git baseline to the rewritten history?", default=False)
    if answer:
        snap = git_snapshot(path)
        notes = rec.get("identity_notes", [])
        notes.append({
            "type": "git-rewrite", "at": _now(),
            "old_anchors": rec.get("git_anchors", []),
            "old_head": rec.get("head_at_reg", ""),
            "user_confirmed": True,
        })
        _update_project(
            rec["alias"],
            head_at_reg=snap["head"], root_commit=snap["root"],
            git_anchors=snap["anchors"], commit_count_reg=snap["count"],
            git_remote=snap["remote"], git_state=snap["state"],
            identity_notes=notes, last_verified_at=_now(),
            verification_status="confirmed",
        )
        display_info(f"[alias] '{rec['alias']}' git baseline updated; alias preserved")


def _identify_or_register(path: Path, registry: Path | None) -> Path:
    """Existing directory: match a registered project or register a new one."""
    fp = _fingerprint(path)
    if fp["fs"]["file_count"] < MIN_PROJECT_FILES:
        return path  # too small to fingerprint reliably — literal use only

    # One reachable-commit set serves every git-factor check below; the
    # snapshot already carries it for histories <= MAX_GIT_HISTORY.
    git_info = fp["git"]
    reachable = git_info.get("reachable")
    if reachable is None and git_info.get("state") in ("ok", "detached"):
        reachable = _reachable_set(path)  # huge history: fetch once, not per candidate

    all_projects = projects_all()  # one fetch serves lookup + candidate scan
    rec = _find_by_path(all_projects, path)
    if rec is not None:
        # Known path (current or previous location). Verify factors.
        fs = _fs_status(_stored_fp(rec), fp["fs"])
        git = _git_factor(_stored_fp(rec), reachable)
        tier = _confidence(fs, git)
        if _norm(path) != _norm(rec["current_path"]):
            # path is a previous location -> the project moved (or was copied back)
            answer = _ask_yes_no(
                f"'{path}' matches registered project '{rec['alias']}' "
                f"(was {rec['current_path']}). Is this a move?", default=True)
            if answer is True:
                _update_project(rec["alias"], current_path=str(path),
                                last_verified_at=_now(), verification_status="confirmed")
                display_info(f"[alias] '{rec['alias']}' relocated -> {path}")
                return path
            if answer is None:
                display_warn(f"[alias] '{path}' resembles '{rec['alias']}' but is not "
                             "its current location; using it literally (no registry change)")
                return path
            return path  # user said no -> literal
        # current path: routine verification
        if git == "rewritten":
            display_warn(f"[alias] git history of '{rec['alias']}' appears rewritten "
                         "(rebase/amend?) — alias kept, baseline unchanged")
            _offer_git_rebaseline(rec, path)
        elif tier == CONFIRMED:
            _touch_verified(rec["alias"])
        elif tier != CONFIRMED:
            _update_project(rec["alias"], verification_status=tier,
                            last_verified_at=_now())
        return path

    # Unknown directory: compare against every registered project.
    best: tuple[str, dict[str, Any], str] | None = None
    for cand in all_projects:
        # Missing current_path is NOT a reason to skip: a vanished location is
        # exactly the relocation case this comparison exists to detect.
        tier, detail = _compare_candidate(cand, {**fp, "path": str(path)}, reachable)
        order = {CONFIRMED: 0, LIKELY: 1, SUSPECT: 2, WEAK: 3}
        if best is None or order[tier] < order[best[0]]:
            best = (tier, cand, detail)
    if best is not None and best[0] in (CONFIRMED, LIKELY):
        tier, cand, _ = best
        old = Path(cand["current_path"])
        old_alive = old.exists() and not same_path(old, path)
        if not old_alive:
            # Old location is gone and at least the identity anchors + git
            # history survived: same project, relocated (and possibly evolved).
            locations = list(cand.get("known_locations", []))
            if str(old) not in locations:
                locations.append(str(old))
            _update_project(cand["alias"], current_path=str(path),
                            known_locations=locations, last_verified_at=_now(),
                            verification_status="confirmed" if tier == CONFIRMED else "likely")
            display_info(f"[alias] '{cand['alias']}' relocated {old} -> {path}")
            return path
        # Old path still exists: a CONFIRMED match means a copy, not a move.
        answer = _ask_yes_no(
            f"[alias] '{path}' looks like registered project '{cand['alias']}' "
            "but its previous location still exists — this may be a copy. "
            "Register it as a separate project?", default=True)
        if answer is False:
            display_info(f"[alias] '{path}' left unregistered; using it literally")
            return path
        display_warn(f"[alias] '{path}' matches '{cand['alias']}' but the "
                     "original still exists; left as a separate directory")
    elif best is not None and best[0] == SUSPECT:
        _, cand, _ = best
        display_warn(f"[alias] '{path}' weakly resembles '{cand['alias']}'; "
                     "registering as a new project")

    rec = _register(path, fp)
    display_info(f"[alias] registered project '{rec['alias']}' -> {path}")
    return path


# ---------------------------------------------------------------------------
# projects CLI
# ---------------------------------------------------------------------------


def cmd_projects(args) -> int:
    action = getattr(args, "action", "list") or "list"
    if action == "forget":
        alias = getattr(args, "alias", "") or ""
        if not alias or not project_delete(alias):
            display_error(f"no registered project '{alias}'")
            return 1
        display_info(f"[alias] forgot project '{alias}'")
        return 0
    rows = [[p["alias"], p["current_path"], p["git_state"] or "-",
             p["verification_status"], p["registered_at"]]
            for p in sorted(projects_all(), key=lambda p: p["alias"].lower())]
    if not rows:
        display_info("no registered projects")
        return 0
    from .display import display_table
    display_table(["Alias", "Path", "Git", "Status", "Registered"], rows,
                  title=f"{len(rows)} registered project(s)", always=True)
    return 0

"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from pathlib import Path
from datetime import datetime
import json
import os
import sqlite3
import sys

# ---------------------------------------------------------------------------
# state database (single SQLite file in the OS platform data dir)
# ---------------------------------------------------------------------------


def platform_data_dir() -> Path:
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / DB_APP_DIR


def db_path() -> Path:
    override = os.environ.get("MANAGER_DB")
    if override:
        return Path(override).expanduser()
    return platform_data_dir() / DB_FILE_NAME


def db_connect() -> sqlite3.Connection:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS kv ("
            "registry TEXT NOT NULL, store TEXT NOT NULL, data TEXT NOT NULL, "
            "updated_at TEXT NOT NULL, PRIMARY KEY (registry, store))"
        )
        _ensure_agents_table(conn)
        _ensure_agent_aliases_table(conn)
        _ensure_remotes_table(conn)
        _ensure_upstream_table(conn)
    except sqlite3.Error:
        conn.close()
        raise
    return conn


def _ensure_agents_table(conn: sqlite3.Connection) -> None:
    """Create the agents table and seed the built-in defaults once per name.
    Rows (including removal tombstones) survive later calls, so a removed
    default is never resurrected behind the user's back. The CLI calls these
    rows "targets"; the table keeps its original name for compatibility."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS agents ("
        "name TEXT PRIMARY KEY, skill_dir TEXT NOT NULL, "
        "md_paths TEXT NOT NULL DEFAULT '[]', "
        "origin TEXT NOT NULL DEFAULT 'seed', updated_at TEXT NOT NULL)"
    )
    now = datetime.now().isoformat(timespec="seconds")
    for name, subdir in AGENT_SKILL_SUBDIRS.items():
        mds = json.dumps([p.as_posix() for p in AGENT_MD_SUBDIRS.get(name, [])])
        conn.execute(
            "INSERT OR IGNORE INTO agents (name, skill_dir, md_paths, origin, updated_at) "
            "VALUES (?, ?, ?, 'seed', ?)",
            (name, subdir.as_posix(), mds, now),
        )
    conn.commit()


def _ensure_agent_aliases_table(conn: sqlite3.Connection) -> None:
    """User-defined short names for targets: alias -> target name. An alias
    may never equal a target name, another alias, a built-in alias key or a
    command name (enforced in agent_alias_set)."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS agent_aliases ("
        "alias TEXT PRIMARY KEY, target TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    conn.commit()


def _ensure_remotes_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS remotes ("
        "name TEXT PRIMARY KEY, url TEXT NOT NULL, subpath TEXT NOT NULL DEFAULT '', "
        "ref TEXT NOT NULL DEFAULT '', head TEXT NOT NULL DEFAULT '', "
        "added_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.commit()


def _ensure_upstream_table(conn: sqlite3.Connection) -> None:
    """Per-skill provenance: which git repo (and folder inside it) a locally
    installed skill came from, plus the fingerprints recorded at the last
    sync. Keyed by the skill's folder name."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS upstream ("
        "skill TEXT PRIMARY KEY, url TEXT NOT NULL, remote TEXT NOT NULL, "
        "subpath TEXT NOT NULL DEFAULT '', skill_dir TEXT NOT NULL DEFAULT '', "
        "ref TEXT NOT NULL DEFAULT '', head TEXT NOT NULL DEFAULT '', "
        "local TEXT NOT NULL DEFAULT '', local_fp TEXT NOT NULL DEFAULT '', "
        "upstream_fp TEXT NOT NULL DEFAULT '', linked_at TEXT NOT NULL, "
        "checked_at TEXT NOT NULL)"
    )
    conn.commit()


def _registry_key(registry: Path) -> str:
    return os.path.normcase(os.path.abspath(str(registry)))


def kv_get(registry: Path, store: str) -> Any | None:
    """Read one store blob; a legacy JSON file is imported (and then removed)."""
    conn = db_connect()
    try:
        row = conn.execute(
            "SELECT data FROM kv WHERE registry = ? AND store = ?",
            (_registry_key(registry), store),
        ).fetchone()
        if row is not None:
            try:
                return json.loads(row[0])
            except json.JSONDecodeError:
                return None
    finally:
        conn.close()
    legacy = registry / LEGACY_STORE_FILES.get(store, "")
    if not LEGACY_STORE_FILES.get(store) or not legacy.is_file():
        return None
    try:
        data = json.loads(legacy.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, dict):
        kv_set(registry, store, data)
        try:
            legacy.unlink()
        except OSError:
            pass
        return data
    return None


def kv_set(registry: Path, store: str, data: Any) -> None:
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO kv (registry, store, data, updated_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(registry, store) DO UPDATE SET data = excluded.data, "
            "updated_at = excluded.updated_at",
            (_registry_key(registry), store, json.dumps(data, indent=2, sort_keys=True),
             datetime.now().isoformat(timespec="seconds")),
        )
        conn.commit()
    finally:
        conn.close()


from .constants import (
    AGENT_MD_SUBDIRS,
    AGENT_SKILL_SUBDIRS,
    DB_APP_DIR,
    DB_FILE_NAME,
    LEGACY_STORE_FILES,
)


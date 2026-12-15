"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from typing import Any, Callable, Iterable, Literal, Sequence
from pathlib import Path
from datetime import datetime

# ---------------------------------------------------------------------------
# install index: where `--into` placed skills (links included, once lost)
# ---------------------------------------------------------------------------


def load_installs(registry: Path) -> dict[str, Any]:
    data = kv_get(registry, "installs")
    if not isinstance(data, dict):
        return {"version": 1, "into": {}}
    if not isinstance(data.get("into"), dict):
        data["into"] = {}
    return data


def record_install(registry: Path, target: Path, source: Path, mode: str, project: Path) -> None:
    data = load_installs(registry)
    data.setdefault("into", {})[_key(target)] = {
        "skill": target.name,
        "target": str(target),
        "source": str(source),
        "mode": mode,
        "project": str(project),
        "installed_at": datetime.now().isoformat(timespec="seconds"),
    }
    kv_set(registry, "installs", data)


def prune_installs(registry: Path) -> list[str]:
    """Drop index rows whose target path no longer exists. Returns removed keys."""
    data = load_installs(registry)
    into = data.setdefault("into", {})
    removed = [key for key, entry in into.items()
               if not Path(entry.get("target", "")).exists()
               and not is_link_like(Path(entry.get("target", "")))]
    for key in removed:
        del into[key]
    if removed:
        kv_set(registry, "installs", data)
    return removed


from .copies import _key
from .store import kv_get, kv_set
from .upstream import is_link_like


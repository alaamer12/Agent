"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

# ---------------------------------------------------------------------------
# optional dependencies
# ---------------------------------------------------------------------------

try:  # rich gives colour, boxes and wrapping; everything works without it
    from rich import box as rich_box
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.rule import Rule
    from rich.table import Table
    from rich.text import Text

    RICH_AVAILABLE = True
except Exception:  # pragma: no cover - exercised only without rich
    Console = None  # type: ignore[assignment]
    Panel = None  # type: ignore[assignment]
    Rule = None  # type: ignore[assignment]
    Table = None  # type: ignore[assignment]
    Text = None  # type: ignore[assignment]
    rich_box = None  # type: ignore[assignment]
    RICH_AVAILABLE = False
    Live = None  # type: ignore[assignment]

try:  # PyYAML parses every frontmatter shape correctly; fallback is minimal
    import yaml
except Exception:  # pragma: no cover
    yaml = None  # type: ignore[assignment]




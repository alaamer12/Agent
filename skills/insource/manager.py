#!/usr/bin/env python3
"""Unified skill and target manager for the insource registry.

The implementation lives in the ``_Scripts/manager/`` package; this file is
the entry point and compatibility shim so ``python manager.py ...`` and
``import manager`` keep working unchanged.

Commands
--------
    python manager.py skill <name> ...     link/copy skills (default command)
    python manager.py interactive          checklist TUI: pick which skills stay installed
    python manager.py instructions         deploy _Resources/AGENTS.md to target instruction files
    python manager.py targets              list or register code-agent locations
    python manager.py lint                 validate metadata, orphan files, absolute paths, and sync
    python manager.py viber                install every skill the Viber lifecycle uses
    python manager.py crossreference       discover directed mentions between skills
    python manager.py upstream             track the git repo a local skill came from
    python manager.py git                  search git history for skills; --restore recovers them
    python manager.py specs <docs-root>    validate Spec Grammar frontmatter & cross-lens blast radius

The default command is ``skill``, so ``python manager.py avatar`` and
``python manager.py skill avatar`` are equivalent.

Skill names resolve by their bare folder name, no matter how deep the skill
sits: ``python manager.py skill update`` finds ``Groups/Code/update``. A path
tail (``Code/update``) also works, the current folder wins over the registry,
and a name that matches two folders is reported with both instead of guessed.
A single clear typo (``updte``) is corrected with a printed note; otherwise the
closest names are offered.

Skills link into each target's global skill directory by default. ``--into``
redirects them into a local project instead. ``--copy`` copies instead of
linking and records a source path plus fingerprints so every later run can
report whether the copy is still in sync.

Examples
--------
    python manager.py skill avatar
    python manager.py avatar mine --targets opencode,gemini
    python manager.py skill --all --lock
    python manager.py skill avatar --into ./my-project
    python manager.py skill avatar --into ./my-project --copy
    python manager.py skill --refresh
    python manager.py instructions --copy --targets claude,opencode
    python manager.py targets --register claude --skills-dir ~/.claude/skills
    python manager.py lint --strict
    python manager.py viber --into ./my-project --copy

The legacy command names ``agent`` and ``agents`` still work as aliases for
``instructions`` and ``targets``.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _Scripts.manager import *  # noqa: F401,F403
from _Scripts.manager import __version__  # noqa: F401
from _Scripts.manager.cli import main
from _Scripts.manager.interactive import (  # noqa: F401
    _checklist_lines,
    _pick_checkbox,
    _questionary,
)

if __name__ == "__main__":
    raise SystemExit(main())

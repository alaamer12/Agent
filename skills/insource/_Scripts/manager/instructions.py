"""Split from manager.py - see _Scripts/manager/ for the package layout."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import argparse

# ---------------------------------------------------------------------------
# instructions command
# ---------------------------------------------------------------------------


def cmd_instructions(args: argparse.Namespace, registry: Path) -> int:
    source = registry / AGENT_SOURCE
    if not source.is_file():
        raise ManagerError(f"source AGENTS.md not found at {source}")

    hard = bool(args.hard_copy or args.mode == "copy")
    agents = parse_agents(args.targets)
    rows: list[list[str]] = []
    counts: Counter[str] = Counter()
    failures = 0

    for agent in agents:
        for target in agent_md_targets(agent):
            status, detail = deploy_agent_file(
                source,
                target,
                hard=hard,
                force=args.force,
                registry=registry,
                dry_run=args.dry_run,
            )
            rows.append([agent, str(target), status, detail])
            counts[status] += 1
            if status == "failed":
                failures += 1

    display_table(["Target", "Instruction file", "Status", "Detail"], rows,
                  title="instruction deployment")
    display_counts(counts)
    return 1 if failures else 0


from .constants import AGENT_SOURCE, ManagerError
from .deploy import deploy_agent_file
from .display import display_counts, display_table
from .skills import parse_agents
from .targets import agent_md_targets


#!/usr/bin/env python3
"""
Unified Orchestrator for the Complete 6-Skill Clean Architecture Agentic Suite (76 Deterministic Rules).
Automatically discovers installed skill harnesses under `--skills-dir` and runs `check` or `map` in one pass.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

SUITE_HARNESSES: List[Tuple[str, str]] = [
    ("1/6 Core", "clean-arch-core/scripts/arch_harness.py"),
    ("2/6 Testing", "clean-arch-testing/scripts/test_harness.py"),
    ("3/6 Structure", "clean-arch-structure/scripts/structure_harness.py"),
    ("4/6 Details", "clean-arch-details/scripts/details_harness.py"),
    ("5/6 Boundaries", "clean-arch-boundaries/scripts/boundaries_harness.py"),
    ("6/6 Principles", "clean-arch-principles/scripts/principles_harness.py"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all 6 Clean Architecture Agentic Suite harnesses.")
    parser.add_argument("--root", required=True, help="Target repository root")
    parser.add_argument("--skills-dir", default=".", help="Directory containing the clean-arch-* skill folders")
    parser.add_argument("--mode", choices=["check", "map"], default="check")
    parser.add_argument("--changed-only", action="store_true")
    args = parser.parse_args()

    skills_dir = Path(args.skills_dir).resolve()
    repo_root = Path(args.root).resolve()
    failures = 0
    executed = 0

    for label, rel_script in SUITE_HARNESSES:
        script_path = skills_dir / rel_script
        if not script_path.exists():
            print(f"[SKIP] {label:<16} ({rel_script} not found under {skills_dir})")
            continue
        executed += 1
        cmd = [sys.executable, str(script_path), args.mode, "--root", str(repo_root)]
        if args.mode == "check" and args.changed_only:
            cmd.append("--changed-only")
        print(f"\n==================== {label} ({args.mode}) ====================")
        res = subprocess.run(cmd, check=False)
        if res.returncode != 0:
            failures += 1

    print(f"\n=== Clean Architecture Suite Summary: executed={executed}, failed={failures} ===")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

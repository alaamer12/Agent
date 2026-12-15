#!/usr/bin/env python3
# Install: cp assets/hooks/pre-commit-boundaries-check.py .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
"""Git pre-commit hook: run scripts/boundaries_harness.py check on changed files.

Part of the clean-architecture skill. Skips silently when the harness is not
installed; honors the BOUNDARIES_HARNESS_SCRIPT env override and
.boundaries-baseline.json.
"""
import os
import subprocess
import sys
from pathlib import Path

HARNESS_SCRIPT = os.environ.get("BOUNDARIES_HARNESS_SCRIPT", "scripts/boundaries_harness.py")
BASELINE_FILE = ".boundaries-baseline.json"


def main() -> int:
    if not Path(HARNESS_SCRIPT).is_file():
        print(f"INFO: {HARNESS_SCRIPT} not found; skipping Clean Architecture Boundaries check.")
        return 0
    cmd = [sys.executable, HARNESS_SCRIPT, "check", "--root", ".", "--changed-only"]
    if Path(BASELINE_FILE).is_file():
        cmd += ["--baseline", BASELINE_FILE]
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())

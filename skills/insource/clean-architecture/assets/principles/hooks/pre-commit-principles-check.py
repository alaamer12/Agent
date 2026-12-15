#!/usr/bin/env python3
# Install: cp assets/hooks/pre-commit-principles-check.py .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
"""Git pre-commit hook: run scripts/principles_harness.py check on changed files.

Part of the clean-architecture skill. Skips silently when the harness is not
installed; honors the PRINCIPLES_HARNESS_SCRIPT env override and
.principles-baseline.json.
"""
import os
import subprocess
import sys
from pathlib import Path

HARNESS_SCRIPT = os.environ.get("PRINCIPLES_HARNESS_SCRIPT", "scripts/principles_harness.py")
BASELINE_FILE = ".principles-baseline.json"


def main() -> int:
    if not Path(HARNESS_SCRIPT).is_file():
        print(f"INFO: {HARNESS_SCRIPT} not found; skipping Clean Architecture Principles check.")
        return 0
    cmd = [sys.executable, HARNESS_SCRIPT, "check", "--root", ".", "--changed-only"]
    if Path(BASELINE_FILE).is_file():
        cmd += ["--baseline", BASELINE_FILE]
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# Install: cp assets/hooks/pre-commit-test-check.py .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
"""Git pre-commit hook: verify-lock + check + audit-diff via scripts/test_harness.py.

Part of the clean-architecture skill. Skips silently when the harness is not
installed; honors the TEST_HARNESS_SCRIPT env override, .test-lock.json and
.test-arch-baseline.json.
"""
import os
import subprocess
import sys
from pathlib import Path

HARNESS_SCRIPT = os.environ.get("TEST_HARNESS_SCRIPT", "scripts/test_harness.py")
BASELINE_FILE = ".test-arch-baseline.json"
LOCK_FILE = ".test-lock.json"


def run(*args: str) -> int:
    return subprocess.call([sys.executable, HARNESS_SCRIPT, *args])


def main() -> int:
    if not Path(HARNESS_SCRIPT).is_file():
        print(f"INFO: {HARNESS_SCRIPT} not found; skipping Clean Architecture Test check.")
        return 0
    if Path(LOCK_FILE).is_file():
        code = run("verify-lock", "--root", ".", "--lock-file", LOCK_FILE)
        if code:
            return code
    cmd = ["check", "--root", ".", "--changed-only"]
    if Path(BASELINE_FILE).is_file():
        cmd += ["--baseline", BASELINE_FILE]
    code = run(*cmd)
    if code:
        return code
    return run("audit-diff", "--root", ".")


if __name__ == "__main__":
    sys.exit(main())

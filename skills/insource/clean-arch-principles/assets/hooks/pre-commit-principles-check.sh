#!/usr/bin/env sh
# Install: cp assets/hooks/pre-commit-principles-check.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
set -e

HARNESS_SCRIPT="${PRINCIPLES_HARNESS_SCRIPT:-scripts/principles_harness.py}"
BASELINE_FILE=".principles-baseline.json"

if [ ! -f "$HARNESS_SCRIPT" ]; then
  echo "INFO: $HARNESS_SCRIPT not found; skipping Clean Architecture Principles check."
  exit 0
fi

if [ -f "$BASELINE_FILE" ]; then
  python3 "$HARNESS_SCRIPT" check --root . --changed-only --baseline "$BASELINE_FILE"
else
  python3 "$HARNESS_SCRIPT" check --root . --changed-only
fi

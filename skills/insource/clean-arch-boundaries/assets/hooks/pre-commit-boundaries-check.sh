#!/usr/bin/env sh
# Install: cp assets/hooks/pre-commit-boundaries-check.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
set -e

HARNESS_SCRIPT="${BOUNDARIES_HARNESS_SCRIPT:-scripts/boundaries_harness.py}"
BASELINE_FILE=".boundaries-baseline.json"

if [ ! -f "$HARNESS_SCRIPT" ]; then
  echo "INFO: $HARNESS_SCRIPT not found; skipping Clean Architecture Boundaries check."
  exit 0
fi

if [ -f "$BASELINE_FILE" ]; then
  python3 "$HARNESS_SCRIPT" check --root . --changed-only --baseline "$BASELINE_FILE"
else
  python3 "$HARNESS_SCRIPT" check --root . --changed-only
fi

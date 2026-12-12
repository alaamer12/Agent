#!/usr/bin/env sh
# Install: cp assets/hooks/pre-commit-arch-check.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
set -e

HARNESS_SCRIPT="${ARCH_HARNESS_SCRIPT:-scripts/arch_harness.py}"
BASELINE_FILE=".arch-baseline.json"

if [ ! -f "$HARNESS_SCRIPT" ]; then
  echo "INFO: $HARNESS_SCRIPT not found; skipping Clean Architecture check."
  exit 0
fi

if [ -f "$BASELINE_FILE" ]; then
  python3 "$HARNESS_SCRIPT" check --root . --changed-only --baseline "$BASELINE_FILE"
else
  python3 "$HARNESS_SCRIPT" check --root . --changed-only
fi

#!/usr/bin/env sh
# Install: cp assets/hooks/pre-commit-test-check.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
set -e

HARNESS_SCRIPT="${TEST_HARNESS_SCRIPT:-scripts/test_harness.py}"
BASELINE_FILE=".test-arch-baseline.json"
LOCK_FILE=".test-lock.json"

if [ ! -f "$HARNESS_SCRIPT" ]; then
  echo "INFO: $HARNESS_SCRIPT not found; skipping Clean Architecture Test check."
  exit 0
fi

if [ -f "$LOCK_FILE" ]; then
  python3 "$HARNESS_SCRIPT" verify-lock --root . --lock-file "$LOCK_FILE"
fi

if [ -f "$BASELINE_FILE" ]; then
  python3 "$HARNESS_SCRIPT" check --root . --changed-only --baseline "$BASELINE_FILE"
else
  python3 "$HARNESS_SCRIPT" check --root . --changed-only
fi

python3 "$HARNESS_SCRIPT" audit-diff --root .

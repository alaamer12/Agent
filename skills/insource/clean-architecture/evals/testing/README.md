# Clean Architecture Testing (V3) - Evaluation & Self-Test Suite

Two complementary verification layers:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python suite validating:
   - `map` (Fake Drift + structural mirror ratio + lock status)
   - `lock` and `verify-lock` (SHA-256 tamper & deletion detection on tests, snapshots, and runner configs)
   - `pre_tool_test_guard.py` (PreToolUse exit code `2` hard-block on Edit/Write/Bash targeting locked files or `-u` snapshot updates)
   - All **12** deterministic `check` rules across Python and TypeScript + brownfield `--baseline` ratcheting + zero false positives
   - All **7** `audit-diff` reward-hacking signatures (including in-place mutated expected values, `it.only`, deleted test files, hardcoded prod fixtures, `__eq__` returning `True`, `except: pass`, and snapshot/config tampering)
2. **LLM Agent A/B Scenarios (`scenarios.md`):** Five progressive scenarios + 100-point rubric comparing Baseline vs. `clean-architecture` V3.

## Run Deterministic Self-Tests

```bash
python evals/testing/run_self_tests.py
```

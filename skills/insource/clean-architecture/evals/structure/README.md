# Clean Architecture Structure (V2 - Part 3 of 6) - Evaluation & Self-Test Suite

Contains two verification tiers:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python test suite verifying:
   - `map` (Screaming Score, Public Facades, Dowalil Visibility, Component Graph, CRP Single-Consumer Shared warning)
   - `metrics` (exact Robert C. Martin Part IV math: `Ca`, `Ce`, `I`, `Na/Nc`, `A`, `D = |A + I - 1|`, Zone of Pain, Zone of Uselessness, Non-Volatile Leaf exemption, SDP Edge Audit)
   - All **12** deterministic `check` rules across TypeScript & Python + brownfield `--baseline` ratcheting
   - Zero false positives on a clean Screaming Package-by-Component + Plugin repo
2. **LLM Agent A/B Scenarios (`scenarios.md`):** Five progressive scenarios + 100-point rubric comparing Baseline vs. `clean-architecture` V2.

## Run Deterministic Self-Tests

```bash
python evals/structure/run_self_tests.py
```

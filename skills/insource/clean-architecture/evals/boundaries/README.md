# Clean Architecture Boundaries (V2 - Part 5 of 6) - Evaluation & Self-Test Suite

Two verification tiers:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python test suite verifying:
   - `map` (Partial boundaries, Hidden Dynamic Coupling channels, Service/Table map, Risk score)
   - `coupling-audit` (detects Dynamic Identity shared DB, Dynamic Meaning/Execution Decoupling Theater, Hidden Magic String CoM, Static Cross-Service imports)
   - `inflection-audit` (`STAY_MODULAR_MONOLITH`, `SLIDE_DOWN_MERGE_TO_MONOLITH`, `DISTRIBUTED_MONOLITH_DECOUPLE_OR_MERGE`, `HEALTHY_BOUNDED_SERVICE`)
   - All **14** deterministic `check` rules across TypeScript, Python & Go + brownfield `--baseline` ratcheting
   - Zero false positives on clean Modular Monolith & clean Monorepo Multi-Service repos
2. **LLM Agent A/B Scenarios (`scenarios.md`):** Six progressive scenarios + 100-point rubric comparing Baseline vs. `clean-architecture` V2.

## Run Deterministic Self-Tests

```bash
python evals/boundaries/run_self_tests.py
```

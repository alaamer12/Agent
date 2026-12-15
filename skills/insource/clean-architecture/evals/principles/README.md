# Clean Architecture Principles (V2 Capstone - Part 6 of 6) - Evaluation & Self-Test Suite

Contains two verification tiers:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python test suite verifying:
   - `map` (Interface count, Fat ISP count, Mutable globals, OCP switches, Modern design smells, Max inheritance depth)
   - All **14** deterministic `check` rules across TypeScript & Python (10 Uncle Bob Paradigms/SOLID rules + 4 Modern Design rules: Law of Demeter, Sandi Metz Wrong Abstraction, CQS, Parse-Don't-Validate)
   - Brownfield `--write-baseline` / `--baseline` ratcheting
   - Zero false positives on a clean Immutable, Type-Driven, Deep-Module, CQS-Pure, CR-Only Event Store repo
2. **LLM Agent A/B Scenarios (`scenarios.md`):** Seven progressive scenarios (including Modern Design Laws & Ch. 15/33 Capstone) + 100-point rubric.

## Run Deterministic Self-Tests

```bash
python evals/principles/run_self_tests.py
```

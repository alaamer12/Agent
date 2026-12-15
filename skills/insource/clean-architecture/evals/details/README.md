# Clean Architecture Details (V2 - Part 4 of 6) - Evaluation & Self-Test Suite

Contains two verification tiers:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python test suite verifying:
   - `map` (External vendor blast radius, Tier-B C/C++ detection, lingering `spikes/` warning, `Main` roots, env/`#ifdef` counts)
   - `marriage-audit` (`DATED_CLEAN` vs. `DELIBERATE_MARRIAGE_ADR` vs. `ACCIDENTAL_MARRIAGE`)
   - All **16** deterministic `check` rules across TypeScript, Python, and C/C++ (10 Detail-Isolation rules + 6 bounded-safety (NASA/TigerStyle lineage as example rule-set) / Spike Hygiene rules)
   - Brownfield `--write-baseline` / `--baseline` ratcheting
   - Zero false positives on a cleanly sealed repo with bounded iterative loops, bounded recursion guards, Pure DI in `Main`, HAL/PAL, and a scoped Deliberate Marriage ADR
2. **LLM Agent A/B Scenarios (`scenarios.md`):** Six progressive scenarios + 100-point rubric comparing Baseline vs. `clean-architecture` V2.

## Run Deterministic Self-Tests

```bash
python evals/details/run_self_tests.py
```

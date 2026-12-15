# Clean Architecture Core (V2) - Evaluation & Verification Suite

This directory provides two levels of verification:

1. **Deterministic Harness Self-Tests (`run_self_tests.py`):** Executable Python test suite that validates every command and all 8 rules of `scripts/arch_harness.py` across synthetic TypeScript, Python, Go, Classic-Clean, Forward-Layers, and Brownfield Baseline Ratchet fixtures.
2. **LLM Agent A/B Evaluation Scenarios (`scenarios.md`):** Four progressive benchmark prompts with pass/fail criteria and a 100-point rubric so you can empirically measure how much `clean-architecture` improves Claude Code, Codex, Cursor, or Gemini CLI compared to baseline (no skill).

## Run Deterministic Self-Tests

```bash
python evals/core/run_self_tests.py
```

Expected output: all test cases print `PASS` and process exits with code `0`.

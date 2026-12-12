# Clean Architecture Agentic Suite (Parts 1-6) - Master Orchestration & CI Guide

All six skills share one zero-dependency Python 3 verification model (`map` / audits + `check --changed-only --baseline`) totaling **76 deterministic rules** + **7 reward-hacking diff cheats** + **SHA-256 test oracle lock** + **Part IV $I/A/D$ metrics** + **Marriage, Coupling & Inflection audits**.

## Quick Single-Command Execution (`run_all_clean_arch.py`)

```bash
# Run all installed Clean Architecture harnesses across your repo:
python3 assets/run_all_clean_arch.py --root . --skills-dir .skills --changed-only

# Or run a full feedforward map/audit across all 6 dimensions:
python3 assets/run_all_clean_arch.py --root . --skills-dir .skills --mode map
```

## Skill Routing Cheatsheet

- **Part 1 (`clean-arch-core`):** Circle 1/2/3 Dependency Rule, Stealth Leaks, Boundary DTOs, Policy & Level (8 rules)
- **Part 2 (`clean-arch-testing`):** Test Boundary, Humble Objects, Contract-Verified Fakes, SHA-256 Oracle Lock & Anti-Reward-Hacking (12 rules + 7 diff cheats)
- **Part 3 (`clean-arch-structure` V2):** Screaming Architecture, Actor SRP, REP/CCP/CRP, ADP/SDP/SAP $I/A/D$ Metrics, Plugin Immunity & Ch. 34 Encapsulation (12 rules)
- **Part 4 (`clean-arch-details` V2):** DB, Web Pendulum, Frameworks Date-Don't-Marry, LLM SDK Seal, Pure DI `Main`, Embedded HAL/PAL/OSAL, Spikes & NASA/TigerStyle Bounds (16 rules)
- **Part 5 (`clean-arch-boundaries` V2):** Balanced Coupling (Khononov + Connascence + Integrators/Disintegrators), Anti-Toxic-Decoupling, Partial Boundaries, Inflection Point & Services/Kitty Problem (14 rules)
- **Part 6 (`clean-arch-principles` V2):** Two Values, Keeping Options Open (Ch. 15), 3 Paradigms & Mutability, Architectural SOLID, Deep Modules, Wrong Abstraction, Parse-Don't-Validate, CQS, Demeter & Ch. 33 Video Sales (14 rules)

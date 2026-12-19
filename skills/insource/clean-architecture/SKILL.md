---
name: clean-architecture
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: "Enforces the complete Clean Architecture canon for AI coding agents across TypeScript, Python, Go, Rust, C#, Java, and C/C++ in six domains: dependency-rule boundaries and two-speed circles (core), the locked-oracle test boundary (testing), screaming components and ADP/SDP/SAP metrics (structure), details isolation with spikes and bounded safety constraints (details), balanced coupling and service economics (boundaries), and the principles canon - SOLID, mutability, deep modules, keeping options open (principles). Backed by six deterministic harnesses (76 rules), hooks, contracts, and evals. Use when scaffolding or refactoring services, reviewing PRs for architectural drift, designing test/component/boundary structure, or installing automated architecture checks. Not for CSS, naming, or throwaway scripts."
when_to_use: Scaffolding or modifying services, features, endpoints, or modules; refactoring fat controllers, ORM-coupled business logic, or fragile/mock-heavy tests; reviewing PRs or diffs for architectural drift; deciding coupling vs. decoupling, monolith vs. services, component placement, or where a detail (DB, web framework, vendor SDK, LLM SDK) belongs; designing test boundaries, Testing APIs, or Contract-Verified Fakes; auditing SOLID, mutability, deep-vs-shallow modules, or keeping options open; or installing automated architecture checks and hooks.
argument-hint: "[core|testing|structure|details|boundaries|principles] [target path or task]"
---

# Clean Architecture

Build and evolve systems where **business policy stays pure, volatility stays isolated, coupling stays balanced, details stay behind seams, tests stay honest, and architectural drift is caught mechanically before human review**.

**Out of scope:** Micro-level Clean Code hygiene (variable naming, formatting, comment phrasing). This skill governs **structural boundaries, coupling balance, and drift prevention**.

## The Six Domains

Each domain is a full method: triage gate, decision tree, plan gate, implementation rules, dual-sensor verification, anti-rationalization hard stops, and deep-dive references. Pick the domain(s) your task touches - most non-trivial work touches two or three.

| Domain | Owns | Playbook | Harness |
| :--- | :--- | :--- | :--- |
| **Core** | Two-Speed Clean Architecture: Functional Core / Imperative Shell, Circle 1-4 dependency rule, ports, stealth leaks, boundary DTOs | `references/core/playbook.md` | `scripts/arch_harness.py` (`init`, `map`, `check`: 8 rules) |
| **Testing** | Test Boundary (Ch. 28), Testing API, Humble Objects at all 4 boundaries, Contract-Verified Fakes, locked-oracle Red-Lock-Green workflow, anti-reward-hacking | `references/testing/playbook.md` | `scripts/test_harness.py` (`map`, `lock`, `verify-lock`, `check`, `audit-diff`: 12 rules + 7 diff cheats) + `scripts/pre_tool_test_guard.py` |
| **Structure** | Screaming Architecture, Actor-based SRP, REP/CCP/CRP cohesion, ADP/SDP/SAP coupling, $I/A/D$ Main Sequence metrics, plugin immunity, true encapsulation | `references/structure/playbook.md` | `scripts/structure_harness.py` (`map`, `metrics`, `check`: 12 rules) |
| **Details** | Database/Web/Frameworks Are Details, Date-Don't-Marry, LLM SDK isolation, Pure DI `Main`, HAL/PAL/OSAL, throwaway Spikes, bounded safety constraints (NASA/TigerStyle as worked example rule-sets) | `references/details/playbook.md` | `scripts/details_harness.py` (`map`, `marriage-audit`, `check`: 16 rules) |
| **Boundaries** | Balanced Coupling Doctrine (Khononov Strength x Distance x Volatility), Connascence diagnostics, Integrators vs. Disintegrators, Partial Boundaries, Inflection Point, Services economics | `references/boundaries/playbook.md` | `scripts/boundaries_harness.py` (`map`, `coupling-audit`, `inflection-audit`, `check`: 14 rules) |
| **Principles** | Two Values & Keeping Options Open, 3 Paradigms & Segregation of Mutability, Architectural SOLID, Deep Modules vs. Shallow Sprawl, Wrong Abstraction, Parse-Don't-Validate, CQS, Demeter, CUPID, Ch. 33 synthesis | `references/principles/playbook.md` | `scripts/principles_harness.py` (`map`, `check`: 14 rules) |

Deep-dive references live beside each playbook: `references/<domain>/0N-*.md` (read only the file relevant to your current decision).

## Shared Workflow (All Domains)

Every domain runs the same closed loop; the playbook defines its specifics:

1. **Map before touching code (Feedforward):** run the domain's `map` command against the target repo (`--root .`) so you plan against the real architecture, not guesses.
2. **5-line plan gate:** write the domain's short boundary/coupling/test/structure contract before editing. No plan, no edit.
3. **Implement idiomatically:** beat both slop poles - no shortcut leaks (ambient globals, ORM types in Core, business logic in adapters) and no cargo-cult ceremony (anemic mirror entities, single-impl `I*` interfaces, shallow pass-through wrappers).
4. **Verify with dual sensors:** the domain harness `check --changed-only` (computational) plus the playbook's inferential semantic rubric on `git diff`. Fix until exit code `0`.
5. **Steer:** when a drift pattern recurs, encode it in the domain contract (`*-contract.json`) or hooks - never just another paragraph of prose.

Fast-path exception shared by all domains: a small edit inside **1 existing file/layer** with **0 new imports, boundaries, or invariants** skips the ceremony - edit, run `check --changed-only`, run tests. One-off throwaway scripts (<1 week) opt out entirely.

## Picking Domains For A Task

- New feature / endpoint / service -> **core** + the domain owning the change (**structure** for placement, **details** if a vendor/DB/framework is involved, **testing** for the test plan).
- Refactor / PR review for architectural drift -> run the relevant `map` + `check`, then the playbook's inferential rubric.
- "Should these be coupled or split?" -> **boundaries** first; its verdict shapes what **structure** and **core** then enforce.
- Tests that feel fragile, mock-heavy, or cheatable -> **testing**.
- "Where does this code live / is this folder structure right?" -> **structure**.
- SOLID, mutability, deep-vs-shallow, keeping options open -> **principles**.
- Whole-repo sweep -> `python assets/run_all_clean_arch.py --root . --skills-dir <dir-containing-this-skill>` runs all six harnesses in one pass.

## Files Map

- `references/<domain>/playbook.md` - the domain's full method (triage, decision tree, gates, workflows, anti-rationalization table, reference index).
- `references/<domain>/0N-*.md` - deep dives; each playbook's Reference Map lists them with one-line summaries.
- `scripts/` - the six zero-dependency harnesses plus `pre_tool_test_guard.py` (PreToolUse hard-block for locked tests); all six import shared internals from `scripts/_harness_common.py` (deploy it alongside any copied harness). `run_all_clean_arch.py` lives in `assets/`.
- `assets/<domain>/` - per-domain starter contracts (`*-contract.default.json`), linter configs (dependency-cruiser, import-linter, Sheriff, Tach, Spring Modulith, ArchUnit, Stryker, mutmut), hook templates (`assets/<domain>/hooks/`), and planning templates (spike brief, marriage ADR, coupling matrix, actor-use-case matrix, suite orchestrator guide).
- `assets/run_all_clean_arch.py` - shared orchestrator that runs all six harnesses in one pass.
- `evals/<domain>/` - `scenarios.md` A/B benchmarks and `run_self_tests.py` harness self-tests per domain.

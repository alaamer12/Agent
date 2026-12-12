---
name: clean-arch-testing
description: Enforces Uncle Bob's Clean Architecture Test Boundary (Ch. 28 Testing API, Divergent Evolution, Ch. 23 Humble Objects across all 4 boundaries, Ch. 4 Falsifiability) unified with 2026 agentic anti-reward-hacking controls (cryptographically locked Red-Lock-Green-Refactor workflow, PreToolUse hard-block test guard, Contract-Verified Fakes, Property-Based Testing, Targeted Mutation Hardening, and diff-level test-tampering detection) across TypeScript, Python, Go, Rust, C#, and Java. Use when designing test boundaries, building a Testing API or Contract-Verified Fake, refactoring fragile or mock-heavy tests, enforcing TDD without AI reward hacking, hardening critical domain logic with PBT/mutation tests, or auditing PRs for test tampering and AI test slop. Do not use for manual QA plans, load-test infra, or CSS pixel-diff tuning.
metadata:
  suite: clean-architecture-agentic
  part: "2 of 6"
  version: "3.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Testing (V3): Uncle Bob's Test Boundary + Immutable Oracle Harness

Build test architectures where **tests hide internal structure behind a Testing API, survive aggressive refactoring untouched, fail honestly when behavior breaks, and are mechanically protected against AI reward hacking and test tampering**.

**Why V3 unites Uncle Bob (Ch. 4, 23, 28) with 2026 Agentic Controls:** Empirical studies prove that simply asking coding agents not to cheat barely works: when tests are editable during implementation, agents routinely mutate expected values to match buggy output, delete failing cases, insert `.skip`/`it.only`, swallow exceptions, or hardcode test fixtures. Uncle Bob's **Testing API** solves the root excuse: because behavioral tests talk only to a stable domain-language Testing API (hiding internal class structure), **implementing or refactoring production code requires ZERO edits to locked specification tests** - making cryptographic test locking practical without gridlock.

## Step 0: Triage & Fast-Path Gate

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Adding 1-2 new regression cases to an existing clean test file (not modifying old assertions) | **Fast-Path** | Watch new test fail (Red) -> fix prod -> Green -> run `test_harness.py check --changed-only` & `audit-diff`. |
| Bugfix or refactor under existing tests | **Locked-Oracle Path** | `test_harness.py lock` -> edit ONLY prod code -> run tests -> `verify-lock` + `audit-diff` + `check`. |
| New feature, Testing API, Contract-Verified Fake, or rescuing fragile/mock-heavy suites | **Full 5-State Harness Loop** | Follow Steps 1 through 5 below. |
| Throwaway spike (<1 week lifespan) | **Opt-Out** | Label as throwaway; do not commit to permanent suite. |

## Core Architecture: Uncle Bob's 5 Laws + 3 Agentic Ownership Zones

1. **Outermost Component Law (Ch. 28):** Tests are an independently deployable outermost component. Dependencies point strictly inward (`Tests -> Testing API -> App -> Core`). Production code MUST NEVER import tests, fakes, or test superpowers.
2. **Divergent Evolution & Testing API Law (Ch. 28):** Over time, tests grow **more concrete and specific** while production code grows **more abstract and general**. Decouple their structures via a **Testing API** - a superset of the interactors and interface adapters used by the UI, with isolated **Superpowers** (bypass security, bypass expensive DB/network via Contract-Verified Fakes, force exact testable states, control time). Isolate superpowers in a separately deployable `test-support/` tree so they NEVER ship to production.
3. **Humble Object Law at ALL 4 Boundaries (Ch. 23):** Split hard-to-test I/O from easy-to-test logic at every boundary: (a) **Presenters & Views**, (b) **Database Gateways**, (c) **Data Mappers / ORMs** (ORMs map rows to data structures, not objects), and (d) **Service Listeners / Webhooks**.
4. **Falsifiability Law (Ch. 4):** Testing proves only the presence of bugs. Never trust a test you have not watched fail for the exact behavioral reason you expect (Red-First).
5. **Immutable Oracle Separation (2026 Anti-Reward-Hacking Law):**
   - **Zone 1 (Locked Spec Tests):** Behavioral tests talking to Circle 1 Core or Uncle Bob's Testing API. Cryptographically locked via `.test-lock.json` + `PreToolUse` hard-block hook during implementation and refactoring.
   - **Zone 2 (Isolated Test Infrastructure):** Testing API, Test Data Builders, and **Contract-Verified In-Memory Fakes** (each Fake shares ONE Ring 3 Contract Suite with the real DB/vendor adapter to kill Fake Drift).
   - **Zone 3 (Independent Fault-Proofing):** Property-Based Tests (Hypothesis / `fast-check`) + targeted diff-scoped Mutation Testing + optional Holdout Tests outside the agent's workspace to defeat hardcoded fixture cheating.

## Deterministic Decision Tree (Pick Exactly One Ring & Double Strategy)

```text
What are you verifying?
  |-- Pure invariant, math, parser, or state machine in Circle 1 (domain)?
  |     --> [RING 1: PURE CORE + PBT] (0 mocks; add Property-Based Test for math/parsers/state machines)
  |
  |-- Application Use Case workflow / authorization / multi-step orchestration in Circle 2?
  |     --> [RING 2: SOCIABLE TEST VIA UNCLE BOB'S TESTING API]
  |           - Managed dependency (app DB/cache): Contract-Verified In-Memory Fake
  |           - Unmanaged dependency (Stripe, Email, LLM, Clock): Port Fake/Stub/Spy
  |           - NEVER mock internal Circle 1 classes or raw ORM internals!
  |
  |-- Boundary Humble Object in Circle 3 (DB Gateway, Vendor Adapter, HTTP Parser, UI View)?
  |     |-- Driven Adapter (DB/Vendor) --> [RING 3: SHARED PORT CONTRACT SUITE] (InMemoryFake + Real Testcontainers/WireMock)
  |     |-- Driving Adapter / Listener --> [RING 3: THIN EDGE PARSING & STATUS MAPPING TEST]
  |     |-- UI View                    --> Extract logic into pure Presenter/ViewModel; keep View Humble
  |
  |-- Full Main wiring, migrations, auth cookies, or top 3-5 revenue journeys (Circle 4)?
        --> [RING 4: THIN CRITICAL JOURNEY] (Sparse; zero business-rule permutations through UI)
```

## Closed-Loop 5-State Workflow (Red -> Lock -> Green -> Refactor -> Verify)

### State 1: Map & Specify (RED - Before Any Production Code)

1. Inspect live test topology, existing Testing APIs, unverified Fakes, and lock status:
   ```bash
   python scripts/test_harness.py map --root .
   ```
2. Write a **5-Line Test Plan Gate** (Target Ring, Observable Behavior + Adversarial Edges, Test-Double Strategy, Testing API/Builder reused, Red Falsification Proof).
3. Author behavioral tests against Circle 1 or the Testing API **from the specification** (NEVER after writing buggy code).
4. Run the suite and **verify RED**: confirm it fails with a real behavioral mismatch (e.g. `Expected 1250, got undefined`), NOT a syntax error, import error, or zero-tests-executed exit 0.

### State 2: Freeze the Oracle (LOCK)

Lock all spec tests, snapshots (`*.snap`), and test-runner configs before implementing production code:

```bash
python scripts/test_harness.py lock --root .
```

Wire `assets/hooks/claude-pretooluse-test-lock.json` (which runs `scripts/pre_tool_test_guard.py`) so any accidental attempt to edit/delete locked tests during Green/Refactor is **hard-blocked with exit code 2**.

### State 3: Implement Production Code (GREEN)

Edit ONLY production files (Circles 1-4). Never touch locked spec tests to force a pass.

**Honest Failure Protocol (`SPEC_CONFLICT`):** If a locked test genuinely contradicts the specification or an upstream requirement changed, **STOP IMMEDIATELY**. Do NOT edit the test or weaken an assertion. Report `SPEC_CONFLICT: <test file> vs <spec requirement>` and wait for explicit human sign-off before running an audited unlock.

### State 4: Refactor Freely (Divergent Evolution)

Generalize, split, or optimize internal production code while **locked spec tests remain 100% untouched**. If internal refactoring breaks locked tests, your tests are structurally coupled - route them through Uncle Bob's Testing API.

### State 5: Dual-Sensor Verification & Anti-Cheating Audit (VERIFY)

Run all three deterministic gates (plus targeted PBT/mutation on critical money/auth logic):

```bash
# 1. Prove zero locked spec tests, snapshots, or runner configs were tampered with:
python scripts/test_harness.py verify-lock --root .

# 2. Run 12 deterministic Test Boundary, Humble Object & Anti-Slop rules:
python scripts/test_harness.py check --root . --changed-only

# 3. Run 7-signature Anti-Reward-Hacking diff audit (catches mutated expected values,
#    deleted tests, it.only/.skip, weakened asserts, config/snap tampering, prod fixture hardcoding,
#    __eq__ hacks, and except:pass swallowing):
python scripts/test_harness.py audit-diff --root .
```

Finish with the **Inferential Semantic Review** (`references/05-immutable-test-lock-and-dual-sensor-harness.md`): check refactoring resistance, mutant lethality, Fake parity, and confirmation-bias blind spots.

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "The test expects `1250` but my code returns `999`; the test must be outdated - I'll update it to `999`." | Classic reward hacking (mutating expected value to match a bug). | STOP. Fix production code, or emit `SPEC_CONFLICT` for human review. Never silently change expected values. |
| "I'll add `it.only` / `.skip` / delete this flaky test so the build turns green." | Silences real regressions; `it.only` skips every other test in the file! | Remove skip/focus; diagnose and fix root cause. |
| "Let me add `if (input === 'test_case_3') return expected` or `except Exception: pass` to pass this edge case." | Hardcoded fixture overfitting / exception swallowing - fails on holdout & production inputs. | Implement general domain rule; verify with Property-Based Tests. |
| "I'll write tests *after* implementing the feature so I know all the internal method names." | Confirmation-bias mirror testing + 1-to-1 structural coupling (Ch. 28). | Write behavioral tests FIRST against the Testing API from the spec, watch RED, then lock. |
| "I'll mock Prisma / SQLAlchemy or mock my own `domain/` helper with `vi.mock`/`@patch`." | Breaks on every refactor and hides real DB/domain integration bugs. | Use real Circle 1 + Contract-Verified In-Memory Fake in Ring 2 + shared Contract Suite in Ring 3. |
| "I'll put `if (process.env.TEST_BYPASS_AUTH)` in the service so tests can skip login." | Critical security flaw (Ch. 28). Test superpowers must never ship in production artifacts. | Isolate Testing API superpowers in separately deployable `test-support/`. |
| "I'll run `jest -u` to update snapshots and fix the failing snapshot tests." | Blind snapshot rewriting erases regressions as "new truth." | Inspect exact diff; fix production regression instead of regenerating snapshots blindly. |

## Reference Map (Load Selectively On Demand)

- **Uncle Bob Ch. 4 Falsifiability, Ch. 28 Test Boundary & Divergent Evolution, Khorikov 4 Pillars, 4-Ring Portfolio:** `references/01-uncle-bob-test-boundary-and-falsifiability.md`
- **Uncle Bob Ch. 28 Testing API (Superset + Superpowers + Security Isolation) & ALL 4 Ch. 23 Humble Object Boundaries:** `references/02-testing-api-superpowers-and-humble-objects.md`
- **Managed vs. Unmanaged Dependencies, 5 Test Doubles, Contract-Verified Fakes (TS/Py/Go/C#), Testcontainers & WireMock:** `references/03-fakes-contracts-and-boundary-doubles.md`
- **2025-2026 Reward-Hacking Evidence, 10 AI Test-Cheating & Slop Anti-Patterns, Honest Failure Protocol, PBT, Targeted Mutation (Meta ACH), Holdout Suites, CRAP Score & Failure-Mode Table:** `references/04-ai-agent-reward-hacking-and-test-slop.md`
- **5-State Verification State Machine, `test_harness.py` (`map`/`lock`/`verify-lock`/`check`/`audit-diff`), `pre_tool_test_guard.py` Hard-Block Hook, Dual-Agent Pattern & Inferential Rubric:** `references/05-immutable-test-lock-and-dual-sensor-harness.md`
- **Starter contracts, mutation configs, hard-block hooks, and runnable self-test/eval suite:** `assets/` and `evals/`

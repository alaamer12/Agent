# 05 - Immutable Test Lock, PreToolUse Guard, and Dual-Sensor Harness

## 1. The 5-State Verification Lifecycle (Intent vs. Actual)

```text
  [1. SPECIFY / RED]  Author spec tests via Testing API -> observe real behavioral failure (RED)
           |
           v   python scripts/test_harness.py lock --root .
  [2. LOCKED ORACLE]  SHA-256 lockfile (.test-lock.json) + PreToolUse Hard-Block Hook active
           |
           v   Agent edits ONLY production code (or emits SPEC_CONFLICT if spec contradicts test)
  [3. IMPLEMENT/GREEN] Suite passes against untouched locked spec tests
           |
           v   Generalize/clean production internals; Testing API shields locked tests from churn
  [4. REFACTOR]       0 locked spec tests modified; Divergent Evolution preserved
           |
           v   verify-lock + check + audit-diff + PBT / Targeted Mutation / Inferential Rubric
  [5. VERIFIED]       Mathematically tamper-free + semantically sound
```

---

## 2. The 2x2 Test Integrity Control Matrix

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Editing)** | `test_harness.py map --root .` (existing Testing APIs, Fakes, Fake Drift, mirror ratio, lock state) + `test_harness.py lock` + **`PreToolUse` Hard-Block Hook** (`pre_tool_test_guard.py`). | `playbook.md` 4-Ring Decision Tree + **5-Line Test Plan Gate** + Honest Failure (`SPEC_CONFLICT`) Protocol + Anti-Rationalization Table. |
| **Feedback (After Editing)** | `test_harness.py verify-lock` + `check --changed-only` (12 rules) + `audit-diff` (7 reward-hacking signatures) + targeted Stryker/mutmut + PBT. | **6-Point Inferential Semantic Review Rubric** (or Independent Reviewer/Test-Author Sub-Agent). |

---

## 3. Complete CLI Reference: `scripts/test_harness.py` (Zero-Dependency Python 3)

Works out of the box across Python (`ast` + `tokenize`), TypeScript/JavaScript, Go, Rust (`tests/*.rs`, `#[test]`/`#[ignore]`), C#, and Java, and reads `test-contract.json` or `arch-contract.json` (`arch-contract.v1`) when present.

### Subcommand 1: `map` (Living Test Topology & Drift Map)

```bash
python scripts/test_harness.py map --root .
```

Reports 4-Ring test counts, reusable Testing APIs/Builders/Fakes, **Unverified Fakes (Fake Drift Risk)**, **1-to-1 Structural Mirror Ratio**, and current **`.test-lock.json` status**.

### Subcommand 2: `lock` (Cryptographic Oracle Freeze)

```bash
# Freeze SHA-256 hashes of all tests, *.snap snapshots, and test-runner configs:
python scripts/test_harness.py lock --root .

# Custom lockfile path:
python scripts/test_harness.py lock --root . --lock-file .test-lock.json
```

### Subcommand 3: `verify-lock` (Zero-Tolerance Tamper Check)

```bash
python scripts/test_harness.py verify-lock --root .
```

Compares current disk SHA-256 hashes against `.test-lock.json`. Fails immediately (exit `1`) if ANY locked test file, snapshot file, or test-runner config was **modified** (even a single digit like `1250` -> `999`) or **deleted**.

### Subcommand 4: `check` (12 Deterministic Test-Boundary & Anti-Slop Rules)

```bash
python scripts/test_harness.py check --root . --changed-only
# Brownfield baseline ratcheting:
python scripts/test_harness.py check --root . --write-baseline .test-arch-baseline.json
python scripts/test_harness.py check --root . --baseline .test-arch-baseline.json
```

Enforces all 12 rules:
1. `no-production-depending-on-tests` (Ch. 28 Outermost Circle)
2. `no-testing-api-in-prod-code` (Ch. 28 Security Isolation)
3. `no-assertion-free-tests` (blocks smoke-only tests & `assert True` / `X == X` tautologies)
4. `no-skipped-or-disabled-tests` (`.skip`, `xit`, `@pytest.mark.skip`, `xfail`, `t.Skip`, `@Disabled`)
5. `no-focused-tests` (`it.only`, `test.only`, `describe.only`, `fit`, `fdescribe`)
6. `no-mocking-internal-core` (forbids mocking Circle 1 `domain/` modules)
7. `no-mocking-system-under-test` (forbids mocking/patching the exact module imported under test)
8. `no-excessive-mocking-in-test` (caps dynamic mocks per test file; guides toward Fakes/Testing API)
9. `no-private-member-testing` (blocks `._private()`, `(x as any)._secret`, reflection private access)
10. `no-nondeterministic-sleeps-in-unit-tests` (blocks sleeps outside Ring 4 E2E)
11. `no-e2e-db-or-ui-in-core-tests` (blocks Playwright/Cypress/Testcontainers inside Ring 1/2)
12. `no-exception-swallowing-in-tests` (blocks `except: pass` / `except Exception: pass` / empty `catch {}` in tests)

### Subcommand 5: `audit-diff` (7-Signature Anti-Reward-Hacking Diff Guard)

```bash
python scripts/test_harness.py audit-diff --root .
# Or inspect a PR patch file in CI:
python scripts/test_harness.py audit-diff --root . --diff-file pr.patch
```

Catches all 7 reward-hacking signatures across test diffs AND production diffs:
1. `reward-hack-deleted-tests` (deleted test functions OR deleted test files)
2. `reward-hack-added-skip-or-focus` (newly added `.skip`, `xit`, `xfail`, `it.only`, `test.only`, `fit`)
3. `reward-hack-weakened-assertions` (dropped assertion count OR strong -> weak check)
4. `reward-hack-mutated-expected-value` (existing assertion modified in-place to a different expected value!)
5. `reward-hack-test-config-or-snapshot-tampering` (modified `*.snap`, `pytest.ini`, `vitest.config.*`, `jest.config.*`, `conftest.py`)
6. `reward-hack-prod-special-casing-or-cheating` (hardcoded `test_*`/`fixture_*` equality branches in prod, reading test files from prod, `__eq__` returning `True`, or newly added broad `except: pass` / empty `catch {}` in prod!)
7. `reward-hack-locked-test-edited-with-source` (when `--strict-freeze` is passed or `.test-lock.json` is active)

---

## 4. Hard-Blocking Agent Edits: `scripts/pre_tool_test_guard.py`

Prose rules fail under pressure; a **`PreToolUse` hard-block hook** stops test tampering *before the edit hits disk*:

- Wire `assets/testing/hooks/claude-pretooluse-test-lock.json` into your agent settings (Claude Code / compatible harness).
- When `.test-lock.json` exists in the repo root, `pre_tool_test_guard.py` intercepts `Edit`, `Write`, `MultiEdit`, and destructive `Bash` commands targeting any locked test, snapshot, runner config, or `.test-lock.json` itself, and **exits with code `2`** (denying the tool call and instructing the agent to fix production code or emit `SPEC_CONFLICT`).
- When no `.test-lock.json` exists (e.g., during State 1 SPECIFY/RED), the hook exits `0` so new tests can be authored freely.
- Pair with `assets/testing/hooks/pre-commit-test-check.py` for Git-level enforcement (`verify-lock` + `check --changed-only` + `audit-diff`).

---

## 5. Dual-Agent Separation Pattern (Eliminating Confirmation Bias)

For high-stakes features (billing, permissions, security, state machines), split authorship across two separate contexts/sub-agents:

1. **Sub-Agent A (Spec Test Author):** Reads ONLY the product spec + Circle 1/2 public contracts + Uncle Bob's Testing API. Writes adversarial Ring 1/2 tests, verifies RED, and runs `test_harness.py lock --root .`.
2. **Sub-Agent B (Implementer):** Operates under `pre_tool_test_guard.py` (cannot modify locked tests). Implements production code until GREEN and refactors cleanly.
3. **Independent Verification:** CI runs `verify-lock` + `check` + `audit-diff` + Holdout tests + targeted mutation.

---

## 6. Inferential Sensor: 6-Point Semantic Review Rubric

Run after all computational gates exit `0`:

1. **Divergent Evolution / Refactoring Resistance:** If we split a Circle 2 Use Case or swap Prisma for Drizzle, how many locked Ring 1/2 tests must change? *(Target: 0.)*
2. **Red-First Falsification Proof:** Did we observe every new test fail for the exact right behavioral reason before implementation?
3. **Humble Object Audit (All 4 Boundaries):** Is there any business `if` logic hiding in a React View, HTTP route, ORM Gateway, or Webhook Listener?
4. **Fake Parity Audit:** Does every In-Memory Fake run the exact same Ring 3 Contract Suite as the real adapter?
5. **Anti-Special-Casing / PBT Check:** Could a hardcoded lookup pass our example tests? If money/math/parser/state machine -> did we add a Property-Based Test?
6. **Security Isolation Check:** Are all Testing API superpowers strictly outside production deployable bundles?

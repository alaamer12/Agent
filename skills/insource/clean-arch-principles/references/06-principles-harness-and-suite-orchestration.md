# 06 - Principles Harness V2 (14 Rules), Failure Modes & 6-Skill Suite Orchestration

## 1. The 2x2 Architectural Principles Control Matrix

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Designing/Editing)** | `principles_harness.py map --root .` (Immutability, ISP interface sizes, OCP switches, Inheritance depth, Demeter/CQS/Wrong-Abstraction hotspots). | Decision Tree + **5-Line Plan** + Ch. 33 `actor-use-case-matrix.template.md`. |
| **Feedback (After Editing)** | `principles_harness.py check --changed-only` (**14 rules**) + unified `assets/run_all_clean_arch.py` (**76 rules across all 6 skills**) + Git/Claude Hooks. | **7-Point Inferential Principles & Synthesis Rubric** (below). |

---

## 2. Primary Tool: `scripts/principles_harness.py` (V2 - Zero-Dependency Python 3)

Enforces **14 deterministic rules** across TypeScript/JS, Python (`ast`), Go, Rust, C#, and Java:

**Group A - Uncle Bob's Paradigms, Mutability & Architectural SOLID (Rules 1-10):**
1. `no-mutable-global-state-in-core` (Ch. 6: module-level mutable globals or non-frozen `@dataclass` in Core)
2. `no-in-place-domain-mutation` (Ch. 6: `.push()`/`.sort()`/`.append()` on input parameters inside Circle 1 `domain/`)
3. `no-ocp-type-dispatch-sprawl` (Ch. 8: 4+ branch `switch`/`if-elif` dispatching on type/format/provider in Core)
4. `no-lsp-not-implemented-stub` (Ch. 9: throwing `NotImplementedError`/`UnsupportedOperationException`/`Error('not implemented')`)
5. `no-lsp-subtype-or-vendor-special-casing` (Ch. 9 Acme Taxi rule: `instanceof`/`isinstance` subtype checks or vendor-name `if` hacks in Core)
6. `no-isp-fat-interface` (Ch. 10: interfaces/Protocols/traits declaring `> 7` methods)
7. `no-dip-volatile-concrete-inheritance` (Ch. 11: Core class inheriting from volatile concrete classes like `PostgresOrderRepo`)
8. `no-dip-speculative-stable-abstraction` (Ch. 11 nuance: speculative `IStringHelper`/`IListWrapper`/`IDateHelper` interfaces over stable primitives)
9. `no-event-sourcing-crud-overkill` (Ch. 6: `UPDATE`/`DELETE` inside CR-only `event_store` modules)
10. `no-deep-inheritance-hierarchy` (Ch. 5 & 11: Core inheritance depth `>= 3`)

**Group B - Modern 2025-2026 Design Laws (Rules 11-14):**
11. `no-law-of-demeter-trainwreck` (Law of Demeter / Tell, Don't Ask: 4+ chained object dereferences like `order.getCustomer().getBilling().getAddress().getZip()` - exempting fluent `.filter().map()` collection pipelines)
12. `no-boolean-flag-wrong-abstraction` (Sandi Metz *Wrong Abstraction*: Core functions accepting `>= 2` boolean control-flag parameters like `(isVip: boolean, skipTax: boolean)`)
13. `no-cqs-query-side-effect` (Bertrand Meyer **CQS**: `get*`/`is*`/`has*`/`find*`/`calculate*` query functions in Core mutating `self.*`/`this.*`/`global` or calling `.save()`/`.delete()`/`.push()`/`.append()`)
14. `no-validate-without-parse-primitive-obsession` (Alexis King *Parse, Don't Validate* + Minsky *Illegal States Unrepresentable*: Core functions accepting `>= 5` raw primitive `string`/`number`/`int`/`float`/`bool` parameters instead of parsed Value Objects / typed structs!)

---

## 3. Master Failure-Mode Table

| Scenario | Detection | Root Cause | Recovery | Cleanup | Observable Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Mutable global or in-place mutation causes race conditions** | Rules 1 & 2 | Shared mutable state in Core | Freeze domain types (`frozen=True`/`readonly`); return new copies; push writes to transactional shell | Add immutability tests | Thread-safe, deterministic Core |
| **Boolean-flag mega-function (`isVip, skipTax, legacy`) grows unmaintainable** | Rule 12 (`no-boolean-flag-wrong-abstraction`) | Sandi Metz Wrong Abstraction (premature DRY) | Inline back into callers, delete dead branches, re-extract clean polymorphic strategy | Delete boolean flags | Clear, cohesive single-purpose behavior |
| **Query `getInvoice()` silently mutates `self.count` or writes DB** | Rule 13 (`no-cqs-query-side-effect`) | Violating CQS (hidden side effects) | Split into pure Query (`getInvoice`) and explicit Command (`recordInvoiceView`) | Test query idempotency | Predictable, repeatable queries (CUPID) |
| **`order.getCustomer().getBilling().getAddress().getZip()` breaks on refactor** | Rule 11 (`no-law-of-demeter-trainwreck`) | Violating Law of Demeter | Add domain behavior method `order.billingPostalCode()` (Tell, Don't Ask) | Hide internal graph | Callers decoupled from nested shapes |
| **Function takes 6 raw `string`/`number` args -> caller swaps `userId` and `orderId`** | Rule 14 (`no-validate-without-parse-primitive-obsession`) | Validate-without-Parse primitive obsession | Parse at inbound boundary into Branded Types / Value Objects / Command Struct | Delete downstream re-checks | Compiler rejects swapped/invalid values |
| **Vendor quirk (`acme`) or `NotImplementedError` leaks into Core** | Rules 4 & 5 | Architectural LSP + fat ISP interface | Translate vendor quirks in outer Anti-Corruption Adapter; split fat interface | Remove vendor checks & stubs | 100% substitutable contracts |

---

## 4. Complete 6-Skill Suite Synthesis (76 Deterministic Rules Total!)

| Part | Skill | Chapters Covered | Harness & Rule Count |
| :--- | :--- | :--- | :--- |
| **1 of 6** | `clean-arch-core` | Ch. 16, 18-20, 22 | `arch_harness.py` (`init`, `map`, `check`: **8 rules**) |
| **2 of 6** | `clean-arch-testing` | Ch. 4, 23, 28 | `test_harness.py` (**12 rules** + **7 diff cheats** + SHA-256 lock) + `pre_tool_test_guard.py` |
| **3 of 6** | `clean-arch-structure` (V2) | Ch. 7, 12-14, 17, 21, 34 | `structure_harness.py` (`map`, `metrics` $I/A/D$, `check`: **12 rules**) |
| **4 of 6** | `clean-arch-details` (V2) | Ch. 26, 29-32 + NASA/Spikes | `details_harness.py` (`map`, `marriage-audit`, `check`: **16 rules**) |
| **5 of 6** | `clean-arch-boundaries` (V2) | Ch. 16, 18, 24-25, 27 + Khononov/Connascence | `boundaries_harness.py` (`map`, `coupling-audit`, `inflection-audit`, `check`: **14 rules**) |
| **6 of 6** | `clean-arch-principles` (V2) | Foreword, Ch. 1-6, 8-11, 15, 33, Appendix A + Modern Laws | `principles_harness.py` (`map`, `check`: **14 rules**) + `run_all_clean_arch.py` |

---

## 5. Inferential Sensor: 7-Point Semantic Principles & Synthesis Rubric

1. **Anti-"Write-Only Mode" & Spelunking Check (Ch. 1, 2, 15):** Did we leave the codebase easier to navigate and change tomorrow - not just append a cloned block?
2. **Keeping Options Open Check (Ch. 15):** Did we defer volatile technology decisions and keep policy agnostic even if a vendor was pre-selected?
3. **Mutability & CQS Check (Ch. 6 & Meyer):** Is Core 100% pure/immutable, are Queries side-effect free, and is Event Sourcing used ONLY where justified (and strictly CR-only)?
4. **Deep Modules vs. Wrong Abstraction Check (Ousterhout & Metz):** Are modules deep with simple interfaces (not 5-line shallow sprawl), and free of boolean-flag premature DRY?
5. **Type-Driven & Demeter Check (King, Minsky, Demeter):** Are untrusted inputs parsed once into constrained domain types/Sum Types, and are nested train-wrecks replaced by Tell-Don't-Ask?
6. **Architectural SOLID Check (Ch. 8-11):** Are extensions OCP/DIP-inverted on volatile concretions only, 100% LSP-substitutable (Acme quirks in outer adapters), and ISP-narrow?
7. **Two-Axis Video Sales & CUPID Check (Ch. 33 & North):** Are Actors and Policy Levels cleanly separated, idiomatic, predictable, and elastically deployable?

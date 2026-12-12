---
name: clean-arch-principles
description: Enforces Uncle Bob's complete foundational & architectural principles canon - Foreword (Kevlin Henney fractal architecture, Booch/Johnson definitions), Ch. 1-2 Behavior vs. Structure & Eisenhower Matrix (defeating AI "Write-Only Mode"), Ch. 3-6 Negative Discipline of the 3 Paradigms (Falsifiability, Polymorphism, Segregation of Mutability & CR-Only Event Sourcing), Ch. 8-11 Architectural SOLID (OCP Protection Hierarchy & Information Hiding, LSP Acme Taxi Substitutability, ISP Dependency Baggage, DIP Volatile-Only Calibration & Abstract Factories), Ch. 15 What Is Architecture (4 Lifecycle Axes, Spelunking/Risk, Maximizing Decisions Not Made, Device Independence), Ch. 33 Video Sales Two-Axis Synthesis, and Appendix A Archaeology - unified with modern 2025-2026 software design principles (Ousterhout Deep Modules vs. Clean Code debate, Sandi Metz Wrong Abstraction / Rule of Three, Parse Don't Validate, Make Illegal States Unrepresentable, CQS, Law of Demeter, CUPID, Conway's Law) enforced via 14 deterministic rules in principles_harness.py across TypeScript, Python, Go, Rust, C#, and Java. Capstone (Part 6 of 6) of the Clean Architecture Agentic Suite. Use when auditing SOLID, mutability/concurrency safety, Event Sourcing vs. CRUD, Deep Modules vs. over-decomposition, Law of Demeter, CQS, Parse-Don't-Validate, keeping options open, or designing multi-actor systems. Do not use for CSS layout or SQL index syntax.
metadata:
  suite: clean-architecture-agentic
  part: "6 of 6"
  version: "2.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Principles (V2 Capstone - Part 6 of 6): Paradigms, Mutability, SOLID, Keeping Options Open & Modern Design Laws

Defend **structural softness against AI "Write-Only Mode"**, maximize **decisions not yet made**, segregate **immutable policy from mutable state**, apply **SOLID + modern design laws** at architectural scale, and orchestrate all six skills of the Clean Architecture Agentic Suite.

**Why V2 Synthesizes Classic Principles With 2025-2026 Empirical Evidence:** GitClear's 623M-change study (2023-2026) proves AI coding agents push repos into **"Write-Only Mode"** (refactoring fell from 25% to <10%; code clones surged 4x) - accelerating Uncle Bob's Ch. 1-2 cost-per-LoC death spiral. Meanwhile, the historic Uncle Bob vs. John Ousterhout debate (2024-2025), Sandi Metz's *Wrong Abstraction*, *Parse Don't Validate*, and `CONCUR` (2026) concurrency benchmarks show that naive textbook rules (5-line shallow helper sprawl, premature DRY with boolean flags, raw primitive arguments, mutable Core globals) actively **harm** AI coding agents. V2 equips agents with the complete, calibrated canon.

## Step 0: Triage & Fast-Path Gate

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Small pure-function edit inside **1 existing immutable domain file** with 0 new interfaces, switches, flags, or mutable state | **Fast-Path** | Edit -> run `principles_harness.py check --changed-only`. |
| Designing multi-actor architecture (Ch. 15/33), isolating concurrent mutable state, evaluating Event Sourcing, resolving Deep vs. Shallow decomposition, or refactoring SOLID/CQS/Demeter/Wrong-Abstraction smells | **Full Principles & Synthesis Loop** | Follow Steps 1 through 5 below. |
| Single-file throwaway script (<1 week lifespan) | **Opt-Out** | Skip ceremony; label as throwaway. |

## Core Canon: Seven Foundational Architectural Pillars

1. **Behavior vs. Structure, Eisenhower & Keeping Options Open (Foreword, Ch. 1-2, Ch. 15, Appendix A):**
   - Software delivers **Behavior** (urgent) and **Structure** (important). Change cost must scale with **scope**, never **shape**. Fight AI "Write-Only Mode": refactor continuously (*"the only way to go fast is to go well"*).
   - **Four Lifecycle Axes (Ch. 15):** Optimize for **Development** (team structure / Conway's Law), **Deployment** (single-action deploy), **Operation** (reveal operational landmarks), and **Maintenance** (minimize **Spelunking** - digging to find where to edit - and **Risk** of inadvertent breakage).
   - **Maximize Decisions Not Made (Ch. 15):** Defer DB, Web, REST, Microservices, and DI frameworks as long as possible; even when management pre-chose a stack, *pretend it wasn't chosen* so policy stays agnostic (**Device Independence** & **Relative Addressing**). Avoid the two dark paths (Foreword): authoritarian rigidity and **Speculative Generality**.
2. **Negative Discipline & Segregation of Mutability (Ch. 3-6):**
   - **Structured (Ch. 4):** Removes `goto` -> functional decomposition into small **falsifiable** units (Popper's science, not formal proofs).
   - **OO (Ch. 5):** Removes raw function pointers -> **safe polymorphism** giving absolute control over source-code dependencies (OO's real architectural gift; C already had opaque-struct encapsulation!).
   - **Functional (Ch. 6):** Removes undisciplined assignment -> **Segregation of Mutability**. Push 85-90% of logic into pure immutable Core (`frozen=True`/`readonly`, zero globals, zero in-place mutation) and isolate state changes in a minimal transactional Mutable Shell. Use **CR-Only Event Sourcing** (Create & Read; NEVER `UPDATE`/`DELETE`) ONLY when audit/replay/CQRS genuinely justify upcaster & snapshot complexity.
3. **Architectural SOLID Beyond Class Trivia (Ch. 8-11):**
   - **OCP (Ch. 8):** *Hierarchy of Protection* (if A must be protected from B, B depends on A), directional control (DIP), and **Information Hiding** (eliminate transitive dependencies). Ban 4+ branch `switch`/`if-elif` type dispatch in Core.
   - **LSP (Ch. 9 - Acme Taxi Rule):** Contract substitutability governs interfaces, adapters, and REST/RPC APIs. Ban `NotImplementedError` stubs, `instanceof` subtype checks, and hardcoded vendor special cases (`if (uri.includes('acme'))`) in Core - isolate vendor quirks in outer Anti-Corruption Adapters.
   - **ISP (Ch. 10):** Narrow role interfaces (`<= 7` methods) AND zero unused transitive framework/package baggage (`S -> F -> D`).
   - **DIP (Ch. 11):** Invert ONLY **volatile** concretions (never derive from volatile concrete classes; cross the curved architectural boundary via **Abstract Factories** / `Main`). Tolerate rock-solid platform primitives (`String`, stdlib) - ban speculative `IStringHelper` slop!
4. **Modern 2025-2026 Calibrations (Ousterhout + Metz + Type-Driven + CQS + Demeter + CUPID):**
   - **Deep Modules Over Shallow Fragmentation (Ousterhout 2024-2025 Debate):** Prefer deep modules (narrow interface hiding rich policy) over hyper-fragmented 5-line helper files that entangle readers and burn AI tool calls.
   - **The Wrong Abstraction & Rule of Three (Sandi Metz):** *Duplication is far cheaper than the wrong abstraction.* Never bolt 2+ boolean control flags (`isVip`, `skipTax`, `legacyMode`) onto one shared function to force premature DRY - inline and re-split!
   - **Parse, Don't Validate & Make Illegal States Unrepresentable (King / Minsky):** Parse untrusted inputs ONCE at the inbound boundary into constrained domain types / Discriminated Unions / Branded Types (`Email`, `Money`, `NonEmpty`) instead of passing 5+ raw primitives (`string, string, number`) into Core.
   - **Command-Query Separation (Meyer) & Law of Demeter:** Queries (`get*`/`is*`/`has*`/`calculate*`) MUST NEVER silently mutate state. Ban 4-hop train-wreck chains (`a.getB().getC().getD().getE()`); **Tell, Don't Ask**.
   - **CUPID (Dan North):** Complement SOLID with *Composable, Unix-like, Predictable, Idiomatic, Domain-based* code.
5. **Two-Axis Synthesis (Ch. 33 Video Sales):** Decompose multi-actor products cleanly across **Actors (Vertical SRP)** and **Policy Levels (Horizontal OCP/Dependency Rule)** while keeping deployment grouping elastic (Ch. 16).

## Deterministic Decision Tree

```text
Step A - State, Data & Abstraction Hygiene (Ch. 6 + Metz + King):
  1. Pure business decision? --> Immutable Core (`frozen=True`/`readonly`, 0 globals, 0 in-place mutation).
  2. Query (`get*`/`is*`/`calculate*`)? --> Strictly side-effect free (CQS)!
  3. Incoming untrusted fields? --> Parse at boundary into typed Value Objects / Sum Types (not 5+ raw strings!).
  4. Seeing duplicated code across 2 places?
       |-- Different actors OR < 3 occurrences with unclear variation? --> [KEEP DUPLICATED (WET/AHA)]
       |-- Same actor, 3+ occurrences, clear invariant, 0 boolean flags? --> [EXTRACT DEEP MODULE]

Step B - Architectural Extension & Substitutability (Ch. 8-11 + Ch. 15):
  Adding a new variant / vendor / actor view:
    |-- Needs 4+ branch `switch`/`if-elif` in Core? --> [OCP + DIP] Narrow Port (<= 7 methods - ISP) + Main wiring.
    |-- Vendor quirk or unsupported method? --> [PROTECT LSP] Outer Anti-Corruption Adapter or split interface (ISP).
    |-- Unnecessary abstraction over stable stdlib? --> [DROP IT] Depend directly on stable primitives (Ch. 11).
```

## Closed-Loop Execution Workflow

### Step 1: Map Mutability, SOLID & Modern Design Health (Feedforward)

```bash
python scripts/principles_harness.py map --root .
```

### Step 2: 5-Line Principles & Synthesis Plan Gate (Mandatory Before Editing)

1. **Axes & Options Kept Open (Ch. 15 & Ch. 33):** Owning Actor (SRP), protected Policy Level (OCP), and decisions intentionally deferred.
2. **Mutability & CQS Check (Ch. 6 & Meyer):** Pure immutable Core vs. minimal transactional Mutable Shell (CRUD vs. CR-Only Event Sourcing justification); queries 100% side-effect free.
3. **SOLID Substitutability & Depth (Ch. 8-11 & Ousterhout):** Narrow interfaces (`<= 7` methods), 0 `NotImplementedError`/vendor `if` hacks, volatile-only DIP, deep modules (no shallow sprawl).
4. **Type-Driven & Anti-Wrong-Abstraction (King / Metz / Demeter):** Parsed domain types (no primitive obsession), 0 boolean-flag mega-functions, 0 train-wreck chains.
5. **Full 6-Skill Suite Alignment:** Verified against Parts 1-5 (`core`, `testing`, `structure`, `details`, `boundaries`).

### Step 3: Implement With Immutable Deep Modules & Architectural SOLID

- Keep Core pure, typed, narrow-port driven, and free of vendor special cases or boolean-flag abstractions.

### Step 4: Verify With Dual Sensors (14 Computational Rules + Inferential Rubric)

```bash
python scripts/principles_harness.py check --root . --changed-only
```

For brownfield repos, use `--write-baseline .principles-baseline.json` and `--baseline .principles-baseline.json`. Finish with the **7-Point Inferential Review** (`references/06-principles-harness-and-suite-orchestration.md`).

### Step 5: Steer & Orchestrate the Complete 6-Skill Suite

Use `assets/actor-use-case-matrix.template.md` (Ch. 33 Video Sales), `assets/suite-orchestrator-guide.md` + `assets/run_all_clean_arch.py` (all 6 harnesses = **76 deterministic rules**!), and `assets/hooks/`.

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "Let's append a quick copy-pasted patch now and refactor later." | Drives GitClear "Write-Only Mode" & Ch. 1-2 40x cost-per-LoC death spiral; "later" never comes. | Keep code clean and shape-agnostic now; refactor as you go. |
| "Let me add a 3rd boolean flag `skipValidation: boolean, isLegacy: boolean` to reuse this function." | Sandi Metz's **Wrong Abstraction**! Mutates one function into an unmaintainable flag soup. | Inline the abstraction back into callers and split cleanly by real domain concepts. |
| "Every function should be 4 lines long across 12 tiny helper files for Clean Code." | Over-decomposition creates **shallow modules** (Ousterhout 2025) and wastes AI context/tool calls (`arXiv:2604.07502`). | Build **Deep Modules** with simple interfaces hiding cohesive logic; split on real boundaries/testability. |
| "Just validate `email` and `currency` with `if (!isValid)` and keep passing 6 raw `string` args." | Throws away proof (**Validate, Don't Parse**); callers repeat defensive checks and swap positional strings silently. | Parse once at the inbound boundary into constrained Value Objects / Sum Types. |
| "Acme uses `dest` instead of `destination` / `ReadOnlyRepo` can't delete -> add `if (acme)` & `NotImplementedError`." | Breaks **Architectural LSP** (Ch. 9) & **ISP** (Ch. 10), poisoning Core with vendor/subtype hacks. | Normalize vendor quirks inside an outer Anti-Corruption Adapter; segregate interfaces by role. |
| "Management already chose Postgres + Next.js, so we don't need to keep options open." | Ch. 15: A good architect *pretends the decision wasn't made* so policy stays agnostic, testable, and open to experiments. | Keep high-level policy completely ignorant of DB/Web/framework details. |

## Reference Map (Load Selectively On Demand)

- **Foreword, Ch. 1-2 (Two Values, Eisenhower, GitClear Write-Only Mode), Ch. 15 (What Is Architecture: 4 Lifecycle Axes, Spelunking/Risk, Decisions Not Made, Device Independence) & Appendix A (45-Year Archaeology):** `references/01-two-values-lifecycle-and-archaeology.md`
- **Ch. 3-6 Negative Discipline of the 3 Paradigms (Popper Falsifiability, OO Safe Polymorphism vs. C Encapsulation, Segregation of Mutability & CR-Only Event Sourcing):** `references/02-three-paradigms-immutability-and-event-sourcing.md`
- **Ch. 8-11 Architectural SOLID Deep Dive (OCP Hierarchy & Info Hiding, LSP Acme Taxi Rule, ISP Baggage `S->F->D`, DIP Volatile Calibration & Abstract Factories Fig. 11.1):** `references/03-architectural-solid-ocp-lsp-isp-dip.md`
- **Modern 2025-2026 Design Laws (Ousterhout vs. Uncle Bob Deep Modules, Metz Wrong Abstraction, Parse Don't Validate, Illegal States Unrepresentable, CQS, Law of Demeter, CUPID, Conway's Law):** `references/04-modern-principles-deep-modules-types-and-cupid.md`
- **Ch. 33 Video Sales Capstone Case Study (Two-Axis Actors x Policy Grid, Abstract Use Cases, Elastic Deployment Grouping):** `references/05-case-study-video-sales-two-axis-synthesis.md`
- **2x2 Control Matrix, `principles_harness.py` V2 (14 Rules), Failure-Mode Table, Unified 6-Skill Suite Map & 7-Point Rubric:** `references/06-principles-harness-and-suite-orchestration.md`

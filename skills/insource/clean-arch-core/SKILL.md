---
name: clean-arch-core
description: Enforces Two-Speed Clean Architecture, Functional Core / Imperative Shell boundaries, Khononov coupling calibration, and a closed-loop mechanical+inferential verification harness for AI coding agents across TypeScript, Python, Go, Rust, C#, and Java. Use when scaffolding or modifying services and features, refactoring fat controllers/Server Actions or ORM-coupled business logic, reviewing PRs for architectural drift, resolving dependency inversion and boundary DTOs, or installing automated boundary checks and hooks. Do not use for micro-level code style (variable naming, formatting), CSS/visual layout, or single-file throwaway scripts.
metadata:
  suite: clean-architecture-agentic
  part: "1 of 6"
  version: "2.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Core (V2): Two-Speed Boundaries & Living Harness

Build and evolve systems where **business policy stays pure, volatility stays isolated, and architectural drift is caught mechanically before human review**.

**Out of scope:** Micro-level Clean Code hygiene (variable naming, formatting, comment phrasing). Modern agents already handle local syntax well. This skill governs **structural boundaries, coupling balance, and drift prevention**.

## Step 0: Triage & Fast-Path Gate

Classify the task before loading references or running tools:

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Bugfix or tweak inside **1 existing file** in the same layer, **0 new imports** | **Fast-Path** | Edit -> run `arch_harness.py check --changed-only` -> run tests. Skip planning ceremony. |
| New feature, new endpoint, cross-layer edit, new dependency, or refactor | **Full Harness Loop** | Follow Steps 1 through 5 below. |
| One-off script or throwaway spike (<1 week lifespan) | **Opt-Out** | Do not apply layered architecture. Label as throwaway. |

## Core Architecture: Two-Speed Clean Architecture

Synthesizes Uncle Bob's Dependency Rule, Functional Core / Imperative Shell, Vlad Khononov's Coupling Balance (`Strength x Distance x Volatility`), and modern agentic Harness Engineering into **one unambiguous model**:

1. **Circle 1 - Core / Domain (Functional Core, Sacred):** Pure business invariants, state transitions (`decide()`), Value Objects, Domain Errors, and Domain Events. **Zero** I/O, `async` persistence, ORMs, HTTP types, loggers, or ambient globals (`Date.now()`, `process.env`, `os.environ`, random UUIDs).
2. **Circle 2 - Application / Service (Imperative Shell, Two-Speed Calibration):**
   - **Speed 1 (High Volatility / External Agencies / Multiple Implementations):** Payments, email, LLMs, cloud storage, queues, external HTTP, `Clock`, `IdGenerator` -> **Full Inverted Port** owned by Circle 2 in domain vocabulary.
   - **Speed 2 (Low Volatility Internal Storage / Pure Read Queries):** Stable single-engine DB reads or CQRS-Lite listings -> **Narrow Repo / Read Query Contract** without fake `I*` ceremony, provided (a) zero ORM/SQL types leak into Circle 1 and (b) Driving adapters never bypass Circle 2 on write paths.
3. **Circle 3 - Adapters & Providers (Boundary Membrane):**
   - **Driving Adapters (HTTP, Server Actions, CLI, Queue Consumers):** Parse untrusted input at the edge (*Parse, Don't Validate*), resolve `Actor`, invoke Circle 2, map Results to transport output. Zero business branching.
   - **Driven Adapters (DB, Vendor SDKs):** Implement Ports, keep ORM schemas private, translate vendor exceptions into Domain/Port Errors.
   - **Providers Boundary:** Cross-cutting concerns (AuthN, Telemetry, `UnitOfWork`, Feature Flags) enter only via explicit injected `providers/` or Ports - never ambient globals.
4. **Circle 4 - Frameworks & Composition Root (`Main`):** The sole module permitted to wire concrete adapters into Circle 2 and hand control inward.

## Deterministic Decision Tree (Pick Exactly One Slice Shape)

```text
Does this task mutate state with business invariants, domain auth, money/quota math, or multi-step side effects?
  |-- YES --> [WRITE POLICY SLICE]
  |           Circle 1 (Pure Core/Entities) + Circle 2 (Use Case + Ports) + Circle 3 (Adapters) + Main wiring.
  |-- NO  --> Is it a read-only query, list, search, report, or dashboard projection?
                |-- YES --> [CQRS-LITE READ SLICE]
                |           Circle 2 Query contract + Plain Read DTO + Circle 3 Read Adapter projection.
                |           SKIP Circle 1 Entity hydration!
                |-- NO  --> Does it have zero invariants beyond syntactic schema validation (e.g., UI prefs)?
                              |-- YES --> [THIN CRUD SLICE]
                              |           Single lean module boundary. Mark `thin-crud`. Promote to Write Policy
                              |           the moment the first real invariant appears (Inflection Point Rule).
                              |-- NO  --> Treat as [WRITE POLICY SLICE].
```

## Closed-Loop Execution Workflow (Full Harness Loop)

### Step 1: Map Before Touching Code (Feedforward)

Generate or refresh the **Living Architecture Map** so you plan against reality instead of guessing or duplicating existing modules:

```bash
# First time in a repo without arch-contract.json:
python scripts/arch_harness.py init --root .

# Before every non-trivial task:
python scripts/arch_harness.py map --root .
```

Inspect the printed map to identify existing slices, shared domain primitives, and ports to reuse (prevents **Bugs Deja-Vu** and **Sprawl**).

### Step 2: 5-Line Boundary Plan Gate (Mandatory Before Editing)

Write this 5-line contract before creating or modifying files (in chat or scratchpad):

1. **Slice classification:** Write Policy / CQRS-Lite Read / Thin CRUD (+ target slice path).
2. **Pure Core (Circle 1):** Exact invariants, Value Objects, or `decide()` transitions to add or reuse.
3. **Ports & Coupling Speed (Circle 2):** Which dependencies get Inverted Ports (high volatility) vs. Narrow Read/Repo Contracts (low volatility).
4. **Boundary Data & Providers (Circle 3):** Input parser, Output DTO, and any cross-cutting provider (`UnitOfWork`, `Clock`, `Actor`).
5. **Reused / Preserved:** Existing domain policies reused and existing validations/auth checks that MUST NOT regress.

### Step 3: Implement Idiomatically (No Pole A or Pole B Slop)

- **Beat Pole A (Shortcut Slop):** Never put business `if` logic, DB queries, or SDK calls in Driving adapters; never leak ORM types, HTTP exceptions, or ambient globals into Circle 1 or 2.
- **Beat Pole B (Cargo-Cult Slop):** Never build anemic mirror Entities, single-implementation internal `IFoo` interfaces for pure helpers, 4x identical DTO clones, or callback `OutputPort -> Presenter -> ViewModel` chains on stateless JSON APIs (return typed `Result<Output, DomainError>` directly; reserve `OutputPort`/`Presenter` for streaming or stateful reactive UIs).

### Step 4: Verify With Dual Sensors (Computational + Inferential)

**A. Computational Sensor (Deterministic Gate - Default Tool):**

```bash
# Default fast check on modified files (or full repo without --changed-only):
python scripts/arch_harness.py check --root . --changed-only
```

For legacy/brownfield repos, use `--baseline .arch-baseline.json` so new violations fail immediately without blocking on legacy debt. If the repo already has a stack-native linter (`dependency-cruiser`, `import-linter`, `depguard`, `NetArchTest`, `ArchUnit`), run it too. Fix every violation until exit code is `0`.

**B. Inferential Sensor (Semantic Diff Review - What AST Cannot See):**

Inspect `git diff` against four semantic invariants:

1. **No Capability Regression:** Did refactoring silently drop any prior auth check, validation, timeout, retry, or error mapping?
2. **No Anemic Entities:** Does every Circle 1 Entity/Value Object enforce real invariants?
3. **Duplication Hygiene:** Is True Duplication unified in Circle 1, while Accidental Duplication (DB row vs. Entity vs. API DTO) remains properly separated?
4. **Convention Alignment:** Does the new code match the repository's established slice layout and error-handling convention?

### Step 5: Steer (Turn Repeated Bugs Into Rules)

If a drift pattern recurs across sessions, do not add another paragraph of prose. Encode it in `arch-contract.json` (or the repo's native linter / git hook from `assets/hooks/`) and prove the rule fails once on a deliberate violation before committing.

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "It is just `import type` from `@prisma/client` / `if TYPE_CHECKING:`." | Compile-time type coupling still binds domain shape to ORM codegen and breaks on schema refactors. | Define a clean domain type in Circle 1; map in Circle 3. |
| "I'll call `new Date()` or `process.env` directly; injecting a port is extra work." | Ambient globals make policy non-deterministic and untestable without monkey-patching. | Pass `now` / typed `Config` in explicitly or inject a 1-method `Clock` port. |
| "DB row, Entity, and API response have the same fields; I'll share one class to stay DRY." | Accidental duplication. Persistence, domain, and API evolve for different actors and will diverge. | Keep the 3 membranes distinct; avoid cloning *inside* Circle 1-2 instead. |
| "Let me create `IPriceCalculator` and `PriceCalculatorImpl` for Clean Architecture." | Pure internal policy has zero I/O volatility; a 1-impl interface is pure Pole B slop. | Use a concrete pure function/class in Circle 1. |
| "Let me hydrate full Domain Entities for this paginated read table." | Read queries enforce zero write invariants and cause N+1 mapping bloat. | Use a CQRS-Lite Read Port projecting directly into a flat Read DTO. |
| "I'll import this helper from the root `index.ts` / `__init__.py` barrel." | Root barrels transitively drag Circle 3/4 controllers and DB clients into Circle 1's graph. | Import directly from the leaf domain module; avoid catch-all root barrels. |
| "All unit tests passed, so the architecture is clean." | Unit tests check local behavior, not graph invariants. Direct DB calls in routes pass unit tests. | Run `arch_harness.py check` before claiming done. |

## Reference Map (Load Selectively On Demand)

Read only the reference file relevant to your current decision:

- **Two-Speed architecture, Policy & Level, Functional Core/Imperative Shell, Khononov Coupling Equation, polyglot idioms:** `references/01-two-speed-architecture-and-circles.md`
- **Dependency Rule matrix, Flow vs. Import direction, Port ownership/vocabulary, 12 Stealth Leaks, cycle breaking:** `references/02-dependency-rule-ports-and-stealth-leaks.md`
- **Parse Don't Validate, Ch. 18 Data-Definition Side Rule, True vs. Accidental Duplication, 3-Membrane mapping, Providers boundary:** `references/03-boundary-data-duplication-and-providers.md`
- **6-Family LLM Drift Taxonomy, Pole A/B Slop Catalog (polyglot Bad->Good), Failure-Mode Table, Brownfield Baseline Ratchet:** `references/04-drift-taxonomy-slop-and-brownfield.md`
- **2x2 Harness Control Matrix, `arch_harness.py` CLI, stack-native linters, hooks, Inferential Review Rubric:** `references/05-harness-enforcement-and-inferential-review.md`
- **Starter contracts, linter configs, hooks, and agent eval benchmarks:** `assets/` and `evals/`

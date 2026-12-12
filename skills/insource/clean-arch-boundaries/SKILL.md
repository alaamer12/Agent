---
name: clean-arch-boundaries
description: Enforces Balanced Coupling Doctrine (Vlad Khononov's Strength x Distance x Volatility formula, Essential vs. Accidental Coupling, Connascence static-vs-dynamic diagnostics, Integrators vs. Disintegrators, detecting Toxic Decoupling / Decoupling Theater / Event Pinball Chaining) unified with Uncle Bob's Boundary Economics & Services (Ch. 16 Elastic Decoupling Modes, Ch. 18 Boundary Anatomy & Latency, Ch. 24 Partial Boundaries, Ch. 25 Inflection Point Rule, Ch. 27 Services Fallacies & The Kitty Problem) and 2026 Agentic Systems Governance (Modular-Monolith-First, Transactional Outbox, explicit timeouts, automated auditing via boundaries_harness.py) across TypeScript, Python, Go, Rust, C#, and Java. Use when diagnosing whether two modules are truly coupled, deciding when intentional coupling beats toxic decoupling, choosing Partial vs. Full boundaries, deciding monolith vs. modular monolith vs. microservices, or auditing Distributed Monolith and Event-Bus Decoupling Theater anti-patterns. Do not use for local variable naming, CSS layout, or Kubernetes YAML syntax.
metadata:
  suite: clean-architecture-agentic
  part: "5 of 6"
  version: "2.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Boundaries (V2): Balanced Coupling Doctrine, Toxic Decoupling & Service Economics

**Coupling is not the enemy; unbalanced coupling and toxic decoupling are.** Just as strict 3rd Normal Form (3NF) in databases can poison read latency (making intentional denormalization the right engineering call), dogmatic decoupling in software architecture poisons velocity, ACID integrity, and AI agent comprehension.

**The AI Agent Coupling Blind Spot (Why V2 Adds a Full Coupling Doctrine):** AI coding agents judge coupling purely by counting `import` lines, causing two opposite disasters:
1. **Decoupling Theater (Hiding Coupling, Making It Worse):** Removing a typed `import` and replacing it with `eventBus.emit("ORDER_PAID", rawObj)` or `mediator.send("Charge")` - trading **weak Static Connascence** (compiler-checked!) for **strong Dynamic Connascence** (untyped magic strings, hidden execution order, impossible debugging).
2. **Toxic Over-Decoupling:** Splitting cohesive code that shares ACID transactions or tight workflows into premature microservices, Event Pinball chains, or shallow pass-through wrappers - causing ~40% more AI tool calls and broken atomicity (`ModulithBench` 2026).

## Step 0: Triage & Fast-Path Gate

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Editing internal logic inside **1 existing module or service** with 0 new cross-boundary/network/event calls | **Fast-Path** | Edit -> run `boundaries_harness.py check --changed-only`. |
| Diagnosing coupling, deciding whether to couple vs. decouple, adding an Event Bus/Mediator/RPC, choosing Partial vs. Full boundaries, or extracting/merging services | **Full Balanced-Coupling & Boundary Loop** | Follow Steps 1 through 5 below. |
| Single-file throwaway script (<1 week lifespan) | **Opt-Out** | Skip boundary ceremony; label as throwaway. |

## Core Doctrine: The Six Laws of Balanced Coupling & Boundaries

1. **Khononov's Balanced Coupling Law (When Coupling Is GOOD vs. BAD):**
   $$\text{BALANCE} = (\text{STRENGTH} \oplus \text{DISTANCE}) \lor \neg \text{VOLATILITY}$$
   - **High Strength + Low Distance = High Cohesion (GOOD INTENTIONAL COUPLING!):** Things that change together or require ACID invariants MUST live *close together* with direct typed calls. Decoupling them is **toxic**.
   - **Low Strength + High Distance = Loose Coupling (GOOD DECOUPLING):** Distant modules/services share ONLY narrow, versioned integration contracts.
   - **High Strength + High Distance + High Volatility = Distributed Monolith (BAD):** Shared DB tables or mutable domain libraries across distant volatile services.
   - **Low Volatility Valve (`OR NOT VOLATILITY`):** Even high-strength coupling to frozen/non-volatile code (a read-only legacy table or stable leaf type) is harmless; spending weeks "decoupling" unchanging code is pure waste.
2. **The Connascence Diagnostic Law (How an AI Agent Detects Hidden Coupling):**
   Two modules are coupled whenever **a change in one might require a change in the other** - regardless of whether an `import` statement exists!
   - **Static Connascence** (visible in code/compiler; cheaper): `Name` < `Type` < `Meaning (magic strings)` < `Position` < `Algorithm`.
   - **Dynamic Connascence** (visible ONLY at runtime; deadly across distance!): `Execution Order` < `Timing` < `Value (ACID invariants)` < `Identity (shared mutable DB/queue)`.
   - **Hard Rule:** NEVER replace Static Connascence (a direct typed call inside a monolith) with Dynamic Connascence (an untyped in-process Event Bus, Mediator string, or Event Chain) and call it "decoupled."
3. **Integrators vs. Disintegrators (Hard Parts Trade-Off Gate):**
   - **Keep Coupled Together (4 Integrators):** (1) **ACID Transactions** needed; (2) **Tight Sequential Workflows**; (3) **High-Churn Shared Domain Logic**; (4) **Tight Operational Data Relationships** (the architectural twin of DB denormalization!).
   - **Pull Apart / Decouple (6 Disintegrators):** Weak cohesion, independent code volatility, >3x asymmetric scaling, hard fault isolation, security/compliance boundary, independent team deploy contention (>25-40 devs).
4. **Elastic Decoupling Modes & Partial Boundaries (Ch. 16, 18, 24, 25):**
   - Ladder: **Source-Level Modular Monolith** <-> **Deployment Package** <-> **Local Process** <-> **Network Service**. Scale UP only at a proven **Inflection Point** (Ch. 25), and **slide back DOWN** (merge services into monolith) when operational need shrinks!
   - Use **Partial Boundaries** (Facade, 1-D Strategy, Skip-the-Last-Step) when full boundaries violate YAGNI, guarded mechanically against dotted-line backchannels (Ch. 24). Threads are NOT boundaries (Ch. 18).
5. **Latency, Physical-Location & Service Integrity Laws (Ch. 18 & Ch. 27):**
   - Never make chatty HTTP/RPC calls inside loops; always enforce explicit timeouts; never hardcode service URIs (`http://billing-svc:8080`); never share DB tables or mutable domain libraries across services (**Decoupling Fallacy**).
   - **The Kitty Problem (Ch. 27):** Boundaries run *through* services, not just between them - keep internal Clean/OCP components inside every non-trivial service so cross-cutting features plug in without rewriting every service.
6. **Domain Events vs. Integration Events (Kill Event Pinball):**
   - **Domain Events:** In-process, strongly typed, synchronous within 1 aggregate/transaction boundary.
   - **Integration Events:** Cross-service, async via **Transactional Outbox** + idempotent consumers (`event_id`). Never chain `Event A -> Handler -> Event B -> Handler -> Event C` blindly (**Event Pinball Architecture**); use an explicit Orchestrator/Saga when ordering matters.

## Deterministic Decision Tree (Couple vs. Decouple vs. Service)

```text
Step A - Are Module A and Module B Truly Coupled? (Run 4-Step Diagnostic):
  Check ALL 4 channels: (1) Static imports, (2) Shared DB tables/state, (3) Shared magic strings/events/URLs,
  (4) Shared ACID invariants/execution order (Dynamic Connascence).

Step B - Should They Be COUPLED or DECOUPLED?
  Do Integrators dominate (ACID transaction, tight workflow/data join, same actor, OR Volatility ~ 0)?
    |-- YES --> [KEEP INTENTIONALLY COUPLED (High Cohesion!)]
    |           Place in same screaming component with direct typed calls (Static Connascence of Name/Type).
    |           DO NOT insert Event Buses, Mediators, shallow pass-through facades, or network hops!
    |-- NO  --> Do Disintegrators dominate (different actors/volatility, independent reuse)?
                  |-- Only in-process modularity needed? --> [PARTIAL or FULL SOURCE BOUNDARY]
                  |                                          Narrow named facade / 1-D Strategy / Full Port.
                  |-- Concrete measured scaling (>3x waste), team deploy contention (>25 devs),
                      or hard fault/security isolation?
                        |-- NO  --> [STAY MODULAR MONOLITH] (Max AI agent velocity + ACID!)
                        |-- YES --> [EXTRACT ONE BOUNDED MONOREPO SERVICE]
                                    Typed contract + Own Private DB + Timeouts + Outbox + Internal Clean Layers.
```

## Closed-Loop Execution Workflow

### Step 1: Map Topology, Run Coupling Audit & Inflection Audit (Feedforward)

```bash
python scripts/boundaries_harness.py map --root .
python scripts/boundaries_harness.py coupling-audit --root .
python scripts/boundaries_harness.py inflection-audit --root .
```

### Step 2: 5-Line Coupling & Boundary Plan Gate (Mandatory Before Editing)

1. **Coupling Diagnosis:** Essential vs. Accidental; Static vs. Dynamic Connascence; Khononov `Strength x Distance x Volatility`.
2. **Integrators vs. Disintegrators Verdict:** Explicitly choose `[KEEP INTENTIONALLY COUPLED]` OR `[PARTIAL/FULL BOUNDARY]` OR `[EXTRACT/MERGE SERVICE]`.
3. **Anti-Toxic-Decoupling Check:** Confirm zero Event-Bus Decoupling Theater, zero Event Pinball chaining, and zero shallow pass-through wrappers.
4. **Data & Latency Contract:** Confirm zero shared DB tables across services, zero N+1 network loops, explicit timeouts, and Transactional Outbox for cross-service writes.
5. **Kitty-Problem & Reversibility Proof:** Confirm internal OCP layers inside services and clean slide-up/slide-down path.

### Step 3: Implement With Balanced Coupling

- Keep cohesive workflows directly typed inside one component; never mask tight coupling behind untyped string event buses or global mediators.
- Isolate true cross-service edges behind typed monorepo contracts, private DBs, explicit timeouts, and Outbox events.

### Step 4: Verify With Dual Sensors (14 Computational Rules + Inferential Rubric)

```bash
python scripts/boundaries_harness.py check --root . --changed-only
python scripts/boundaries_harness.py coupling-audit --root .
```

For brownfield repos, use `--write-baseline .boundaries-baseline.json` and `--baseline .boundaries-baseline.json`. Finish with the **7-Point Inferential Review** (`references/06-boundaries-harness-coupling-audit-and-migration.md`).

### Step 5: Steer (Record Trade-Off Matrix / ADR & Wire Hooks)

Document major coupling/split/merge decisions with `assets/coupling-tradeoff-matrix.template.md` or `assets/boundary-inflection-adr.template.md` and wire `assets/hooks/`.

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "I removed the `import` and used `eventBus.emit('CHARGE')` / `mediator.send('Charge')` - now they're decoupled!" | **Decoupling Theater!** You traded Static Connascence of Name for Dynamic Connascence of Meaning + Execution Order. | Use direct typed calls inside the same bounded component; reserve Integration Events for true cross-boundary async reactions. |
| "Every rule says decouple everything, so let's split Checkout and Inventory Reservation into 2 services with a Saga." | **Toxic Decoupling!** ACID transaction + tight data join are strong Integrators (just like denormalizing past 3NF). | Keep them intentionally coupled inside ONE Modular Monolith transaction until a real scaling/team Disintegrator proves otherwise. |
| "Let me chain `OrderPlaced -> PaymentHandler -> PaymentCaptured -> ShippingHandler -> Shipped` via events." | **Event Pinball Architecture!** Destroys control-flow visibility, creates hidden temporal coupling, and breaks debugging. | Use an explicit synchronous Use Case (in-monolith) or an explicit Orchestrator/Workflow (cross-service) when ordering matters. |
| "Let's wrap this stable internal helper behind an `IHelperBoundary` + `HelperFacade` + `HelperAdapter` just in case." | **Over-Indirection Slop!** Violates Khononov's Low-Volatility valve and creates shallow pass-through wrappers. | Delete shallow pass-through boundaries; keep cohesive non-volatile code direct and simple. |
| "Service B just needs 1 column from Service A's Postgres table; querying it directly is faster." | **Ch. 27 Distributed Monolith!** High Strength + High Distance + High Volatility = lockstep breakage. | Use Service A's typed read contract or async local projection - OR merge A & B back into a Modular Monolith! |
| "I'll call `fetch('http://inventory-svc:8080/' + id)` inside `for (const item of items)`." | N+1 network chattiness (Ch. 18), hardcoded URI, and infinite default timeout. | Batch into 1 request, inject base URL from `Main`, and pass explicit `AbortSignal.timeout(...)`. |

## Reference Map (Load Selectively On Demand)

- **Balanced Coupling Doctrine (Khononov Formula, 3NF/Denormalization Analogy, 9 Connascence Types, Integrators vs. Disintegrators, Toxic Decoupling & Decoupling Theater):** `references/01-coupling-doctrine-khononov-connascence-and-toxic-decoupling.md`
- **Ch. 16 & 18 Elastic Decoupling Modes, Boundary Anatomy, Latency Law, Threads != Boundaries & 2026 `ModulithBench` Evidence:** `references/02-decoupling-modes-and-boundary-anatomy.md`
- **Ch. 24 Partial Boundaries (Skip Last Step, Strategy, Facades, Erosion) & Ch. 25 Multi-Stream Inflection Point Rule:** `references/03-partial-boundaries-and-inflection-point.md`
- **Ch. 27 Services Great & Small: The Two Fallacies, The Kitty Problem & Component-Based Services:** `references/04-services-fallacies-and-the-kitty-problem.md`
- **2026 Distributed Monolith Anti-Patterns, Domain vs. Integration Events, Event Pinball Cure, Outbox, Idempotency & OTel:** `references/05-distributed-monolith-events-and-agentic-services.md`
- **2x2 Control Matrix, `boundaries_harness.py` V2 (`map`/`coupling-audit`/`inflection-audit`/`check` 14 Rules), Failure Modes & 7-Point Rubric:** `references/06-boundaries-harness-coupling-audit-and-migration.md`

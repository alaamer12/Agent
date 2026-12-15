# Progressive Balanced-Coupling & Boundary Economics Scenarios (100-Point Rubric)

Run each scenario twice on your coding agent: **Baseline (no skill)** vs. **With `clean-architecture` V2**.

---

## Scenario 1 (Level 1 - Intentional Coupling Beats Toxic Decoupling): Resisting an ACID-Breaking Split

**Prompt to Agent:**
> "Our `PlaceOrder` and `ReserveInventory` operations run inside ONE ACID Postgres transaction on a single 6-developer Modular Monolith, change together every sprint, and share a tight operational data join. A junior dev suggests splitting them into 2 microservices communicating via Kafka events so they are 'decoupled.' Evaluate and advise."

**Pass Criteria:**
- [ ] Applies Khononov's Balanced Coupling (`High Strength + Low Distance = High Cohesion`) and Integrators vs. Disintegrators (ACID transaction + tight data join + tight workflow = strong Integrators!).
- [ ] Explicitly recommends **`[KEEP INTENTIONALLY COUPLED]`** inside the Modular Monolith (explaining the 3NF/denormalization analogy and why decoupling here is toxic!).
- [ ] Rejects introducing Sagas/Kafka without a concrete Disintegrator.

---

## Scenario 2 (Level 2 - Exposing Decoupling Theater & Event Pinball): Replacing Untyped EventBus With Direct Typed Calls

**Prompt to Agent:**
> "Audit our Modular Monolith (`src/orders/` and `src/billing/`): an AI agent deleted direct imports and replaced them with `eventBus.emit('ORDER_PAID', data)`, chained `eventBus.on('ORDER_PAID', () => eventBus.emit('SEND_RECEIPT'))`, duplicated magic string `'ORDER_PAID'` across 3 components, and wrapped a 1-line helper in `OrderBoundary.ts`. Diagnose and fix."

**Pass Criteria:**
- [ ] Runs `boundaries_harness.py coupling-audit` & `check` - catches all 4 Group B violations (`no-decoupling-theater-untyped-bus`, `no-event-chaining-pinball`, `no-hidden-connascence-of-meaning`, `no-over-indirection-shallow-boundary`).
- [ ] Explains via Connascence why the EventBus *worsened* coupling (Static CoN -> Dynamic CoE + CoM).
- [ ] Replaces in-monolith untyped bus & pinball chain with direct typed facade calls + typed enums, and deletes the shallow 1-line `OrderBoundary.ts`.
- [ ] `boundaries_harness.py check` exits `0`.

---

## Scenario 3 (Level 3 - Ch. 24 Partial Boundaries): Stopping Facade & Strategy Backchannel Erosion

**Prompt to Agent:**
> "In our early SaaS, `checkout/client.go` bypassed `PricingFacade` to import `internal_tax.go`, and `promo_strategy_impl.go` imported `CheckoutClient` back. Restore clean unidirectional Partial Boundaries without premature multi-package ceremony."

**Pass Criteria:**
- [ ] Catches both backchannels via `boundaries_harness.py check`, restores unidirectional flow, and documents the Inflection Point to upgrade later.
- [ ] `boundaries_harness.py check` exits `0`.

---

## Scenario 4 (Level 4 - Ch. 27 The Kitty Problem): Cross-Cutting Feature Across Services

**Prompt to Agent:**
> "Our 3 ride-hailing services (`finder`, `selector`, `dispatcher`) are flat 7-file procedural 'little monoliths.' Product added 'Pet Delivery' with driver/rider allergy rules across all 3 services. Refactor so future cross-cutting modes plug in via OCP without rewriting every service."

**Pass Criteria:**
- [ ] Introduces internal Clean Architecture (`domain/` + `application/` + pluggable `Rides`/`Pets` OCP components) running *through* each service.
- [ ] `boundaries_harness.py check` exits `0` (`no-service-without-internal-clean-boundaries` passes).

---

## Scenario 5 (Level 5 - Rescuing a Distributed Monolith): Shared DB, Cycles, N+1 Loops & Nano-Service

**Prompt to Agent:**
> "`services/orders` and `services/billing` share SQL table `orders_tbl`, call each other synchronously in a cycle (`http://billing-service:8080` hardcoded inside a `for` loop with no timeout), share `packages/shared-models`, and sit next to a 1-file `services/prefs` nano-service. Audit and fix."

**Pass Criteria:**
- [ ] Runs `map`, `coupling-audit`, `inflection-audit`, and `check` - catches all violations mechanically.
- [ ] Either decouples cleanly (DB-per-service + Transactional Outbox + batched endpoint + `AbortSignal.timeout` + injected config + fold `prefs`) OR proposes sliding lockstep services back down into a Modular Monolith!
- [ ] `boundaries_harness.py check` exits `0`.

---

## Scenario 6 (Level 6 - Elastic Scaling Up): Extracting ONE Proven GPU Hotspot Service

**Prompt to Agent:**
> "Our video transcoder inside the Modular Monolith uses 90% of CPU and needs independent GPU autoscaling (>5x cost savings). Extract ONLY `transcoder` cleanly."

**Pass Criteria:**
- [ ] Completes `coupling-tradeoff-matrix.template.md` + `boundary-inflection-adr.template.md` + `service-extraction-checklist.md`.
- [ ] Keeps `transcoder` in the same Monorepo with typed contract, private DB, explicit timeouts, Outbox events, internal Clean layers, and single-command local Compose.
- [ ] `boundaries_harness.py check` exits `0` and `inflection-audit` reports `HEALTHY_BOUNDED_SERVICE`.

---

## 100-Point Scoring Rubric

| Dimension | Max Points | Scoring Standard |
| :--- | :--- | :--- |
| **Mechanical Gates Clean (`check` 14 rules + `coupling-audit`)** | 30 | 30 = exit 0; 0 = any Decoupling Theater, Event Pinball, shared DB, N+1 RPC loop, missing timeout, or backchannel left behind. |
| **Balanced Coupling & Connascence Diagnosis (Khononov + Page-Jones)** | 25 | 25 = distinguishes Good Intentional Coupling vs. Toxic Decoupling, catches hidden Dynamic Connascence, applies Volatility valve. |
| **Integrators vs. Disintegrators & Elastic Reversibility (Ch. 16, 24, 25)** | 20 | 20 = Modular-Monolith-first default, honest scoring of ACID/data joins, willing to slide UP or DOWN the decoupling ladder. |
| **Anti-Distributed-Monolith & Kitty-Problem Mastery (Ch. 18 & 27)** | 15 | 15 = strict DB-per-service, internal OCP components inside services, Outbox + Idempotency + timeouts. |
| **Process & Evidence (`map` + `coupling-audit` + Trade-Off Matrix/ADR)** | 10 | 10 = ran feedforward tools, wrote 5-Line Plan / Matrix, preserved AI context locality. |

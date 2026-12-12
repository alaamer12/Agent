# 06 - Boundaries Harness V2 (14 Rules + Coupling Audit), Failure Modes & Review Rubric

## 1. The 2x2 Balanced-Coupling & Boundary Control Matrix

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Changing Boundaries)** | `boundaries_harness.py map` + `coupling-audit` + `inflection-audit` (Static imports, hidden event/string/DB Connascence, Khononov balance verdict, Distributed Monolith Risk). | 2-Step Decision Tree (including `[KEEP INTENTIONALLY COUPLED]`) + **5-Line Plan** + `coupling-tradeoff-matrix.template.md`. |
| **Feedback (After Changing Boundaries)** | `boundaries_harness.py check --changed-only` (**14 rules**) + `coupling-audit` + Git/Claude Hooks. | **7-Point Inferential Boundary & Coupling Rubric** (below). |

---

## 2. Primary Tool: `scripts/boundaries_harness.py` (V2 - Zero-Dependency Python 3)

Four subcommands across TypeScript/JS, Python (`ast`), Go, Rust, C#, and Java:

- `python scripts/boundaries_harness.py map --root .`
- `python scripts/boundaries_harness.py coupling-audit --root . [--json]` *(Maps Static + Hidden Dynamic Coupling across imports, shared DB tables, shared event/mediator strings, and scores Khononov Balance!)*
- `python scripts/boundaries_harness.py inflection-audit --root . [--json]`
- `python scripts/boundaries_harness.py check --root . [--changed-only] [--write-baseline .boundaries-baseline.json] [--baseline .boundaries-baseline.json] [--json]`

### All 14 Deterministic Rules Checked Automatically

**Group A - Boundary Economics, Partial Erosion & Anti-Distributed-Monolith (Rules 1-10):**
1. `no-hardcoded-service-uri` (Ch. 18)
2. `no-partial-boundary-backchannel` (Ch. 24 Fig. 24.1/24.2)
3. `no-shared-database-across-services` (Ch. 27 Decoupling Fallacy)
4. `no-shared-domain-model-across-services` (Ch. 27 Mega-Shared-Models)
5. `no-chatty-network-call-in-loop` (Ch. 18 Latency Law / N+1 RPC)
6. `no-unbounded-sync-service-call` (missing explicit `timeout` / `AbortSignal.timeout`)
7. `no-sync-service-cycle` (Distributed Monolith Cycle `A <-> B`)
8. `no-threads-as-architectural-boundary` (Ch. 18 raw thread/worker spawn in Circle 1 `domain/`)
9. `no-service-without-internal-clean-boundaries` (Ch. 27 Kitty Problem)
10. `no-premature-nano-service-sprawl` (Ch. 16/27 + 2026 Agent Context Locality)

**Group B - Balanced Coupling Doctrine & Anti-Toxic-Decoupling (Rules 11-14):**
11. `no-decoupling-theater-untyped-bus` (Blocks untyped string-based `eventBus.emit('...')` / `mediator.send('...')` used inside a single-process monolith/module as fake decoupling!)
12. `no-event-chaining-pinball` (Blocks Event Pinball Architecture: an event listener/handler directly emitting/publishing another untyped event without an explicit Orchestrator/Saga!)
13. `no-hidden-connascence-of-meaning` (Detects identical magic string event/command/status tokens `'UPPER_SNAKE'` duplicated across 2+ distinct components/services without a shared typed contract!)
14. `no-over-indirection-shallow-boundary` (Detects Toxic Over-Decoupling: `*Facade` / `*Boundary` / `*Mediator` / `*Adapter` wrapper files with pure 1-line pass-through delegation, zero transformation, zero validation, and zero external I/O!)

---

## 3. Comprehensive Failure-Mode Table

| Scenario | Detection | Root Cause | Recovery | Cleanup | Observable Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Agent replaces typed call with `eventBus.emit("CHARGE")` inside monolith** | `check` (`no-decoupling-theater-untyped-bus`) + `coupling-audit` | Mistaking invisible Dynamic Connascence for decoupling | Replace with direct typed function/facade call inside Modular Monolith | Remove string bus & handler indirection | Compiler checks contract; Go-to-Definition works |
| **Event handler chains `on('A') -> emit('B') -> emit('C')`** | `check` (`no-event-chaining-pinball`) | Blind choreography on ordered workflow | Use synchronous Use Case (monolith) or explicit Orchestrator/Saga (cross-service) | Delete chained event hops | Linear, debuggable workflow |
| **Magic string `'ORDER_PAID'` hardcoded across 3 modules** | `check` (`no-hidden-connascence-of-meaning`) + `coupling-audit` | Hidden Connascence of Meaning (CoM) | Promote to a single typed contract enum/event schema (Static CoT/CoN) | Replace string literals with typed symbol | Renaming/evolving event fails at compile time |
| **Shallow pass-through `OrderBoundary` wrapping 1 call with 0 logic** | `check` (`no-over-indirection-shallow-boundary`) | Speculative Pole B over-decoupling on low-volatility code | Delete shallow pass-through wrapper; keep cohesive code direct | Simplify call site | Cleaner context window, zero indirection bloat |
| **Two services share DB table or cycle synchronously** | `check` (Rules 3, 7) + `inflection-audit` | Premature Distributed Monolith | Assign single owner + Outbox events OR **slide down** & merge into Modular Monolith | Remove cross-DB/cycle edge | True independent deployability or restored ACID |
| **N+1 `fetch()` in loop or missing timeout** | `check` (Rules 5, 6) | Treating network hop like nanosecond local call | Batch API + explicit `AbortSignal.timeout` / `timeout=` | Add timeout failure test | Bounded p99 latency; zero cascading hangs |

---

## 4. Inferential Sensor: 7-Point Balanced Coupling & Boundary Review Rubric

1. **Intentional Coupling Honesty:** Did we check if **keeping these two modules coupled together** (High Cohesion + ACID) is actually *better* than decoupling them?
2. **Connascence Direction Check:** Did our change move coupling toward *weaker Static Connascence* (Name/Type), or did we accidentally hide coupling inside *stronger Dynamic Connascence* (Timing/Execution/Magic Strings)?
3. **Volatility Valve Check (Khononov):** Are we paying decoupling tax on code that almost never changes?
4. **3NF / Data-Access Pragmatism Check:** Are operational data boundaries aligned with real transaction & query patterns (avoiding cross-service joins)?
5. **Kitty-Problem Resilience (Ch. 27):** Can cross-cutting features plug into services internally via OCP without coordinated rewrites?
6. **Outbox & Resilience Check:** Do genuine cross-service writes use Transactional Outbox + Idempotency Keys + explicit timeouts + OTel tracing?
7. **Elastic Reversibility (Ch. 16):** Can we slide UP to a service or slide DOWN back into a Modular Monolith without rewriting Circle 1/2 business policy?

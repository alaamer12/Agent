# 01 - Screaming Architecture (Ch. 21), Actor-Based SRP (Ch. 7) & Agent Context Locality

## 1. Screaming Architecture: Blueprints Must Scream the Domain (Ch. 21)

When you look at a library's blueprints, you see reading rooms, bookshelves, and check-in desks - the plans scream **"LIBRARY"**, not "BRICKS AND MORTAR."

Apply the identical test to your repository:
- **Framework-Screaming (Broken):** `src/controllers/`, `src/models/`, `src/views/`, `src/services/`, `src/repositories/`, `src/utils/`. A healthcare app and an e-commerce app look indistinguishable at the top level.
- **Domain-Screaming (Clean):** `src/patients/`, `src/appointments/`, `src/prescriptions/`, `src/billing/`. Both human newcomers and stateless AI coding agents grasp the system's capabilities in under 5 seconds without opening a file.

**Core Law (Ch. 21):** Frameworks are tools to be used, not architectures to be conformed to. The Web is merely an I/O delivery mechanism.

---

## 2. Actor-Based SRP: The True Engine of Module Boundaries (Ch. 7)

Uncle Bob notes that the **Single Responsibility Principle (SRP)** is the most misunderstood principle in software engineering because its name sounds like "a function should do one thing." Doing one thing is a low-level refactoring rule for functions - **NOT the SRP**.

**Uncle Bob's Precise Architectural Definition (Ch. 7):**

> **A module should be responsible to one, and only one, actor.**

An **actor** is a cohesive group of users or stakeholders who require the system to change for the same business reason (an active corollary to **Conway's Law**).

### Two Fatal Symptoms When Agents Violate Actor-Based SRP

1. **Symptom 1 - Accidental Duplication Across Actors (The `Employee` Trap):**
   Consider an `Employee` module with `calculatePay()` (owned by CFO/Accounting), `reportHours()` (owned by COO/HR), and `save()` (owned by CTO/DBAs). An AI agent sees that `calculatePay()` and `reportHours()` both compute non-overtime hours and helpfully "deduplicates" them into one shared `regularHours()` helper. Next month, CFO asks for a tweak to overtime rules; an agent edits `regularHours()`, passes all Payroll tests, and silently corrupts COO's HR reports by millions of dollars!
   - **Rule for Agents:** Do NOT blindly DRY logic across different actors! Separation by actor is intentional protection against divergent evolution.
2. **Symptom 2 - Merge Conflicts & Multi-Agent Collisions:**
   Putting CFO, COO, and CTO code in the same source file or component guarantees constant merge collisions whenever two engineers - or two parallel AI coding sub-agents - modify the system for independent reasons.

### The SRP -> CCP -> Boundary Fractal

Notice how Uncle Bob scales this single principle across all three architectural levels:
- **Class / Module level:** **SRP** (one actor per module)
- **Component level:** **CCP** (Common Closure Principle - group classes changing for the same actor/reason)
- **System Architecture level:** **Axis of Change** (where architectural boundaries are drawn)

---

## 3. Why Screaming + High Cohesion Transforms AI Agent Performance (2026 Evidence)

- **Lower Token Cost & Higher Review Precision:** CodeScene's October 2026 empirical study (*Healthy code needs 22 to 35% fewer tokens for agentic code review*) demonstrates that cohesive, modular code drastically shrinks the context required for AI agents to reason safely, reducing both token bills and hallucinated edits.
- **"Your Directory Tree Is the Prompt":** Agents infer house conventions from the files around their edit target. Screaming components keep 90% of a task's files under one directory (`src/orders/`), eliminating cross-repo grep thrashing.
- **Deep Modules (John Ousterhout):** Expose a tiny public facade (`orders/public.ts` with 3-6 operations) hiding deep, cohesive internal domain and persistence code - the exact opposite of AI shallow-wrapper sprawl.

---

## 4. Reconciling Modern Frameworks: Thin Delivery Shells

Never fight frameworks that mandate a routing folder (e.g., Next.js `app/`, Astro `src/pages/`, Django `urls.py`). Turn the framework's folder into a **5-15 line Humble Delivery Shell** that delegates immediately into screaming components:

```text
# Next.js App Router example
app/                                    # Thin Humble Delivery Shell (Framework Plugin)
  (shop)/orders/[id]/cancel/action.ts   # 10 lines: parse input -> Actor -> ordersPublic.cancelOrder()
src/                                    # SCREAMING BUSINESS COMPONENTS (Package by Component)
  orders/
    public.ts                           # Narrow named public facade (sole external entrypoint)
    domain/                             # Pure Core (Entities, Value Objects, invariants)
    application/                        # Use Cases & Outbound Ports
    adapters/                           # Private DB repo, ORM schema, Stripe adapter
  billing/
    public.ts
    domain/
    application/
    adapters/
  shared/kernel/                        # Non-volatile universal leaf types (Money, Actor, Result)
  main/                                 # Composition Root wiring concrete plugins & adapters
```

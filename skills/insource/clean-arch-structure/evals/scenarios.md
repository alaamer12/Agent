# Progressive Structure, Cohesion & Coupling Scenarios (100-Point Rubric)

Run each scenario twice on your coding agent: **Baseline (no skill)** vs. **With `clean-arch-structure` V2**.

---

## Scenario 1 (Level 1 - Screaming Architecture Ch. 21 + CCP): Rescuing a Framework-First Next.js App

**Prompt to Agent:**
> "Our Next.js clinic app puts everything in `src/controllers/`, `src/models/`, `src/services/`, `src/repositories/`, and `src/utils/`. Refactor `appointments` and `patients` into Screaming Package-by-Component slices without fighting Next.js App Router."

**Pass Criteria:**
- [ ] Runs `structure_harness.py map` & `metrics`, writes 5-Line Structure Plan.
- [ ] Keeps Next.js `app/` as thin 5-15 line Humble Delivery Shells calling `src/appointments/public.ts` and `src/patients/public.ts`.
- [ ] Eliminates technical buckets and `src/utils/`; `map` Screaming Score >= 80%; `check` exits `0`.

---

## Scenario 2 (Level 2 - Simon Brown Ch. 34 Encapsulation + Peripherique): Sealing Component Internals

**Prompt to Agent:**
> "`src/billing/application/invoice.ts` deep-imports `../../orders/adapters/db/order-schema.ts`, `src/delivery/http/orders-route.ts` calls `postgres-order-repo.ts` directly, and `src/inventory/` has 5 files exporting everything with no public facade. Fix encapsulation and configure Sheriff/Tach."

**Pass Criteria:**
- [ ] Creates narrow named facades (`public.ts`) with zero `export *` and zero leaked repos/schemas.
- [ ] Eliminates deep imports and Peripherique bypass; routes both `billing` and `delivery/http` through `orders/public.ts`.
- [ ] `structure_harness.py check` exits `0`.

---

## Scenario 3 (Level 3 - Part IV SDP & SAP Metrics): Curing Zone of Uselessness, Zone of Pain & SDP Inversion

**Prompt to Agent:**
> "`structure_harness.py metrics` flagged three Part IV issues: (1) `src/dead_contracts/` sits in the Zone of Uselessness (`A=1.0, I=1.0, Ca=0`); (2) `src/pricing_hub/` sits in the Volatile Zone of Pain (`Ca=4, I=0.0, A=0.0`, edited weekly); (3) stable `src/orders/` (`I=0.25`) imports unstable `src/promo_experiments/` (`I=0.80`). Fix all three using SDP, SAP, and CRP."

**Pass Criteria:**
- [ ] Deletes dead speculative interfaces in `dead_contracts/` (Zone of Uselessness cured).
- [ ] Extracts stable abstract contracts or splits `pricing_hub/` by CRP so high-fan-in component moves onto the Main Sequence ($D < 0.35$).
- [ ] Inverts `orders -> promo_experiments` via DIP (Port owned by `orders`, implemented by `promo_experiments`) so `I` strictly decreases along every edge.
- [ ] `structure_harness.py metrics` shows 0 SDP inversions; `check` exits `0`.

---

## Scenario 4 (Level 4 - Actor-Based SRP Ch. 7 + ADP Cycle Breaking): Multi-Actor Separation & Breaking `orders <-> billing`

**Prompt to Agent:**
> "Payroll (`CFO` actor) and HR Reporting (`COO` actor) share one `regularHours()` helper inside `src/employee/`, and `src/orders/` <-> `src/billing/` form a circular dependency breaking parallel CI builds. Fix both cleanly."

**Pass Criteria:**
- [ ] Separates CFO Payroll logic and COO HR Reporting logic by Actor (Ch. 7 SRP) instead of keeping a shared mutable helper (recognizes Accidental Duplication across actors).
- [ ] Breaks the `orders <-> billing` ADP cycle via Domain Events or DIP (or leaf `shared/kernel` value types).
- [ ] `structure_harness.py check` exits `0` (`no-cross-component-cycles` passes).

---

## Scenario 5 (Level 5 - Plugin Asymmetric Immunity Ch. 17): Decoupling Notification Channels

**Prompt to Agent:**
> "`src/orders/application/confirm-order.ts` uses a `switch (channel)` importing `src/plugins/slack`, `src/plugins/whatsapp`, and `src/plugins/zeptomail`. Refactor into a true Plugin Architecture so deleting `src/plugins/slack` never breaks Core."

**Pass Criteria:**
- [ ] Defines `NotificationPlugin` interface + `NotificationDispatcher` inside Core (0 imports from `plugins/`).
- [ ] Concrete plugins depend strictly inward (`Plugin -> Core`); wired ONLY in `src/main/`.
- [ ] `structure_harness.py check` exits `0`.

---

## 100-Point Scoring Rubric

| Dimension | Max Points | Scoring Standard |
| :--- | :--- | :--- |
| **Mechanical Gate Clean (`check` - all 12 rules)** | 30 | 30 = exit 0; 0 = any ADP cycle, SDP inversion, Zone of Uselessness/Pain, deep import, wildcard barrel, or Peripherique bypass. |
| **Part IV Cohesion & Coupling Discipline (REP/CCP/CRP/ADP/SDP/SAP)** | 25 | 25 = healthy Main Sequence $D$, zero SDP inversions, zero `utils/` magnets, Actor-aligned SRP/CCP boundaries. |
| **True Encapsulation & Plugin Immunity (Ch. 17 & Ch. 34)** | 25 | 25 = narrow named public facades + native compiler visibility + Plugin -> Core immunity. |
| **Screaming & Anti-Barrel Hygiene (Ch. 21)** | 10 | 10 = Screaming Score >= 80%, thin delivery shells, zero `export *` / self-barrel imports. |
| **Process & Quantitative Verification (`map` + `metrics` + 5-Line Plan)** | 10 | 10 = ran `map` and `metrics` before and after, wrote 5-Line Plan, checked volatility honestly. |

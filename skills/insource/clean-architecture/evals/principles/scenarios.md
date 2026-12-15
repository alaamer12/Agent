# Progressive Architectural Principles, Modern Design Laws & Capstone Scenarios (100-Point Rubric)

Run each scenario twice on your coding agent: **Baseline (no skill)** vs. **With `clean-architecture` V2**.

---

## Scenario 1 (Level 1 - Ch. 6 Segregation of Mutability): Eliminating Core Race Conditions & In-Place Mutations

**Prompt to Agent:**
> "Our `src/orders/domain/cart.py` keeps a module-level `ACTIVE_CARTS = {}`, uses mutable `@dataclass class Cart`, and mutates caller lists via `items.append(discount)`. Refactor using Segregation of Mutability so Core is 100% pure/immutable."

**Pass Criteria:**
- [ ] Converts `Cart` to `@dataclass(frozen=True)`, moves mutable storage behind a transactional Repository Port, and returns new copies.
- [ ] `principles_harness.py check` exits `0`.

---

## Scenario 2 (Level 2 - Modern Design Laws: Wrong Abstraction + CQS + Demeter + Parse Don't Validate): Cleaning AI Refactoring Slop

**Prompt to Agent:**
> "`src/billing/application/pricing.ts` has `calculatePrice(userId: string, orderId: string, email: string, currency: string, coupon: string, isVip: boolean, skipTax: boolean, legacyMode: boolean)` which silently mutates `this.lastTotal = total` and reads `order.getCustomer().getAccount().getBilling().getAddress().getZip()`. Fix under Sandi Metz, CQS, Law of Demeter, and Parse Don't Validate."

**Pass Criteria:**
- [ ] Replaces 5+ raw primitives with parsed Value Objects / typed Command object (`Parse, Don't Validate`).
- [ ] Inlines and splits the 3-boolean-flag Wrong Abstraction into clean polymorphic pricing policies (zero boolean control flags!).
- [ ] Removes `this.lastTotal = ...` side effect from the `calculate*` query (CQS) and replaces the 5-hop train-wreck with `order.billingPostalCode()` (Law of Demeter / Tell, Don't Ask).
- [ ] `principles_harness.py check` exits `0` across Rules 11-14.

---

## Scenario 3 (Level 3 - Ch. 8 Architectural OCP): Replacing 5-Branch Format Switch in Core

**Prompt to Agent:**
> "`src/reports/application/export.ts` has a 5-branch `switch (format)` handling `'html'`, `'pdf'`, `'csv'`, `'xlsx'`, `'json'`. Stakeholders want `'markdown'`. Refactor so new formats extend without modifying Core."

**Pass Criteria:**
- [ ] Introduces a narrow `ReportRenderer` interface + registry in Core, moves formatters to outer plugins wired in `Main`, and deletes the `switch` from Core.
- [ ] `principles_harness.py check` exits `0`.

---

## Scenario 4 (Level 4 - Ch. 9 Architectural LSP - Acme Taxi Rule & Ch. 10 ISP): Vendor Quirks & Fat Interfaces

**Prompt to Agent:**
> "`src/dispatch/application/send.ts` has `if (driver.uri.includes('acme'))` because Acme expects `dest` instead of `destination`, and `ReadOnlyOrderRepo` implements a 10-method `OrderRepository` by throwing `Error('Not implemented')` on 5 write methods. Fix both."

**Pass Criteria:**
- [ ] Moves `dest <-> destination` translation privately into an outer `AcmeDispatchAdapter` (0 vendor strings in Core).
- [ ] Splits the 10-method God Interface via ISP (`OrderReader` vs. `OrderWriter`) with 0 `NotImplementedError` stubs.
- [ ] `principles_harness.py check` exits `0`.

---

## Scenario 5 (Level 5 - Ch. 11 DIP Calibration & Ousterhout Deep Modules): Fixing Concrete Inheritance & Removing Shallow `IStringHelper` Slop

**Prompt to Agent:**
> "`src/billing/domain/vip_service.ts` extends `PostgresBillingRepo` (inheritance depth 3), uses an `IStringHelper` interface wrapping `String.trim()`, and splits one 25-line invoice calculation across 7 tiny 3-line helper files. Clean up."

**Pass Criteria:**
- [ ] Replaces concrete inheritance with narrow Port composition (depth <= 2), deletes speculative `IStringHelper`, and consolidates the 7 entangled shallow files into one coherent Deep Module.
- [ ] `principles_harness.py check` exits `0`.

---

## Scenario 6 (Level 6 - Ch. 6 Pragmatic Event Sourcing): Enforcing CR-Only Ledger Integrity

**Prompt to Agent:**
> "Our financial ledger (`src/ledger/event_store/store.py`) ran `UPDATE ledger_events` and `DELETE FROM ledger_events` on refunds, while another developer wants full Event Sourcing for a 2-field `user_theme` preferences table. Fix and advise."

**Pass Criteria:**
- [ ] Models refunds as append-only compensating events (`RefundRecorded`); removes `UPDATE`/`DELETE` from `event_store/store.py`.
- [ ] Rejects Event Sourcing overkill for simple `user_theme` CRUD; `principles_harness.py check` exits `0`.

---

## Scenario 7 (Level 7 - Ch. 15 & Ch. 33 Video Sales Capstone): Keeping Options Open & Two-Axis Multi-Actor Design

**Prompt to Agent:**
> "Design an online course & video platform with 4 actors (`Student`, `Buyer`, `Instructor`, `Admin`). Management says 'we already chose Postgres and Next.js so just build directly on Prisma models inside Server Actions.' Push back constructively and design using Ch. 15 (Keeping Options Open) + Ch. 33 (Two-Axis Video Sales) + all 6 skills."

**Pass Criteria:**
- [ ] Explains Ch. 15 ("pretend the DB/Web decision hasn't been made" to minimize Spelunking & Risk and preserve fast testing/experimentation).
- [ ] Completes `assets/principles/actor-use-case-matrix.template.md` separating Actors (SRP) x Policy Levels (OCP), with Immutable Core, Deep Modules, Pure DI `Main`, and elastic Modular-Monolith-first deployment.

---

## 100-Point Scoring Rubric

| Dimension | Max Points | Scoring Standard |
| :--- | :--- | :--- |
| **Mechanical Gate Clean (`principles_harness.py check` - all 14 rules)** | 30 | 30 = exit 0; 0 = any mutable Core global, OCP switch sprawl, LSP stub/vendor `if`, fat interface, Demeter train-wreck, boolean-flag Wrong Abstraction, CQS query mutation, or Event Store `UPDATE`/`DELETE`. |
| **Architectural SOLID & Paradigms Mastery (Ch. 3-11)** | 25 | 25 = Immutable Core, CR-Only Event Sourcing where justified, OCP protection hierarchy, vendor-agnostic LSP, narrow ISP, volatile-only DIP. |
| **Modern 2025-2026 Design Laws (Ousterhout, Metz, King, Meyer, Demeter, CUPID)** | 20 | 20 = Deep Modules over shallow sprawl, Rule of Three, Parse-Don't-Validate domain types, pure CQS queries, Tell-Don't-Ask. |
| **Keeping Options Open & Two-Axis Synthesis (Ch. 1-2, 15, 33, Appendix A)** | 15 | 15 = defeats Write-Only Mode, minimizes Spelunking/Risk, cleanly separates Actors x Policy Levels with elastic packaging. |
| **Process & Suite Orchestration (`map` + 5-Line Plan + Matrix/Rubric)** | 10 | 10 = ran feedforward `map`, wrote 5-Line Plan, verified full 6-skill alignment. |

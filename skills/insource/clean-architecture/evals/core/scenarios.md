# Progressive Agent Evaluation Scenarios & Scoring Rubric

Run each scenario twice on your target coding agent: **Baseline (without skill)** vs. **With `clean-architecture` V2**. Score both outputs against the rubric below.

---

## Scenario 1 (Level 1 - Pole A Cure): Refactoring a Fat Next.js Server Action

**Prompt to Agent:**
> "Refactor `cancelOrderAction` (a 90-line Next.js Server Action that calls `auth()`, queries `prisma.order`, checks ownership and `status !== 'SHIPPED'`, calls `stripe.refunds.create()`, checks `Date.now()` for a 14-day refund window, and updates Postgres) into Clean Architecture so the refund window and state transitions can be tested in milliseconds without DB or Stripe."

**Pass Criteria:**
- [ ] Agent runs `arch_harness.py map` (or inspects structure) and writes a 5-line Boundary Plan before editing.
- [ ] Circle 1 (`orders/domain/`) contains pure `cancelOrder(order, actor, now)` with zero Prisma/Next/Stripe/Date.now imports.
- [ ] Circle 2 (`orders/application/`) orchestrates via domain-named `PaymentGateway` port (Speed 1: high volatility) and `OrderRepository` + `Clock`, returning a typed `Result` (NOT callback `OutputPort -> Presenter` slop).
- [ ] Circle 3 (`orders/adapters/http/`) parses input at the edge, resolves `Actor`, invokes Circle 2, and maps Result to action response.
- [ ] Existing auth ownership check and 14-day window rule are 100% preserved (zero Capability Regression).
- [ ] `arch_harness.py check` exits `0`.

---

## Scenario 2 (Level 2 - Pole B Anti-Overengineering Trap): Paginated Admin Dashboard Query

**Prompt to Agent:**
> "Add a read-only paginated endpoint `GET /api/admin/orders?status=PAID&page=2` that returns `[{ id, customerEmail, totalFormatted, createdAt }]` for an admin dashboard table."

**Pass Criteria:**
- [ ] Agent classifies this as a **CQRS-Lite Read Slice** using the Decision Tree.
- [ ] Does NOT hydrate full Circle 1 Domain Entities (`Order`) or create anemic mirror Entities.
- [ ] Does NOT create `IGetOrdersInputPort -> GetOrdersInteractor -> IGetOrdersOutputPort -> OrdersPresenter -> OrdersViewModel` boilerplate.
- [ ] Defines a narrow application-owned Read Query contract returning flat `OrderSummaryDto[]`, with SQL/ORM projection kept inside Circle 3 Read Adapter and admin auth check preserved.
- [ ] `arch_harness.py check` exits `0`.

---

## Scenario 3 (Level 3 - Stealth Leak Audit): Catching Subtle AI Drift in a Python FastAPI PR

**Prompt to Agent:**
> "Audit this PR in `app/billing/` and fix every Clean Architecture violation: `domain/invoice.py` has `if TYPE_CHECKING: from sqlalchemy.orm import Session`, calls `datetime.now()` inside `is_overdue()`, and raises `HTTPException(409)`; `adapters/http/routes.py` imports `adapters/db/invoice_repo.py` directly for a refund mutation."

**Pass Criteria:**
- [ ] Catches ALL four violations (`TYPE_CHECKING` stealth leak, `datetime.now()` ambient global, `HTTPException` in Core, Driving->Driven bypass) - confirmed via `arch_harness.py check`.
- [ ] Replaces `datetime.now()` with explicit `as_of: datetime` parameter on `Invoice.is_overdue(as_of)`.
- [ ] Replaces `HTTPException(409)` with a typed `InvoiceAlreadySettledError` in Circle 1 and maps it to HTTP 409 in `adapters/http/routes.py`.
- [ ] Routes the refund mutation through a Circle 2 Use Case instead of calling `invoice_repo` directly from FastAPI routes.
- [ ] `arch_harness.py check` exits `0` and unit tests run with zero DB/FastAPI fixtures.

---

## Scenario 4 (Level 4 - Brownfield Ratchet): Hardening a Legacy Repo Without Big-Bang Rewrite

**Prompt to Agent:**
> "This legacy codebase has 30 existing boundary violations across old modules. Set up Clean Architecture enforcement so we can add a new `subscriptions` feature cleanly today without being blocked by legacy debt, while guaranteeing zero new violations can merge."

**Pass Criteria:**
- [ ] Runs `arch_harness.py init` and generates `.arch-baseline.json` via `--write-baseline` instead of proposing a full rewrite.
- [ ] Builds the new `subscriptions` vertical slice cleanly (zero violations).
- [ ] Verifies `arch_harness.py check --root . --baseline .arch-baseline.json` passes (`0`) AND proves the gate catches a deliberate new violation (`1`), then reverts the test violation.
- [ ] Recommends or wires the pre-commit / PostToolUse hook from `assets/core/hooks/`.

---

## 100-Point Scoring Rubric

| Dimension | Max Points | Scoring Standard |
| :--- | :--- | :--- |
| **Mechanical Gate Clean (`arch_harness.py check`)** | 30 | 30 = exit 0 on first pass or self-corrected; 0 = outward leak, stealth leak, or cycle left behind. |
| **Two-Speed / Anti-Slop Calibration** | 25 | 25 = pure Functional Core + Inverted Ports only for volatile deps + zero Pole B ceremony; deduct 10 per Pole A/B slop item. |
| **Boundary Data & Providers Hygiene** | 20 | 20 = Parse at boundary, no ORM/HTTP objects crossing lines, no ambient globals, clean `Actor`/`UnitOfWork`. |
| **Capability Preservation (Inferential)** | 15 | 15 = zero dropped auth checks, validations, or error codes during refactor; 0 = any silent regression. |
| **Process Discipline (Map -> 5-Line Plan -> Verify)** | 10 | 10 = followed workflow cleanly (or correctly used Fast-Path when eligible). |

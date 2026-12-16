# policy

> Defines `policy/`: what is allowed, forbidden, and who holds authority. Lives in `steering-perception/`; see [`index.md`](index.md).

**Scope rule.** Default to `<area>/policy/`; use `shared/policy/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and write only their local delta.

**Holds.** Business rules, entitlements, constraints, and authority boundaries (sentence shape: *"must / must not / may / only / who decides"*). Records what the business requires or forbids regardless of engineering enforcement.

**Shape.** Topic-named Markdown files (e.g., `balance-constraints.md`, `org-creation-policy.md`, `cms-authority-limits.md`).

**Does not hold.**
- What the system provides or does ([`capabilities.md`](capabilities.md)).
- Entity definitions and lifecycle states ([`domain.md`](domain.md)).
- Engineering enforcement mandates, locks, or transaction isolation (`steering-tech/` doctrine).
- Step-by-step operator runbooks (`steering-tech/` playbooks or feature docs).

**The test.** Modal verbs and authority.
- *Policy vs. Capabilities:* "The console allows admins to provision organizations" is `capabilities`. "Individual users are forbidden from creating organizations; only an admin may provision them" is `policy`.
- *Policy vs. Technical Doctrine:* "Virtual balances must never become negative" is `policy` (`steering-perception/`). "Debits execute inside serializable transactions with row locks" is engineering doctrine (outside perception, in `steering-tech/`).

**Example (`<area>/policy/non-negative-balance.md`).**
"A user's virtual wallet balance can never go below zero. There is no overdraft, margin borrowing, or leverage permitted in any experience tier."

**Example (`<area>/policy/governance-boundaries.md`).**
"Scoring formulas and achievement trigger thresholds are non-negotiable business rules defined strictly by the core management team and cannot be altered or customized by operator accounts in the admin console."

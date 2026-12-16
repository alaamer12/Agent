# doctrine

> Defines `doctrine/` in `steering-tech/`: concise engineering guidelines and technical mandates for non-graduated parts. See [`index.md`](index.md).

**Scope rule.** Default to `<area>/doctrine/`; use `shared/doctrine/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and contain only their delta.

**Holds.** Concise technical invariants (<1 page per topic) for a specific component or layer—such as transaction isolation rules, concurrency locking, or API error payload contracts—**while no Specialist Lens owns that domain**.

**Shape.** Flat folder of topic-named Markdown files (e.g., `balance-concurrency.md`, `api-error-contracts.md`).

**Does not hold.**
- Business policies or user entitlements (belongs up in `steering-perception/policy/`).
- Platform-wide runtime mechanisms (the steering function folder, [`function.md`](function.md)).
- Tool/library rosters ([`stack.md`](stack.md)) or CLI recipes ([`playbook.md`](playbook.md)).
- Static repository trees or module tiers (belongs in `steering-topology`).
- **Any domain owned by an adopted Specialist Lens** (Graduation Rule below).

## The Graduation Rule (Mandatory)

1. Before a Specialist Lens exists (e.g., before adopting `testing/`, `analysis/`, or `pages/`), keep only a brief, concise principle in `doctrine/`.
2. The moment a Specialist Lens is adopted for that domain, **graduate the rules out completely** into that lens (e.g., test invariants → `testing/_invariants/`), delete the duplicated prose here, and leave **one single pointer line**:
   - `Testing invariants and scenarios → [testing/index.md](../../testing/index.md)`
   - `Chart metrics and algorithms → [analysis/index.md](../../analysis/index.md)`
   - `Page routes and screen guards → [pages/index.md](../../pages/index.md)`

**The test.**
- *Doctrine vs. Policy:* "A wallet balance cannot go negative" = `steering-perception/policy`. "Debits execute inside serializable transactions checking `balance - amount >= 0`" = `steering-tech/doctrine`.
- *Doctrine vs. Playbook:* Transaction invariant = `doctrine`. Commands to run migrations/tests = `playbook`.

**Interview before authoring.** Complete the [Tech Directory Interview Gate](conventions.md#mandatory-tech-directory-interview-and-authoring-gate): confirm exact scope, governing business policy, strictness (mandatory vs default with exceptions), verification signal, exception authority, and precedence if sources conflict.

# playbook

> Defines `playbook/` in `steering-tech/`: step-by-step operational recipes for executing a concrete technical task. See [`index.md`](index.md).

**Scope rule.** Default to `<area>/playbook/`; use `shared/playbook/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and contain only their delta.

**Holds.** Step-by-step operational recipes—seeding local fixtures, rotating tokens, running containers, or executing releases.

**Does not hold.**
- Business policies or user operational SOPs (belongs in `steering-perception/` or product ops docs).
- Code invariants or architecture rules ([`doctrine.md`](doctrine.md)).
- Platform runtime mechanisms ([`function.md`](function.md), the steering function folder).
- Repo layout or directory rules (belongs in `steering-topology`).
- General contributor setup belonging in `AGENTS.md` or `CONTRIBUTING.md`.

**The test.** Does the reader finish the file having **executed** a concrete task? If they leave knowing a rule, it is `doctrine` or `policy`.

**Interview before authoring.** Complete the [Tech Directory Interview Gate](conventions.md#mandatory-tech-directory-interview-and-authoring-gate): confirm exact task, operator, prerequisites/versions, verified commands, secret handling (never embed raw secrets), success signal, rollback path, and production safety boundaries.

**Example (`<area>/playbook/seed-demo-data.md`).**
"1. Connect to the local database using the developer connection string.
2. Execute the seeding script: `bun run seed:fixtures`.
3. Verify 10 mock assets and 5 demo portfolios exist in the table."

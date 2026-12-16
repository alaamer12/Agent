# stack

> Defines `stack/` in `steering-tech/`: what the project is built with, stated as *"We use X"*. See [`index.md`](index.md).

**Scope rule.** Default to `<area>/stack/`; use `shared/stack/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and contain only their delta.

**Holds.** Programming languages, runtimes, UI frameworks, key libraries, databases, hosting environments, and external infrastructure services—each with purpose and significant version constraints.

**Does not hold.**
- Business independence decisions stated as technical facts (route up to `steering-perception/policy/`).
- Operational runbooks or setup commands ([`playbook.md`](playbook.md)).
- Engineering mandates or code constraints ([`doctrine.md`](doctrine.md)).
- Folder layouts or monorepo package boundaries (belongs to `steering-topology`).
- Historical library evaluations / ADRs (`docs/decisions/`).

**The test.** Does the line say *"we use X"*?
- *"We use TypeScript 5.6 and Vue 3 for the web client"* → `web/stack/frontend.md`
- *"Never use `any` in TypeScript"* → `doctrine/type-standards.md`
- *"How to seed local fixtures"* → `playbook/seed-demo-data.md`

**Interview before authoring.** Complete the [Tech Directory Interview Gate](conventions.md#mandatory-tech-directory-interview-and-authoring-gate): confirm exact languages/runtimes/versions, intentional compatibility constraints, observed vs approved dependencies, owners of external services, and authoritative sources where configs conflict.

**Example (`<area>/stack/platform.md`).**
"We use PostgreSQL 16 as our primary relational database (managed cloud instance) and Redis 7 for rate limiting and ephemeral session caching."

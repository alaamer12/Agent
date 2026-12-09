# Error Architecture Pillar

## 1. Overview & Philosophy

The **error** pillar makes failure a designed part of the application instead of an accident.
It chooses the failure contract at each boundary, the payload each consumer receives, where error
definitions live, how codes stay stable, and how failures are aggregated and observed. The rule is
simple: if a caller can receive a failure, the shape of that failure is architecture.

The pillar's doctrine:

- **Choose the contract model explicitly.** Monadic `Result`/`Either`, typed domain exceptions
  with layer boundaries, or the three-contract taxonomy (throw / result / neither) — pick one per
  boundary and write down why. "Whatever the framework does" is not a decision.
- **Expected failures are values; unexpected failures are bugs.** Validation, business rejection,
  and not-found are normal flow. A crash, an invariant breach, or an exhausted dependency is not.
- **Payloads are consumer-specific.** Internal diagnostics, external messages, and actionable fix
  hints are different fields. Never leak stack traces, SQL, tokens, or vendor internals to users.
- **One factory per module.** Errors originate from the module's own error definitions; ad-hoc
  construction in business logic is prohibited.
- **Codes are stable and machine-readable.** Uppercase, domain-prefixed, zero-padded; the code is
  the join key between logs, metrics, support, and tests.
- **Cross a boundary once.** Map vendor, database, and transport failures at the boundary that
  owns the translation; vendor error types do not travel inward.
- **Aggregate without flattening.** Multiple failures keep their individual codes and paths; a
  summary is added, not substituted.
- **Failures are observable.** Every error path names what is logged, at which level, with which
  correlation fields, and what the user sees.

**Owns:** contract philosophy, payload shapes, placement and factories, code taxonomy, boundary
mapping, aggregation/flattening, user-facing versus internal messaging, observability hooks.

**Does NOT own:** the type system and nullability that carry the contract (`language/`), the UI
slot that renders the external/fix text (`ui/`), database constraints and their violations
(`db/`), runtime guards and gate messages as enforcement (`gates/`), vendor error translation
policy at the seam (`seams/`).

## 2. Directory Structure & Assets

```text
error/
├── method.md                                                  # This file: doctrine and workflow
├── assets/
│   └── templates/
│       └── error-architecture-template.md                     # Binding document template
├── references/
│   └── error-architecture-principles.md                       # Contract models, payloads, placement, codes
└── examples/
    └── errors-polyglot-walkthrough.md                         # Worked decisions per ecosystem
```

## 3. Workflow & Conversational Discovery

When the parent `architecture` skill routes to this pillar:

1. **Pre-Analysis:** Inventory failure paths: thrown exceptions, result returns, HTTP error bodies,
   validation layers, retry/circuit-breaker code, logging calls, UI error slots, and every place a
   vendor or database error type is currently visible.
2. **Contextual Interview:** Ask Step 2 of
   [`../references/discovery-interview.md`](../references/discovery-interview.md): which contract
   model fits each boundary, who consumes the failure (end-user UI, APM/logs, REST clients,
   background jobs), whether localization is needed, and which failures are retryable.
3. **Live Web Research:** Verify the confirmed stack's current idiom:
   `"<language> result type best practices"`, `"<framework> problem details error response"`,
   `"<platform> user-facing error presentation"`, `"<logger> structured error fields"`.
4. **Decide in Order:** Contract model → payload shape per consumer → placement/factories →
   code taxonomy → boundary mapping → aggregation → observability.
5. **Author Specification:** Draft `<docs>/architecture/error-architecture.md` (or the agreed docs
   root) using [`assets/templates/error-architecture-template.md`](assets/templates/error-architecture-template.md).
   The code registry and the boundary mapping table are mandatory sections.
6. **Cross-Check:** Confirm the UI's sub-text slot receives the external/fix fields, the API contract
   matches the chosen payload, and every code is unique and owned.

## 4. Core Decisions

| Decision | Options to put to the user | What the document must record |
|---|---|---|
| Contract model | Monadic Result, typed domain exceptions, three-contract taxonomy | The model per boundary and the rule for choosing it |
| Payload shape | Lightweight code+message, RFC 7807 problem details, segmented internal/external/fix | Field list per consumer; redaction rules |
| Placement | Per-module factories, centralized registry, hybrid | Where definitions live; who may construct an error |
| Code taxonomy | Domain prefix + numeric id, hierarchical codes | Prefix table, ownership, allocation rule |
| Boundary mapping | Map at transport/UI/persistence boundary | Source error → project error → consumer rendering |
| Aggregation | First-error, collect-all, severity-sorted | How multiple failures keep identity and paths |
| Observability | Log level, correlation id, metric, alert | Per error class: what is emitted and where |

## 5. Route Map

| File | Read when |
|---|---|
| [`references/error-architecture-principles.md`](references/error-architecture-principles.md) | Comparing contract models, payload shapes, placement strategies, or code taxonomies |
| [`assets/templates/error-architecture-template.md`](assets/templates/error-architecture-template.md) | Authoring `error-architecture.md` |
| [`examples/errors-polyglot-walkthrough.md`](examples/errors-polyglot-walkthrough.md) | A worked discovery and implementation example would settle a choice |

## 6. Cross-Pillar Reconciliation

- **`language/`** — the contract is carried by typed values (`Result<T, E>`, exception classes);
  no untyped bags or string-only failures in public APIs.
- **`ui/`** — the external message and fix hint bind to the UI sub-text slot; the UI never parses
  internal diagnostics to build a user message.
- **`db/`** — constraint violations map to domain errors at the repository boundary; raw driver
  exceptions never escape.
- **`seams/`** — vendor errors are translated at the seam; the project's vocabulary appears upward.
- **`gates/`** — runtime guards and gate failure messages use these payloads; a gate that fails open
  is itself an error-design defect.
- **`testing/`** — tests assert the payload contract and the code, not a re-invented message string.

## 7. Evidence Standard

The evidence is concrete: the code registry with owners, one payload example per consumer, the
boundary mapping table, redaction proof for secrets and internals, tests that assert code and shape,
and the log/metric fields emitted per error class. A document that lists error codes but never shows
a boundary crossing or a redacted external payload has not been verified.

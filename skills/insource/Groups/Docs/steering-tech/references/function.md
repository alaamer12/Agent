# steering function folder (`function`)

> **Terminology rule (mandatory).** The directory `function/` in `steering-tech/` (`{area}/function/`) is always referred to as the **steering function folder** in prose, headings, indexes, commit messages, and agent output—never just "function" or "the function folder". The bare name `function/` appears only in paths and layouts.

Defines system-wide technical functionality and runtime mechanisms that span features across the application or area.

**Scope rule.** Default to `<area>/function/`; use `shared/function/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and contain only their delta.

**Holds.** System-wide runtime mechanisms and infrastructure pipelines:
- Cross-cutting error handling and feedback delivery mechanisms (until a dedicated Specialist Lens adopts them).
- Cross-cutting authentication/session synchronization lifecycles.
- System-wide caching, polling, or state propagation pipelines.
- Shared upstream partner ingestion pipelines serving the whole platform.

**Does not hold.**
- Business-level system capabilities (*what* the product does regardless of stack — belongs in `steering-perception/capabilities/`).
- Engineering mandates for one component ([`doctrine.md`](doctrine.md)).
- Static directory layouts and architectural tiers (belongs in `steering-topology`).
- Technology selections stated as *"We use X"* ([`stack.md`](stack.md)).
- Single-feature runtime logic (belongs in feature docs) or deep analytics specs (belongs in `analysis/`).

**The test.**
1. *Feature Deletion Test:* If feature X were deleted, would this mechanism still hold? Yes → steering function folder.
2. *System vs. Component:* Platform-wide sync lifecycle lives here; single-endpoint HTTP error wire shape lives in `doctrine.md`.

**Interview before authoring.** Complete the [Tech Directory Interview Gate](conventions.md#mandatory-tech-directory-interview-and-authoring-gate): confirm system-wide scope, triggers, data boundaries, sync/async ordering, retry/timeout/failure/recovery behavior, idempotency/consistency guarantees, and current vs planned status.

**Example (`<area>/function/external-feed-sync.md`).**
"The backend runs an asynchronous ingestion pipeline that pulls external provider pricing updates, validates envelopes against wire contracts, and pushes updated valuation snapshots to the cache on a scheduled interval."

# Domain Expansion: Backend, Data, Contracts & Error Architecture

Load this module when the user's request involves APIs, backend services, databases, business logic, data pipelines, error handling, or edge-case resilience.

## 1. Contracts, Validation & Type Safety
- Validate all untrusted inputs at system boundaries (params, headers, query strings, request bodies, webhooks, env config) with strict schemas.
- Enforce clear request/response contracts shared between server and client where applicable so drift is caught at compile/validation time.
- Reject invalid payloads early with clear, structured validation errors rather than letting corrupted state propagate.

## 2. Error Architecture & Failure Handling
- Inspect the project's existing error architecture first; extend or cleanly redefine contracts where existing ones are broken or inadequate (never preserve broken error handling out of inertia).
- Ensure communicating systems share clear, typed error contracts across architectural seams.
- Handle real failure scenarios explicitly:
  - Downstream API/service timeouts and failures.
  - Network drops and partial failures.
  - Malformed or unexpected external responses.
  - Missing configuration or unavailable dependencies.
  - Invalid user input, expired sessions, and conflicting state transitions.
  - Unexpected runtime exceptions.
- **Never swallow errors silently.** Return safe, localized, user-actionable messages to callers while emitting structured diagnostic details internally without leaking secrets, stack traces, or internal infrastructure details.

## 3. Data Integrity, Concurrency & Scale
- Protect multi-step mutations with transactions and explicit invariants.
- Design write endpoints and webhook/event handlers to be **idempotent** where retries can occur.
- Account for race conditions, concurrent updates (optimistic/pessimistic locking or atomic operations), pagination, and N+1 query avoidance.
- Write safe, reversible (or forward-compatible) database migrations with appropriate constraints and indexes.

## 4. Resilience & Observability
- Apply sensible timeouts, bounded retries with backoff (only on retryable failures), and circuit/fallback behavior where external I/O exists.
- Emit structured logs with correlation/request IDs and meaningful context — strictly scrub credentials, PII, and tokens.
- Keep configuration environment-driven with startup validation so missing env vars fail fast and clearly.

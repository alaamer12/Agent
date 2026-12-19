# 40: Testing Integrity, Contract Verification & Dependency Hygiene

## 1. First-Principles Motivation (The "Why")

Most API regressions slip past tests not because teams wrote *zero* tests, but because their tests only exercise the **happy path**, assert `res.status === 200` without validating response schemas, fake real databases with in-memory substitutes, ignore E2E UI console errors and loading/empty states, use `any` casts in test files, silence linter warnings with `eslint-disable`, or rely on hallucinated library behavior without ever verifying official documentation.

---

## 2. Testing & API Verification Discipline

### 2.1 Beyond Happy-Path-Only Testing (`T1` / `T2`)
Every API endpoint test suite MUST cover **six mandatory scenario classes**, not just `200 OK`:
1. **Happy Path + Real-System Verification:** Valid inputs, expected status, full response schema, AND verified persistence inside the **real configured database / object storage** (proving zero fake persistence!).
2. **Negative & Boundary Inputs:** Missing required fields, explicit `null` vs. `""` vs. omitted, `maxLen + 1`, negative numbers, invalid checksums, malformed filters -> exact `400` + `RFC 9457` `code` and field `errors[]`.
3. **Authentication & Authorization Matrix (BOLA / BFLA / BOPLA):** Unauthenticated (`401`), wrong role (`403`), cross-tenant object probe (masked `404`), and mass-assignment field injection (`400` / ignored).
4. **Concurrency, Idempotency & Preconditions:** Duplicate `Idempotency-Key` (identical + mismatched `409`), stale `If-Match` (`412`), double `DELETE` (`404`/`412`), atomic batch rollback.
5. **Downstream / Failure Modes:** Upstream timeout, DB unique-constraint race (`409`), external API failure, and LRO background failures (`200` + `OperationError`).
6. **Async, Pagination & Full-Stack E2E States:** Intermediate empty page with valid `nextPageToken`, tampered `pageToken` (`400`), LRO `done: false -> true` transitions. When testing full-stack API-backed UIs (Playwright/Cypress), assert **loading state, empty state, error state, success state, rendered data accuracy, ZERO console errors, and ZERO unexpected console warnings**!

### 2.2 Schema Contract Verification (Never Assert Status Code Alone!)
- **Anti-Pattern:** `expect(res.status).toBe(200); expect(res.body.id).toBeDefined();` — misses leaked DB columns (`passwordHash`!), wrong types (`price: 10.5` number instead of `"10.50"` string), missing `nextPageToken`, or malformed error envelopes!
- **Rule:** Validate EVERY integration test response against the **compiled OpenAPI (3.1/3.2) / Zod / Pydantic response schema** (including `additionalProperties: false` strictness checks in tests to immediately catch accidental DB field leaks!).

### 2.3 Complete Scenario Data Coverage, Real-Engine Isolation & Cheap Seams
- **Scenario-Complete Seeds:** Each E2E test declares and seeds realistic data covering multiple roles, lifecycle states, disabled accounts, missing optional relations, empty collections, and large multi-page collections — asserting seeded invariants before exercising the API.
- **Strict Real-Engine Isolation:** Run integration tests against an isolated instance of the **same database engine as production** (e.g., ephemeral PostgreSQL via Testcontainers / isolated schema + transaction rollback) — NEVER against production, shared dev DBs, or mismatched in-memory SQLite fakes!
- **Cheap Focused Seams:** Never run a 30-second full queue processor or live external scraper just to test one mapping/validation rule. Inject a focused seam/factory for unit tests and reserve full pipeline execution for dedicated E2E tests.
- **Zero Fake-Data Leakage:** Mocks, stubs, and fixture arrays live strictly inside `tests/` — never inside production handlers (no `if (NODE_ENV === "test")` branches in prod!).

### 2.4 Strict Typing in Tests & Zero Quality-Check Suppressions
- **Test Code Follows Project Typing Standards:** Ban `as any`, untyped `Record<string, any>`, and loose mocks in test files! If a production API signature or DTO changes, **test files MUST fail type-checking immediately** so contract drift is caught at compile time.
- **Run Quality Checks Automatically:** Treat `lint`, `typecheck`, `openapi/proto lint`, `build`, `dependency audit`, and `test` as mandatory pre-completion gates on EVERY change — never wait to be reminded!
- **Ban Lazy Warning Suppressions (`T2`):** Do NOT drop `// eslint-disable-next-line`, `# noqa`, `# type: ignore`, or `@ts-ignore` just to avoid a 5-minute refactor. Fix the underlying defect; if a suppression is genuinely unavoidable (e.g., third-party type bug), require a specific rule name + inline justification + tracking link.

---

## 3. Dependencies & External Documentation Hygiene

### 3.1 Verify Every Library Claim Against Official Docs or Source Code (`T1`)
- **Anti-Pattern:** An engineer or coding agent claims *"Library X uses Puppeteer internally"* or *"Framework Y automatically parses repeated query params / validates NFC"* from stale memory without checking!
- **Rule:** Before relying on any framework or library behavior, verify directly against **(a)** the installed package's actual source/types in `node_modules` / `.venv` / vendor, or **(b)** current official documentation for the exact installed major version.

### 3.2 Package-Manager Resolution & Monorepo Version Alignment
- **No Hand-Typed Guessed Versions:** Never manually type arbitrary package version strings into `package.json` / `pyproject.toml` / `Cargo.toml`. Use the package manager (`npm`/`bun`/`pnpm add`, `uv add`, `cargo add`, `go get`) so dependency resolution and lockfiles stay valid and deterministic.
- **Monorepo Version Consistency:** Across multi-package workspaces (e.g., `apps/api`, `packages/schemas`, `apps/web`), manage shared dependencies (`zod`, `typescript`, `pydantic`, `openapi-typescript`) via workspace catalogs / root overrides and enforce version-sync checks in CI (`syncpack` / `manypkg` / `uv` workspace).
- **Investigate Dependency Warnings:** Do not ignore peer-dependency conflicts, deprecation notices, or security advisories (`npm audit` / `pip-audit` / `cargo audit` / `govulncheck`) — evaluate and resolve or document them.
- **Prune Unused Installed Libraries:** Verify every dependency listed in manifests is actively imported; remove abandoned packages added during experiments.

### 3.3 Persist Verified Official References
- When implementing non-trivial framework mechanics (custom `:` route binding, `RFC 9421` middleware, `Pydantic v2` `model_fields_set`, `OpenAPI 3.1/3.2` discriminators), record concise links/notes to the exact official doc sections inside the repo's `docs/` or `AGENTS.md` so future engineers and agent sessions do not repeat stale assumptions.

---

## 4. Audit Codes Covered by This Module

- `API-370` (Happy-path-only API tests lacking negative, boundary, authz, concurrency, failure-mode, or E2E loading/empty/console-error coverage)
- `API-371` (Tests check HTTP status only without validating full response/error schema and strict no-extra-field parity)
- `API-372` (Tests depend on shared mutable state, execution order, incompatible in-memory DB fakes, or expensive full-queue runs lacking focused seams)
- `API-373` (Test code drops project typing standards using `any` or untyped mocks that hide DTO contract drift)
- `API-374` (Quality gates — lint, typecheck, build, spec lint — skipped or silenced via unjustified `eslint-disable`/`@ts-ignore`/`# type: ignore`)
- `API-375` (Unverified claims or remembered stale API usage of third-party libraries/frameworks without checking docs/source)
- `API-376` (Manually typed package versions bypassing package manager/lockfile, unaddressed deprecation/peer warnings, or monorepo version drift)
- `API-377` (Unused installed dependencies lingering in manifests)

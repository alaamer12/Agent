# 33: Audit Protocol, Lifecycle Phase Gates, CI Quality Gates & Verification Suite (v3)

Use this playbook during **Mode A (5-Gate Build Lifecycle)** and **Mode B (`/api-design-patterns` Full Spec + Codebase Audits)**. Every finding MUST be grounded in actual specs (`openapi.yaml`, `.proto`), routes, DTOs, config, DB schemas/migrations, handlers, tests, or dependency manifests -- NEVER generic advice.

---

## 1. The 5 Lifecycle Phase Gates (Mode A Execution Discipline)

Do NOT tell an agent "build a professional API" in one shot; advance through five explicit phase gates:

1. **Gate 1 — API Design:** Resources & ERD relationships (Ch 4), shallow ownership hierarchy, naming glossary & units (Ch 3), identifiers (Ch 6), 4-state `null`/missing/zero & temporal types (Ch 5 & Mod 38), bounds, standard vs. custom methods (Ch 7-9).
2. **Gate 2 — API Contract (SSOT):** Author OpenAPI (3.1 / 3.2.1) or Protobuf contract first — Request/Response DTO schemas, `RFC 9457` / `OperationError` contracts, Pagination & Filtering, Versioning & compatibility policy, explicit BOLA/BFLA/BOPLA authorization requirements.
3. **Gate 3 — Implementation:** Contract-backed Route Builders & Config/Env SSOT (Mod 34), zero DB/ORM leakage & allowlisted DTOs (Mod 35-36), narrow internal types, reused error architecture, server-side validation aligned with DB constraints, real durable storage (zero stubs), adapter seams for third-party libraries, idempotency & retry policies.
4. **Gate 4 — Testing:** Isolated real-engine Test DB (same engine as prod!), migrations + deterministic scenario seeds + `db:reset`, 6-class coverage (happy/negative/BOLA+BFLA+BOPLA/null+missing+empty/pagination+concurrency/real-storage integration), strict schema contract tests, and E2E UI state + console-error checks.
5. **Gate 5 — Production Readiness:** Backward-compatibility diff (`oasdiff`/`buf breaking`), OWASP API4 rate limits & body/batch caps, structured redacted logging + `traceparent` + `/healthz`/`/readyz`, dependency audit & version sync, lint + strict typecheck + build + zero unjustified warning suppressions + zero fake implementations.

---

## 2. The 25-Area End-to-End API Audit Checklist

### Wire Contract Areas (Book Ch 1 - Ch 30 + RFCs)
1. **API Contract & Archetypes (Ch 1-2):** `T3`/`T4` choices locked? Unbounded lists paginated from Day 1?
2. **Naming, Glossary & Units (Ch 3 & Mod 34):** American English, canonical glossary, abbreviation dictionary, verb semantics (`remove`/`delete`/`archive`/`expunge`/`purge`), imperative actions, zero prepositional smells, unit-suffixed primitives, `maxPageSize`, no reserved keywords.
3. **Resource Layout & Hierarchy (Ch 4):** Depth <= 3, ownership-only hierarchy, no resources-for-everything, no shared mutable entities inlined.
4. **Data Types & Serialization (Ch 5):** 4-state `value`/`zero`/`null`/`missing`, >53-bit ints & decimals as JSON strings, UTF-8 NFC check, reject over-bounds (zero truncation), bounded lists & maps.
5. **Resource Identification (Ch 6):** Unpredictable CSPRNG IDs (Crockford Base32 + Mod-37 or UUIDv7), tombstoned/permanent, checksum never stored in DB, server-generated default.
6. **Standard Methods & HTTP Semantics (Ch 7 & RFC 9110):** Safe `GET`, zero CRUD side effects, `read-your-writes` `Create`, `PATCH` update, imperative `Delete` (`404` on repeat + documented RFC 9110 idempotent effect), `405` on unsupported methods, zero `403`/`404` existence leaks.
7. **Partial Updates & Retrievals (Ch 8):** Raw resource body on `PATCH`, repeated `?fieldMask=`, backtick escaping, no `items[0]`, dynamic map key removal (`hasOwnProperty` / `model_fields_set`), universal partial retrieval if enabled.
8. **Custom Methods (Ch 9):** `POST` + `:` separator, documented side effects, collection-targeted for bulk ops, anchored stateless methods.
9. **LROs & Jobs (Ch 10-11):** Top-level `/operations/*`, dedicated `GET :wait`, `OperationError` inside `200 OK`, uniform completion-based `expireTime`, parameterless Job `:run`, read-only `Execution` with embedded `Job` snapshot.
10. **Relationships & Polymorphism (Ch 12-16):** Singleton (`Get`/`Update`/`:reset` only, no root/nested singletons), Cross-Refs (`*Id`, no circular locks), Association (`409`, immutable FKs), Add/Remove (ID-only, `409`/`412`), Polymorphism (immutable `type`, zero polymorphic methods `/*/*`).
11. **Copy, Move & Batch (Ch 17-18):** Copy mirrors `Create` ID rules, rejects inherited metadata conflicts, CoW blobs, no write-lock DoS; Batch 100% atomic, order preserved, hoisted conflict rejection, hard cap.
12. **Purge & Anonymous Writes (Ch 19-20):** `Purge` defaults `force: false` + `purgeSample` + non-underestimated `purgeCount`; `:write` takes `entry` and returns `void`/`202` (never LRO).
13. **Pagination & Filtering (Ch 21-22):** Encrypted opaque `pageToken`, empty `nextPageToken` termination, zero `offset`/`limit`; `filter: string` AST-parsed (zero SQL injection), hermetic single-resource, strict `400` errors, no `tags[0]`.
14. **Import / Export (Ch 23):** LRO-backed, split `DataSource`/`InputConfig`, single leaf resource type, ignores `id` on import, `importRequestId`, leaves partial export files, `filter` on export only.
15. **Versioning & Compatibility (Ch 24 & Mod 34):** Explicit compatibility policy, independent decision on code folder layout vs. public URL/header versioning (Google AIP vs. Zalando), `Deprecation`/`Sunset` headers, CI breaking-change diff.
16. **Soft Delete, Dedup, Validation & Revisions (Ch 25-28):** Output-only `deleted` + `expireTime` cleared on `:undelete`, `412` guards, `:expunge` on active; `requestId` + SHA-256 (`409` on mismatch) + in-flight lock + stale replay; `validateOnly` zero side effects & never poisons dedup; random 60-bit `revisionId`, `:deleteRevision` hard-delete & `412` on current, append-only `:restoreRevision`.
17. **Retrial & Error Contracts (Ch 29-30):** 3-tier retry eligibility, bounded exponential backoff + non-additive jitter, `Retry-After` integer seconds, `RFC 9457 Problem Details` everywhere with zero stack traces.
18. **Request Authentication (Ch 30):** Client-only private keys, `RFC 9421` + `RFC 9530 Content-Digest` over raw bytes + method + path + host + freshness window, strict algorithm allowlist, key rotation.

### Implementation Engineering & OWASP Security Areas (Modules 34 - 41)
19. **Routing SSOT, Version Layout & Config (Mod 34):** OpenAPI/Proto contract SSOT + URL-encoded Route Builders, single mounted prefix, startup-validated Config/Env SSOT (3-bucket ownership), zero scattered `hostname === "localhost"` / `127.0.0.1`.
20. **Domain Typing, Nullability & DTO Boundaries (Mod 35):** Narrow internal domain types (zero `any`/suppressions), verified source/scraper nullability, shared entity validation optionality, parameter objects, canonical domain models vs. DTO mappers.
21. **Persistence, Constraints & Seeding (Mod 36):** Zero fake persistence (`/tmp`/RAM/session stubs), zero raw ORM returns, API-to-DB constraint & default parity (SQLSTATE -> `409`/`400`), real-engine test DB isolation + prod-DB abort guard, realistic scenario seeds + `db:reset`, zero fixtures/`if (isTest)` in prod code.
22. **Code Architecture, Error Hygiene & Adapter Seams (Mod 37):** Reuses project error architecture, 3-audience error separation (Dev / Admin — no raw `XTF` codes! / End User), granular `400` field errors vs. combined `401` login, zero empty `catch {}`, thin handlers + dispatch tables + shared domain services + focused testing seams, "date, don't marry" adapters for third-party libraries, zero dead code.
23. **Dates, Timezones, i18n & HTTP Ops (Mod 38 & 39):** Temporal decision gate (Instant vs. Civil Date vs. Wall-Clock + IANA TZ vs. Legal Cutoff vs. Duration; offset != TZ), centralized locale & consistent digit formatting (`123` vs `١٢٣`), translations out of business logic, `ETag`/`If-Match` (`412`), private `Cache-Control`/`Vary`, signed webhooks + SSRF block, presigned/magic-byte uploads, body caps (`413`), timeouts, `traceparent` redacted logs, `/healthz` vs. `/readyz`.
24. **Testing Integrity & Dependency Hygiene (Mod 40):** 6-class test coverage + E2E loading/empty/error/console-error checks, strict response schema verification, isolated real-engine tests with cheap seams, strict test typing, zero unjustified warning suppressions, verified library claims/docs, lockfile resolution, monorepo version sync, zero unused dependencies.
25. **OWASP API Security Top 10 (Mod 41):** Four-pillar security separation (AuthN / AuthZ / Integrity / Dedup), **BOLA (API1)** ownership/tenant scoping on every resource & indirect ID (never relying on UUID obscurity), **BOPLA (API3)** role-scoped read/write field allowlists, **API4** tiered rate limits & complexity caps, **BFLA (API5)** default-deny function authz, **API9/API10** zero shadow endpoints & strictly validated upstream consumption.

---

## 3. Automated Spec & Codebase Recon Heuristics

```bash
# 1. Wire-spec & routing anti-patterns (offset/limit, polymorphic paths, hardcoded /api/v1, verb URLs)
rg -n "(offset|limit|pageSize|page_size|expunge=true|wait=true|\*/\*|/get[A-Z]|/fetch[A-Z]|/api/v[0-9]/)" openapi* swagger* src/ routes/

# 2. BOLA risk (unscoped findUnique/findById), SQL filter injection, mass assignment, raw ORM returns
rg -n "(findUnique\(\{\s*where:\s*\{\s*id\s*\}\s*\}|WHERE.*\+.*filter|f\"SELECT.*\{filter\}|create\(\{\s*data:\s*req\.body|\*\*request\.data)" src/

# 3. Weak typing, empty catches, generic errors, warning suppressions, scattered env/test branches
rg -n "(:\s*any\b|as any\b|@ts-ignore|eslint-disable|# type: ignore|# noqa|catch\s*\([^)]*\)\s*\{\s*\}|except.*:\s*pass|new Error\(['\"]Something went wrong|hostname\s*===?\s*['\"]localhost|127\.0\.0\.1|NODE_ENV\s*===?\s*['\"]test['\"])" src/ tests/

# 4. Fake persistence, prod fixtures, naive dates, localized digits in wire code
rg -n "(new Map<.*Buffer|/tmp/|FAKE_|MOCK_|DEFAULT_LOCALE\s*=|Retry-After.*(toUTCString|strftime)|[٠-٩])" src/

# 5. Automated Spec, Breaking-Change, Dead-Code & Dependency Gates
# OpenAPI: spectral lint openapi.yaml && oasdiff breaking base.yaml head.yaml --fail-on ERR
# Protobuf: buf lint && buf breaking --against '.git#branch=main' && api-linter proto/
# TS Hygiene: tsc --noEmit && eslint . && knip && syncpack list-mismatches
# Python Hygiene: ruff check . && mypy --strict . && pytest && pip-audit
```

---

## 4. Mandatory 7-Field Audit Finding Format (Plus Rule-Extension Schema)

Every reported issue in Mode B MUST use this exact 7-field structure:

```markdown
### [API-380] Broken Object Level Authorization (BOLA) on `GET /api/v1/orders/{id}`
- **Severity & Tier:** `P0` | `Tier 1 (T1 Universal Invariant)`
- **Epistemic Status:** `Confirmed Defect`
- **Location:** `src/api/v1/orders/routes.ts:28-35` (`getOrderHandler`)
- **Evidence:** `const order = await db.orders.findUnique({ where: { id: req.params.id } });` authenticates the caller via `requireAuth` middleware but never checks `order.tenantId === req.auth.tenantId`.
- **Impact:** Any authenticated user can read any other tenant's private orders by supplying a leaked or observed `orderId` (OWASP API1:2023).
- **Remediation:** Scope the repository lookup strictly by `(id, caller.tenantId)` (`findFirst({ where: { id, tenantId: req.auth.tenantId } })`) and return uniform `404 Not Found` (`RFC 9457`) when absent or unauthorized.
- **Verification:** Add cross-tenant BOLA integration test fetching Tenant A's order using Tenant B's valid token, asserting HTTP `404` and identical error body to a nonexistent order ID.
```

*When adding new custom rules to a project's local `pitfalls.md`, record all 13 metadata fields:* `ID`, `Name`, `Category`, `Source`, `Phase`, `Applicability`, `Symptoms`, `Root Cause`, `Prevention`, `Detection`, `Fix Strategy`, `Tests`, and **`Exceptions`** (explicitly stating when NOT to apply the rule so agents never enforce rules blindly!).

Split remediation into **Phase 1: Critical Safety, Security (BOLA/BOPLA), Persistence & Breaking-Risk Fixes (`P0`/`P1`)** (with Ch 24 compatibility impact notes) and **Phase 2: Implementation Hygiene, Scalability & Maintainability (`P2`)**.

---

## 5. The 12 Mandatory CI Quality Gates

1. **Gate 1 - Spec Validity & Style Lint:** `spectral lint` (OpenAPI 3.1/3.2) or `buf lint` + `api-linter` (Protobuf).
2. **Gate 2 - Backward-Compatibility Diff:** `oasdiff breaking` or `buf breaking` fails unversioned breaking PRs.
3. **Gate 3 - Strict Static Typing & Lint (Prod + Tests):** `tsc --noEmit` / `mypy --strict` / `go vet` / `clippy` with zero errors and zero unjustified suppression comments.
4. **Gate 4 - Wire Serialization & Temporal Gate:** Tests >53-bit `int64`, exact decimals (`0.1+0.2`), non-NFC Unicode, 4-state `null`/missing, civil dates vs. UTC instants vs. IANA TZ schedules, and over-bound rejection (`400`).
5. **Gate 5 - OWASP Security, AuthZ & Status-Masking Gate:** Asserts **BOLA** cross-tenant `404` masking, **BFLA** `403` on admin routes, **BOPLA** mass-assignment & read-leak rejection, `405` on unsupported methods, `RFC 9421` tamper/replay rejection, private `Cache-Control`/`Vary`, rate limits + body caps (`413`), and webhook SSRF blocking.
6. **Gate 6 - Partial Update & Filter Strictness Gate:** Tests `PATCH` dynamic map key removal (`?fieldMask=settings.k` + `{}`), rejects `items[0]`, and asserts `400` on filter typos, type mismatches, and SQL injection payloads.
7. **Gate 7 - Pagination & Batch Atomicity Gate:** Tests empty-page + non-empty `nextPageToken`, tampered `pageToken` (`400`), 100% Batch rollback on 1-of-N failure, and exact result ordering.
8. **Gate 8 - Safety, Concurrency & Idempotency Gate:** Tests `Purge` default `force: false`, `validateOnly: true` zero side-effect diff, `Idempotency-Key` + SHA-256 `409` + stale replay, `ETag`/`If-Match` `412`, and Soft Delete `412` + `expireTime = null`.
9. **Gate 9 - Async LRO & Revision Gate:** Tests `GetOperation` `200 OK` + `OperationError` on failed job, `:wait` unblocking on `:cancel`, `:deleteRevision` `412` on current, and `GET id@revId` echoing exact `id`.
10. **Gate 10 - Real-Engine Persistence & Env Isolation Gate:** Verifies DB-constraint error translation (`23505 -> 409`), real storage durability across restarts, same-engine test DB parity, non-test `DATABASE_URL` abort guard, and idempotent `db:reset` + scenario seed.
11. **Gate 11 - Localization, E2E & Contract Parity Gate:** Verifies 100% translation-key parity across locales, zero raw ORM extra fields via strict schema checks, live spec parity (Schemathesis/integration tests), and E2E loading/empty/error/console-error assertions.
12. **Gate 12 - Dead Code & Dependency Hygiene Gate:** Runs unused-code/unused-dep checks (`knip`/`ruff`/`depcheck`), monorepo version alignment (`syncpack`), and vulnerability audit (`bun audit`/`pip-audit`/`cargo audit`).

---

## 6. The 22-Row End-to-End Test Matrix

| # | Subsystem | Test Case | Expected Assertion |
|---|---|---|---|
| 1 | Data Types (Ch 5) | Send `"0.1"` + `"0.2"` and 64-bit `"9223372036854775807"` | Exact decimal `"0.3"` and 64-bit string preserved round-trip. |
| 2 | Unicode NFC (Ch 5) | Send decomposed `"e\u0301"` in ID or map key | `400 Bad Request` (`NON_NFC_STRING`). |
| 3 | Bounds (Ch 5) | Send `maxLen + 1` string or `maxItems + 1` array | `400 Bad Request`; zero truncation in DB. |
| 4 | IDs & Checksum (Ch 6) | `GET` with 1-char typo in Base32 ID vs. valid missing ID | `400` on bad checksum; `404` on valid missing ID. |
| 5 | **BOLA / OWASP API1** | Tenant B calls `GET`/`PATCH`/`DELETE` on Tenant A's valid ID (and indirect body/batch IDs) | Uniform `404` matching nonexistent ID; zero mutation; zero existence leak. |
| 6 | **BFLA / OWASP API5** | Regular user token calls admin endpoint (`:expunge`, `/admin/*`) | `403 Forbidden` (`RFC 9457`); zero side effect. |
| 7 | Method Dispatch (Ch 7/12) | `POST` or `DELETE` on Singleton `/drivers/1/location` | `405 Method Not Allowed` with `Allow: GET, PATCH`. |
| 8 | `FieldMask` Map Del (Ch 8) | `PATCH /chatRooms/1?fieldMask=settings.k` with `{}` vs. `{settings:{k:null}}` | First removes key `"k"`; second sets `"k": null`. |
| 9 | LRO Failure (Ch 10) | Background job fails -> caller calls `GET /operations/op1` | HTTP `200 OK` with `done: true`, `result.code != null`. |
| 10 | Batch Atomicity (Ch 18) | `BatchCreate` 5 items where item #4 fails validation | HTTP `400`, DB row delta === `0`. |
| 11 | `Purge` Guard (Ch 19) | `POST :purge { filter: "archived = true" }` (no `force`) | `200 OK`, `purgeCount` + `purgeSample`, DB deleted === `0`. |
| 12 | Pagination (Ch 21) | Tamper `pageToken`; pass `maxPageSize=-5`; scan sparse collection | `400` on tampered/negative; loop survives `results: []` + non-empty token. |
| 13 | Filter Strictness (Ch 22) | `GET ?filter=ttile="x"`, `?filter=count="str"`, `?filter=tags[0]="a"` | All return `400 Bad Request` with exact error details. |
| 14 | Soft Delete (Ch 25) | `DELETE` twice; `:undelete` twice; `GET` deleted; `List` default vs. `includeDeleted` | 2nd `DELETE` -> `412`; 2nd `:undelete` -> `412`; `GET` -> `200`; `expireTime = null` on restore. |
| 15 | Dedup Collision (Ch 26) | Same `Idempotency-Key` with identical body vs. modified body | Identical returns original stale cached response; modified returns `409`. |
| 16 | Auth & Retry (Ch 29-30) | Flip 1 body byte; replay 10m-old signature; trigger `429` | Tamper/replay -> `401`; `429` carries integer `Retry-After: ^\d+$`. |
| 17 | **BOPLA / ORM (Mod 35/36/41)** | Send `{"role":"admin","isVerified":true}` to `POST /users`; inspect response | Extra fields rejected (`400`); `UserResponseDtoSchema.strict()` passes with zero `passwordHash`. |
| 18 | DB Constraint Parity (Mod 36) | Trigger concurrent duplicate unique email race on real DB engine | Clean `409 Conflict` (`RFC 9457`), zero raw SQL `500`. |
| 19 | Temporal & i18n (Mod 38) | Save `birthDate: "2002-05-14"` & future `"Africa/Cairo"` meeting; request `ar-EG` | Civil date stays `"2002-05-14"`; IANA TZ preserved; ASCII wire digits; zero English leaks in Arabic catalog. |
| 20 | Caching & Concurrency (Mod 39) | `PATCH` with stale `If-Match`; check `GET` headers on auth route; test webhook `169.254.169.254` | Stale `If-Match` -> `412`; `Cache-Control: private` + `Vary`; SSRF target rejected `400`. |
| 21 | Health & Body Cap (Mod 39) | Send `maxBody + 1` payload; call `/healthz` with DB paused | Oversized body -> `413`; `/healthz` stays `200` while `/readyz` returns `503`. |
| 22 | E2E UI & Real Storage (Mod 36/40) | Upload file -> restart server -> download; inspect E2E UI loading/empty/error states | Uploaded bytes persist across restart; UI renders cleanly with `0` console errors/warnings. |

---

## 7. Six Hostile Torture Suites (`H1` - `H6`) & Seven Acceptance Scenarios (`A` - `G`)

- **H1 - Serialization, Temporal & Unicode Torture:** Decomposed Unicode, `\u0000`, `2^63-1`, `0.1+0.2`, `null` vs. `""` vs. omitted, map keys with `` ` ``/`.`/`*`/`,`, DST-transition timestamps, civil dates across UTC-12..UTC+14, and Eastern Arabic digits (`١٢٣`) on ingress.
- **H2 - Concurrency & Race Torture:** 20 simultaneous identical `POST` calls sharing one `Idempotency-Key`, concurrent `PATCH` on same field with `If-Match`, DB unique-constraint race (`409`), and concurrent write during `:read`.
- **H3 - OWASP Security, BOLA, Injection & SSRF Torture:** Cross-tenant BOLA ID swaps (path, body, batch arrays), BFLA admin-route probing with regular tokens, BOPLA mass-assignment fields (`isAdmin`, `deleted`), SQL/NoSQL injection in `filter`, `RFC 9421` algorithm downgrade (`alg="none"`), stale signature replay, webhook SSRF (`127.0.0.1`, `169.254.169.254`, DNS rebinding), and polyglot file upload with forged `Content-Type`.
- **H4 - Scale, Rate-Limit & Pagination Torture:** Sparse 100k-row scan returning intermediate empty pages, `maxPageSize=999999999`, expired/tampered `pageToken`, `BatchCreate` at `limit + 1`, login brute-force triggering `429` + integer `Retry-After`, and oversized `413` body flood.
- **H5 - Dry-Run, Recovery & Real-Persistence Torture:** `validateOnly: true` & `Purge` (`force: false`) asserting zero DB/webhook/dedup writes; Soft Delete -> `:undelete` -> `:restoreRevision` -> `:deleteRevision`; process restart verifying real durable DB/object persistence.
- **H6 - Implementation & Hygiene Torture:** Automated repo scan asserting zero `any`/`eslint-disable`/`@ts-ignore`, zero empty `catch {}`, zero `hostname === "localhost"`, zero `if (NODE_ENV === "test")` or `tests/` imports in prod bundles, non-test `DATABASE_URL` abort guard, 100% i18n key parity, and zero unused packages or monorepo version mismatches.

**Acceptance Scenarios (`A` - `G`):** **(A)** Multi-Tenant SaaS CRUD (`00` + `34`-`37` + `41` BOLA + Ch 3-8), **(B)** High-Stakes Financial/Payments (string decimals, ACID `Idempotency-Key`, `RFC 9421`, Revisions, Webhooks+DLQ), **(C)** Async Data Export & Scheduled Analytics (`Job` + `:run` + LRO + `Execution` + Ch 23), **(D)** High-Throughput IoT Telemetry (`:write` `202` + `429` + `FieldMask` + SemVer), **(E)** Bilingual Arabic/English SaaS (Ch 14/16/12/25 + Mod 38 temporal/i18n/digits), **(F)** Data Scraping & Ingestion Pipeline (source nullability audit, testing seams, verified library docs, real-engine seeds, `importRequestId`), **(G)** Full Legacy API Audit (25 areas, `API-001..385`, 7-field findings, Phase 1/2 remediation verified by `H1`–`H6`).

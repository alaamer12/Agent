---
name: api-design-patterns
description: Architect, design, implement, review, audit, and harden production-grade resource-oriented Web APIs end-to-end — covering all 30 chapters of JJ Geewax's API Design Patterns, AIP.dev, Zalando/HTTP/IETF RFCs (RFC 9110, RFC 9457, RFC 9421, RFC 9530, RFC 9562, Idempotency-Key), OWASP API Security Top 10 (BOLA/BFLA/BOPLA/API4/SSRF), AND full implementation engineering (OpenAPI contract SSOT & route builders, config/env SSOT, narrow domain typing & DTO boundaries, real-engine persistence & seeding, thin handlers & adapter seams, temporal types & localization/digit formatting, HTTP caching/ETags/webhooks/uploads/observability, strict contract/E2E testing, and dependency hygiene).
---

# API Design, Security & Implementation Playbook (`/api-design-patterns` v3)

A production Web API is not a set of database tables wrapped in HTTP handlers, nor is a clean OpenAPI spec enough if the code behind it skips object-level authorization (BOLA), hardcodes routes, leaks ORM models, fakes persistence in `/tmp`, conflates UTC with civil dates, swallows `catch {}` blocks, or tests only happy paths against an in-memory fake DB. Because Web APIs are both **rigid** (machines break on "cosmetic" changes) and **public** (no local copies; every change is forced on consumers), every API must simultaneously satisfy **four public contracts**, **OWASP defense-in-depth**, and **end-to-end implementation hygiene**:

1. **Human Developer Interface** - Operational, Expressive, Simple ("make the common case awesome and the advanced case possible"), Predictable, and backed by one canonical domain glossary and OpenAPI/Protobuf SSOT.
2. **Polyglot SDK & Serialization Interface** - Loss-resistant across languages and wire formats (4-state value/zero/null/missing contract, stringified >53-bit ints & decimals, UTF-8 NFC, strict internal domain types mapped through explicit DTO boundaries).
3. **Distributed Systems & Security Interface** - Four-pillar security (AuthN + BOLA/BFLA/BOPLA AuthZ + Integrity + Dedup), strong `read-your-writes` CRUD, async `Operation` promises, atomic batches, `ETag`/`If-Match` optimistic concurrency, bounded jittered retrial, and signed webhooks.
4. **AI Agent & Machine-First Interface** - Machine-readable error codes (`OperationError` / `RFC 9457`) separated cleanly across Developer/Admin/End-User audiences, bounded payloads (`maxPageSize` + `FieldMask`), and zero-mutation safety previews (`validateOnly: true`, `Purge` defaulting to `force: false`).

**Core Architectural Rule:** Never apply rules blindly like a robot. Separate **Universal Invariants** from **Design Contracts**, **Conditional Rules**, and **Project Preferences**; pass every build through the **5 Lifecycle Phase Gates** (Design -> Contract -> Implementation -> Testing -> Production Readiness).

**Polyglot Note:** Every wire contract in this skill (resources, methods, IDs, pagination, filtering, errors, dedup, versioning) is **language- and framework-agnostic**. Code snippets use the book's TypeScript-idiomatic IDL as *notation*, not as a mandate — the same contracts apply in Python, Go, Rust, C#, or any stack. For idiomatic per-stack implementation (validation, NFC checks, decimal safety, cursor encryption, dedup middleware, signature verification), load `references/synthesis/31-stack-playbooks.md`; snippets in `examples/` are illustrative wire shapes, not stack prescriptions.

---

## 1. The 4-Category Rule Taxonomy (Preventing Blind Over-Enforcement)

Classify every rule into one of four categories so critical security/data bugs are never downgraded AND context-dependent choices are never enforced rigidly where they do not fit:

| Tier | Category | Enforcement Rule | Representative Scope |
|---|---|---|---|
| **Tier 1 (`T1`)** | **Universal Safety, Security & Correctness Invariants** | **Always enforce (`P0`/`P1`).** Non-negotiable across every API. | BOLA/BFLA/BOPLA authorization (UUIDs never replace AuthZ!), zero mass assignment & ORM leakage, zero `403`/`404` existence leaks, zero CRUD side effects, safe `GET` (`RFC 9110`), `Purge` defaults `force: false`, `requestId` + SHA-256 hash, no `OFFSET`/`LIMIT`, no polymorphic methods (`/*/*`), UTF-8 NFC on IDs/map keys, reject over-bounds, strict filter AST/errors, atomic batches, client-only private keys, zero fake persistence, real-engine non-prod test DB, zero empty `catch {}`, zero UTC conversion of civil dates, OWASP API4 limits & SSRF blocking, verify library claims against docs/source. |
| **Tier 2 (`T2`)** | **API Design & Implementation Engineering Contracts** | **Enforce for production APIs (`P1`/`P2`).** Document explicit exceptions when waived. | OpenAPI/Proto SSOT + URL-encoded Route Builders, encrypted `pageToken` + `maxPageSize`, `FieldMask` on `PATCH`, LROs for slow ops, `Retry-After` seconds + non-additive jitter, `RFC 9457` + `OperationError` with 3-audience separation, `validateOnly`, Config/Env SSOT, narrow internal types (zero `any`/suppressions), thin handlers + adapter seams ("date, don't marry"), centralized i18n/digit formatting, `ETag`/`If-Match`, 6-class schema-verified + E2E tests, monorepo dep sync. |
| **Tier 3 (`T3`)** | **Conditional Rules (Context-Dependent)** | **Evaluate domain context & justify choice** (never apply blindly!). | Public URL `/v1` (Google AIP) vs. URL-free header/additive versioning (Zalando), open string values vs. closed truly-immutable enums, which of the 5 Temporal Types fits each field (Instant vs. Civil Date vs. Wall-Clock + IANA TZ vs. Legal Cutoff vs. Duration), Soft Delete vs. GDPR immediate hard delete, asymmetric `RFC 9421` signatures vs. HMAC vs. OAuth 2.0, Association Resource vs. Add/Remove, Perpetual Stability vs. Agile Instability vs. SemVer. |
| **Tier 4 (`T4`)** | **Project Preferences** | **Lock once in `API-CONTRACT.md`** and enforce 100% internal consistency. | `camelCase` vs. `snake_case`, `requestId` body vs. `Idempotency-Key` header, Crockford Base32 + Mod-37 vs. UUIDv7, REST/OpenAPI vs. gRPC/Protobuf, folder layout (`api/v1/`), parameter-object threshold, default `maxPageSize` (`10`/`25`/`50`), Arabic UI digit script (`latn` `123` vs. `arab` `١٢٣`). |

---

## 2. Canonical 5-Layer API Reference Architecture

```text
         [ Human Dev | Polyglot SDK | Distributed Service | AI Agent ]
                                      |
                                      v
+-----------------------------------------------------------------------------+
| LAYER 1: Transport, Contract SSOT, AuthN & Ingress Hardening                |
|  - OpenAPI 3.1/3.2 or Protobuf SSOT -> Route Registry & Typed Builders      |
|  - AuthN (OAuth2 / RFC 9421 + RFC 9530), BFLA guards, CORS, body/rate caps  |
|  - ETag/If-Match/Cache-Control/Vary, Retry-After (sec), traceparent, probes |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
| LAYER 2: Thin Handler, Schema Boundary & Cross-Cutting Safety Guards        |
|  - Shared Zod/Pydantic/Serde schemas (reject over-bounds, 4-state null/miss)|
|  - BOPLA allowlisted Input DTOs (zero mass assignment), FieldMask parsing   |
|  - Dedup (requestId + SHA-256 + in-flight lock), validateOnly / Purge guard |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
| LAYER 3: Pure Domain Services, BOLA Guards & Adapter/Testing Seams          |
|  - Narrow internal types (zero `any`), typed dispatch tables (no if/else)   |
|  - Standard CRUD (zero side effects) + Scoped Custom Methods (`:` verb)     |
|  - Thin Vendor Adapters ("date, don't marry"), language-neutral codes       |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
| LAYER 4: Async Execution, Collective Engines, Events & History              |
|  - Top-level LRO Manager (`/operations/*`), Rerunnable Jobs + Executions    |
|  - Encrypted Cursor Pagination, Hermetic AST Filtering, Import/Export       |
|  - Soft Delete, Resource Revisions, Signed Outbound Webhooks + DLQ + SSRF   |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
| LAYER 5: Real Persistence, BOLA-Scoped Repos & Config/Environment SSOT      |
|  - Tenant/owner-scoped queries + BOPLA Response DTO mappers (0 ORM leaks)   |
|  - API-to-DB constraint & default parity, ACID txn for Batch/Dedup/Restore  |
|  - Startup-validated 3-bucket Config SSOT, real-engine test DB + reset/seed |
+-----------------------------------------------------------------------------+
```

---

## 3. Reference Routing Table (51-File Progressive Disclosure)

**Task-level routing lives in `MAP.md`** — it maps intents ("IF YOU WANT XYZ") to files and states the mandatory reading obligations per mode. Open it first when unsure which files a task requires.

References are grouped by corpus: `references/book/` (the 30 book chapters + 2 front-matter syntheses), `references/modules/` (implementation-engineering modules 34–41), `references/synthesis/` (stack playbooks, pitfalls catalog, audit gates). Start at `references/README.md` for the local map and numbering legend; per-directory maps live in `book/README.md` and `modules/README.md`.

Load **only** the reference files needed for the current task (or all relevant modules during a full `/api-design-patterns` audit).

### Foundation & Cross-Cutting Contract

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/00-api-contract-and-archetypes.md` | Synthesis | **Start here for new APIs:** 10-point Pre-Design Checklist, 7 Endpoint Archetypes, API Contract Template, Cross-Chapter Tension Map, 4-Priority Roadmap. |
| `references/book/01-foundations-and-pattern-anatomy.md` | Ch 1 & Ch 2 | Web APIs vs. libraries, stateful vs. stateless, RPC vs. resource-oriented, 4 quality pillars, Rigidity x Visibility, Twapi pagination/export case study. |

### Part 2: Wire Design Principles (Ch 3 - Ch 5)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/02-naming.md` | Ch 3 | Expressive/simple/predictable names, American English, imperative vs. indicative mood, prepositions as smells, pluralization, casing, reserved keywords, units (Mars Climate Orbiter), `maxPageSize`. |
| `references/book/03-resource-scope-and-hierarchy.md` | Ch 4 | Resource layout, ERDs, reference vs. M:N vs. self-reference vs. hierarchy, inline vs. reference costs, 3 anti-patterns (resources for everything, deep hierarchies, inline everything). |
| `references/book/04-data-types-defaults-and-serialization.md` | Ch 5 | 4-state value/zero/null/missing across JSON/Protobuf/languages, booleans & negative-flag trap, stringified 64-bit/decimals, UTF-8 NFC & UTF-32 bounds, wire enums vs. strings, atomic lists, maps vs. custom types. |

### Part 3: Core Patterns & Async Work (Ch 6 - Ch 11)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/05-resource-identification.md` | Ch 6 | 7 ID attributes, Crockford Base32, Base37 Mod-37 checksums, collection prefixes, ownership-only hierarchy, 60-bit vs. 120-bit sizing, banning user-chosen IDs, tombstoning, DB storage, UUIDv7 (`RFC 9562`). |
| `references/book/06-standard-methods.md` | Ch 7 & RFC 9110 | Get (safe), List, Create, Update (`PATCH`), Delete (imperative `404` vs. RFC 9110 §9.2.2 idempotent server effect!), Replace (`PUT`), `405` vs. `403` vs. `404`, zero side effects, read-your-writes consistency. |
| `references/book/07-partial-updates-and-retrievals.md` | Ch 8 | `FieldMask` on `GET` and `PATCH`, repeated query transport, 5 escaping rules, no array-index addressing, `items.*.field` read-only, implicit masks, deleting dynamic map keys, unknown fields as `undefined`, JSON Patch/Merge Patch. |
| `references/book/08-custom-methods.md` | Ch 9 | State transitions & side effects, `POST` + `:` verb syntax, resource vs. collection targets, `-` multi-parent wildcard, stateless vs. anchored methods, avoiding custom-method crutches. |
| `references/book/09-long-running-operations.md` | Ch 10 | `Operation<ResultT, MetadataT>`, top-level `/operations/*`, polling vs. `GET :wait` (SLO isolation), `OperationError` inside `200 OK`, progress metadata, `:cancel`, `:pause`/`:resume`, uniform completion-based `expireTime`. |
| `references/book/10-rerunnable-jobs.md` | Ch 11 | Separating config permissions from run permissions, `Job` sync CRUD, parameterless `POST :run`, immutable read-only `Execution` sub-resources with embedded `Job` snapshot. |

### Part 4: Resource Relationships & Polymorphism (Ch 12 - Ch 16)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/11-singleton-sub-resources.md` | Ch 12 | Splitting by size, security, or volatility; `Get`/`Update`/`:reset` only (`405` on Create/Delete/List); cascading parent lifecycle; banning root singletons and nested singletons. |
| `references/book/12-cross-references.md` | Ch 13 | `*Id` static references, `targetId` + `targetType` dynamic references, tolerating dangling pointers against circular locks & write stampedes, reference vs. cached value. |
| `references/book/13-association-resources.md` | Ch 14 | M:N with metadata (`Membership`), composite uniqueness (`409`), immutable FK fields ignored on update, alias list methods, referential integrity (`412` Restrict vs. Do Nothing). |
| `references/book/14-add-and-remove-custom-methods.md` | Ch 15 | M:N without metadata, managing resource selection, ID-only `:add` (`409`) & `:remove` (`412`), bidirectional implicit listing. |
| `references/book/15-polymorphism.md` | Ch 16 | Unified listing test, immutable `type: string` discriminator, superset vs. union structures, ignoring irrelevant subtype fields, banning polymorphic methods (`DELETE /*/*`). |

### Part 5: Collective Operations (Ch 17 - Ch 23)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/16-copy-and-move.md` | Ch 17 | `:copy`/`:move` ID parity, cascading children, internal vs. external refs, Copy-on-Write blobs, rejecting inherited-metadata conflicts, snapshot atomicity vs. write-lock DoS. |
| `references/book/17-batch-operations.md` | Ch 18 | `BatchGet` (`GET`), `BatchCreate`/`Update`/`Delete` (`POST`), 100% atomicity, order preservation, hoisted conflict rejection, `-` cross-parent sharding trap, hard caps (no pagination). |
| `references/book/18-criteria-based-deletion.md` | Ch 19 | `:purge` safety guardrails, empty-filter typo hazard, inverted safe default (`force: false`), non-underestimated `purgeCount`, `purgeSample` (~100 IDs). |
| `references/book/19-anonymous-writes.md` | Ch 20 | Unaddressable telemetry/analytics `:write` & `:batchWrite`, `entry` vs. `resource`, `void`/`202 Accepted` (never LROs), eventual consistency. |
| `references/book/20-pagination.md` | Ch 21 | `maxPageSize`, AES-GCM encrypted opaque `pageToken`, empty `nextPageToken` termination, keyset/snapshot vs. `OFFSET`/`LIMIT` ban, smear, TTL (~60m), intra-resource `GET :read`. |
| `references/book/21-filtering.md` | Ch 22 | String DSL (AIP-160/CEL) vs. JSON query, hermetic single-resource AST evaluation (zero SQL injection/joins), banning `tags[0]`, strict `400` errors, custom functions. |
| `references/book/22-importing-and-exporting.md` | Ch 23 | Direct storage transfer, decoupled `DataSource`/`DataDestination` vs. `InputConfig`/`OutputConfig`, import/export vs. backup/restore, ignoring IDs on import, `importRequestId`, leaving partial export files, export-only `filter`. |

### Part 6: Safety, Versioning, Retrial, Auth & Errors (Ch 24 - Ch 30)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/book/23-versioning-and-compatibility.md` | Ch 24 | Compatibility spectrum (IoT memory, `200->400` fixes, floats, GDPR, latency regressions, ML drift, rate limits), Perpetual Stability vs. Agile Instability vs. SemVer, `Deprecation`/`Sunset`. |
| `references/book/24-soft-deletion.md` | Ch 25 | Output-only `deleted: boolean` vs. `state`, `expireTime`, modified `Get`/`List (includeDeleted)`/`Delete (returns resource + 412)`, `:undelete (412)`, `:expunge`, batch inheritance. |
| `references/book/25-request-deduplication.md` | Ch 26 | Client-generated `requestId`, banning derived body hashes, full response cache, deliberate stale replay, SHA-256 collision check (`409`), sliding 5m TTL, `Idempotency-Key` bridge. |
| `references/book/26-request-validation.md` | Ch 27 | `validateOnly: boolean` (default `false`), dry-run for mutations & paid queries, skipping non-validatable external side effects, never poisoning dedup cache. |
| `references/book/27-resource-revisions.md` | Ch 28 | Random 60-bit Base32 + checksum `revisionId`, implicit vs. explicit `:createRevision`, `GET id@revId`, `:listRevisions`, append-only `:restoreRevision`, hard-delete `:deleteRevision` (`412` on current). |
| `references/book/28-request-retrial.md` | Ch 29 | 3-tier HTTP retry eligibility, bounded exponential backoff + non-additive jitter against stampeding herds, `Retry-After` integer seconds only (defeating clock skew). |
| `references/book/29-request-authentication.md` | Ch 30 | Origin/Integrity/Nonrepudiation, client-only private keys, canonical request fingerprinting, `RFC 9421` + `RFC 9530` upgrade, key rotation, asymmetric vs. HMAC vs. OAuth2. |
| `references/book/30-error-contracts-and-http-semantics.md` | Cross-Ch | Complete HTTP status map across all 30 chapters, `OperationError`, `RFC 9457 Problem Details`, security error masking. |

### Part 7: Implementation Engineering, OWASP Security, Persistence, i18n & Verification (v2/v3)

| Reference File | Scope | Load When Working On... |
|---|---|---|
| `references/modules/34-routing-version-layout-and-config.md` | Impl §1,2,4 | Canonical domain glossary, abbreviation dictionary, verb semantics, OpenAPI 3.1/3.2 Contract SSOT + Route Builders, Google vs. Zalando URL vs. folder versioning, 3-bucket Config/Env SSOT, banning `hostname === "localhost"`. |
| `references/modules/35-domain-typing-and-dto-boundaries.md` | Impl §3 | Narrow internal types vs. wire strings, banning `any`/suppressions, branded IDs, verifying scraper/source nullability, shared validation schemas, parameter objects, canonical domain models vs. DTOs, mass-assignment defense. |
| `references/modules/36-persistence-constraints-and-seeding.md` | Impl §6 | Banning fake persistence (`/tmp`/RAM/session), ORM-to-DTO isolation, API-to-DB constraint & default parity, real-engine test DB parity & prod-DB ban, realistic scenario seeding (roles/states/empty/large/disabled), `db:reset`, zero fixtures/`if (isTest)` in prod. |
| `references/modules/37-implementation-architecture-and-seams.md` | Impl §5,7 | Reusing project error architecture, 3-audience error separation (Dev / Admin — no raw `XTF`! / End User), field validation vs. login anti-enumeration, banning empty `catch {}`, thin handlers, dispatch tables, testing seams, "date, don't marry" third-party adapters, dead-code hygiene. |
| `references/modules/38-dates-timezones-and-localization.md` | Impl §8 | Temporal Decision Gate (5 types: Instant, Civil Date, Wall-Clock + IANA TZ, Legal Cutoff, Duration; fixed offset != TZ), centralized locale config, mixed-language & Arabic/Latin digit consistency (`123` vs `١٢٣`), keeping translations out of business logic. |
| `references/modules/39-http-caching-concurrency-webhooks-and-uploads.md` | HTTP Ops | `ETag`/`If-Match` (`412`), `Cache-Control`/`Vary`/`304`, signed outbound webhooks + DLQ + SSRF blocking, presigned uploads + magic-byte MIME checks, body caps (`413`), timeouts, `traceparent` logging, `/healthz` vs. `/readyz`. |
| `references/modules/40-testing-integrity-and-dependency-hygiene.md` | Impl §9,10 | 6-class test coverage + E2E loading/empty/error/console-error checks, strict schema verification, real-engine DB isolation & cheap seams, strict test typing, zero warning suppressions, verifying library claims against docs/source, lockfiles & monorepo sync. |
| `references/modules/41-owasp-api-security-and-authz.md` | OWASP 2023 | Four-pillar security model (AuthN / AuthZ / Integrity / Dedup), **BOLA (API1)**, **BOPLA (API3)**, **Unrestricted Resource Consumption (API4)**, **BFLA (API5)**, **API7/8/9/10**, and why UUIDs never replace AuthZ. |
| `references/synthesis/31-stack-playbooks.md` | Polyglot | Idiomatic patterns for **TypeScript (OpenAPI/Zod/Hono)**, **Python (FastAPI/Pydantic v2/Django DRF)**, **Go (net/http/Connect/Protobuf)**, **Rust (Axum)**, and **C#/.NET**. |
| `references/synthesis/32-pitfalls-catalog.md` | All | Risk-prioritized (`P0`/`P1`/`P2`) index of **380+ classified API design, OWASP security & implementation failure modes (`API-001` - `API-385`)**. |
| `references/synthesis/33-audit-gates-and-verification.md` | Audit/CI | **5 Lifecycle Phase Gates**, **25-Area Audit Checklist**, spec + code Grep/Spectral/Buf heuristics, 7-Field Finding Format + 13-Field Rule Metadata, **12 CI Quality Gates**, 22-Row Test Matrix, 6 Hostile Suites, Scenarios A-G. |

---

## 4. Before & After Examples Routing Table (`examples/`)

| Example File | Load When Implementing or Fixing... |
|---|---|
| `examples/01-naming-hierarchy-and-types.md` | Bad naming/units, deep hierarchy flattening, `null` vs. missing vs. zero-value bugs, JS 64-bit/float corruption, Unicode NFC collisions. |
| `examples/02-ids-standard-methods-and-field-masks.md` | Sequential IDs vs. Crockford Base32 + Mod-37 / UUIDv7, `403`/`404` existence leaks, hidden side effects in `POST`/`PATCH`, `PUT` clobbering, dynamic map key deletion via `FieldMask`. |
| `examples/03-custom-methods-lros-jobs-and-relationships.md` | Hanging sync calls vs. `Operation` + `:wait`/`:cancel`, `Job` + `Execution`, Singleton `:reset`, Polymorphic Resource vs. banned Polymorphic Method. |
| `examples/04-copy-move-batch-purge-pagination-and-filtering.md` | Partial-success batch vs. atomic ordered Batch, `Purge` typo disaster vs. `force: false` preview, `OFFSET`/`LIMIT` vs. encrypted `pageToken`, JSON query vs. strict hermetic filter string. |
| `examples/05-versioning-soft-delete-dedup-validation-and-revisions.md` | `state="deleted"` ambiguity vs. `deleted: boolean`, duplicate payment vs. `Idempotency-Key` + SHA-256, `validateOnly` dry-run, append-only `:restoreRevision`. |
| `examples/06-retrial-auth-testing-and-audit-outputs.md` | Stampeding herd & `Retry-After` clock skew, `RFC 9421` + `RFC 9530` request signing, golden 7-field `/api-design-patterns` audit finding. |
| `examples/07-routes-config-persistence-and-architecture.md` | Hardcoded routes & `hostname === "localhost"` vs. Route Registry & Config SSOT; fake persistence, ORM leak, mass assignment & empty `catch {}` vs. allowlisted DTO + thin handler + testing seam. |
| `examples/08-dates-i18n-caching-testing-and-dependencies.md` | UTC-shifted birthdays, DST-broken meetings & mixed `123`/`١٢٣` digits vs. 5 temporal types & centralized i18n; `ETag`/`If-Match` `412`; strict schema-verified isolated contract test. |

---

## 5. Operating Modes

### Mode A: Architecting & Implementing a New Web API (5 Lifecycle Phase Gates)

1. **Gate 1 (Design):** Load `references/book/00`, `01`, `02`–`06`, `38`, `41`. Complete the 10-Point Pre-Design Checklist, lock `T3`/`T4` choices in `API-CONTRACT.md`, and establish the Domain Glossary, Verb Semantics Matrix, and Temporal Type classifications.
2. **Gate 2 (Contract):** Author the canonical OpenAPI (3.1 / 3.2.1) or Protobuf contract first (DTOs, `RFC 9457` errors, Pagination/Filtering, Versioning policy, explicit BOLA/BFLA/BOPLA authz rules).
3. **Gate 3 (Implementation):** Load `references/synthesis/31`, `34`–`37`, `39` + relevant Part 4–6 modules. Build Contract-backed Route Builders, 3-bucket Config/Env SSOT, narrow domain types, thin handlers, vendor adapters ("date, don't marry"), and real durable storage.
4. **Gate 4 (Testing):** Load `references/modules/40` & `33`. Build isolated real-engine Test DB, deterministic scenario seeds + `db:reset`, 22-Row Test Matrix, strict schema parity checks, and E2E UI state/console assertions.
5. **Gate 5 (Production Readiness):** Pass all **12 CI Quality Gates** and **Hostile Suites `H1`–`H6`**.

### Mode B: Running an `/api-design-patterns` Full Spec + Codebase Audit

1. Inspect real repository artifacts (OpenAPI/Protobuf specs, routes, authz/BOLA queries, DTOs, config/env, DB schemas/migrations/seeds, error handlers, tests, lockfiles/manifests). Never emit ungrounded advice.
2. Load `references/synthesis/33-audit-gates-and-verification.md`, `references/synthesis/32-pitfalls-catalog.md`, `references/modules/41-owasp-api-security-and-authz.md`, and `examples/06-retrial-auth-testing-and-audit-outputs.md`.
3. Execute the **25-Area Audit Checklist** and **Spec + Code Recon Heuristics**.
4. Report every finding using the **Mandatory 7-Field Finding Format**, tagged with Priority (`P0`/`P1`/`P2`), Policy Tier (`T1`/`T2`/`T3`/`T4`), Rule ID (`API-xxx`), and Epistemic Status (`Confirmed Defect` | `Architectural Risk` | `Unverified Recommendation`).
5. Split remediation into **Phase 1: Critical Safety, OWASP Security, Persistence & Breaking-Risk Fixes (`P0`/`P1`)** (evaluating Ch 24 impact) and **Phase 2: Implementation Hygiene, Scalability & Maintainability (`P2`)**.

### Mode C: Targeted Subsystem Hardening

Load the exact 1–2 relevant `references/` files PLUS the matching `examples/` file, apply all invariants (respecting `T3` conditional applicability!), and verify against the matching Hostile Suite (`H1`–`H6`) in `references/synthesis/33`.

---

## 6. Twenty Non-Negotiable Red-Line Rules (`T1` Universal Blockers)

1. **Zero Broken Object/Function/Property AuthZ (BOLA/BFLA/BOPLA):** Enforce tenant/owner scoping on every resource & indirect ID, default-deny function roles, and explicit read/write property allowlists — UUIDs never replace authorization.
2. **Zero Existence Leaks on Unauthorized Lookups:** Mask unauthorized single-resource lookups consistently (`404`); return `405` (never `404`) for unsupported methods.
3. **Zero Side Effects in Standard Methods & Safe `GET`:** `GET` never mutates state (`RFC 9110`); `Create`/`Get`/`List`/`Update`/`Delete` stay pure; move state transitions and external calls to Custom Methods (`:verb`).
4. **Zero Silent Truncation or Lossy Wire Numbers:** Reject over-bound inputs (`400`); enforce UTF-8 NFC on IDs/map keys; serialize >53-bit integers and exact decimals as JSON strings.
5. **Zero Unbounded Collections or `OFFSET`/`LIMIT` Leakage:** Paginate every `List` from Day 1 with `maxPageSize` and encrypted opaque `pageToken`; terminate only on empty `nextPageToken`.
6. **Zero Unprotected Bulk Destruction (`Purge`):** Default `:purge` to preview-only (`force: false`) with non-underestimated `purgeCount` + `purgeSample`.
7. **Zero Partial-Success Ambiguity in Atomic Batches:** Batch methods succeed or roll back 100%, preserve exact input order, and reject conflicting hoisted fields.
8. **Zero Array-Index Addressing on the Wire:** Ban `items[0]` in `FieldMask`, `PATCH`, and `Filter`; treat lists atomically or promote to Map/Subcollection.
9. **Zero Polymorphic Methods:** Never expose `DELETE /*/*` across distinct resource types; use polymorphic resources with immutable `type`.
10. **Zero Unverified Request Deduplication Collisions:** Never hash bodies to invent `requestId`; verify `(caller, endpoint, key)` + SHA-256 fingerprint (`409` on mismatch) + in-flight lock.
11. **Zero Silent Filter Failures or SQL Injection:** Parse `filter: string` into an allowlisted AST with parameterized queries; reject unknown static fields/type mismatches (`400`); evaluate hermetically.
12. **Zero Clock-Dependent Retries or Unjittered Loops:** Send `Retry-After` as integer seconds; enforce bounded exponential backoff + non-additive random jitter.
13. **Zero Server-Generated Private Keys or Unsigned Targets:** Client generates/holds private keys; `RFC 9421` + `RFC 9530` signatures cover method, path, host, freshness timestamp, and raw body digest.
14. **Zero Fake Persistence, ORM Leakage, or Mass Assignment:** Persist durably in real storage (never `/tmp`/RAM/session stubs); map all writes through allowlisted input DTOs and all reads through explicit response DTOs.
15. **Zero Production DB or Fake-Engine Mismatch in Tests & Zero Fixtures in Prod:** Enforce env DB isolation with abort guards, test DB behavior against the real production DB engine, and ban `if (NODE_ENV === "test")` / mocks in production code.
16. **Zero Empty Exception Handlers, Generic Errors, or Cryptic UI Leaks:** Ban `catch {}` / `except: pass` and raw `Error("Something went wrong")`; separate Developer logs, Admin context, and End-User localized messages.
17. **Zero Temporal Conflation:** Never convert civil dates (`birthDate`) to UTC timestamps or store future scheduled wall-clock events without an explicit IANA timezone ID (fixed offset != TZ).
18. **Zero Unverified Library Claims or Silenced Quality Gates:** Verify third-party library behavior in official docs/source; never ship failing lint/typecheck/build/contract tests or lazy `eslint-disable`/`@ts-ignore` suppressions.
19. **Zero Unhardened Ingress/Outbound Boundaries (OWASP API4/7/8):** Enforce rate limits (especially login/reset/expensive ops), body size caps (`413`), server timeouts, private `Cache-Control`/`Vary`, magic-byte upload checks, and webhook/import SSRF IP blocking.
20. **Zero Shadow Endpoints or Unvalidated Upstream Consumption (OWASP API9/10):** Track all deployed endpoints in the OpenAPI/Protobuf inventory and strictly validate, timeout, and bound every third-party upstream response.

# 00: API Contract, Endpoint Archetypes & Cross-Chapter Tensions

Start here whenever designing a new API or auditing an existing one. Not every endpoint needs every pattern in the 30-chapter catalog. Applying `validateOnly`, `LROs`, `Revisions`, and `Soft Delete` blindly to a simple read-only endpoint creates bloat; omitting `Pagination`, `FieldMask`, or `Request Deduplication` on endpoints that need them causes permanent breaking changes once public traffic arrives.

---

## 1. The 10-Point Pre-Design Checklist (Lock Before Writing Code)

Answer these 10 questions before writing the first OpenAPI path or `.proto` file. Because Web APIs are **Rigid + Public** (Ch 2), deferring these choices turns reversible two-way doors into irreversible one-way doors:

1. **Audience & Stability Profile (Ch 2, Ch 24):** Who consumes this API (internal services, startups, banks, constrained IoT devices, AI agents)? Define the backward-compatibility bar and deprecation horizon upfront.
2. **Statefulness & Style (Ch 1, Ch 9):** Which capabilities manage persistent state (Resource-Oriented Standard Methods) vs. pure computation/workflows (Stateless or Anchored Custom Methods)?
3. **Resource Ownership vs. Association (Ch 4, Ch 6):** Draw the ERD. Which parent-child edges represent **true immutable ownership** (cascading delete + cascading IAM -> hierarchical path) vs. **mutable associations** (cross-reference, association resource, or add/remove)?
4. **Identifier Policy (Ch 6):** Server-generated only (default) or client-specified? Scope of uniqueness (per-type 60-bit vs. global 120-bit)? Wire format (Crockford Base32 + Mod-37 checksum vs. UUIDv7)?
5. **Serialization & Nullability Rules (Ch 5):** JSON, Protobuf, or both? How do `missing`, `null`, and zero-values (`""`, `0`, `false`, `[]`, `{}`) behave? Which numeric fields need string serialization (IDs, >53-bit ints, money/decimals)?
6. **Latency & Async Threshold (Ch 10, Ch 11):** What is the synchronous latency SLO (e.g., p99 < 500ms)? Any operation that can exceed it MUST return `Operation<ResultT, MetadataT>` from Day 1. Does it also need saved config / split permissions / scheduling (`Job` + `Execution`)?
7. **Collection Scale & Querying (Ch 7, Ch 21, Ch 22):** Will collections ever exceed ~50 items? If yes, bake in `maxPageSize`, encrypted `pageToken`, `nextPageToken`, and `filter: string` from v1. Avoid exact counts and global sorting unless proven bounded.
8. **Mutation Safety & Recovery (Ch 8, Ch 19, Ch 25, Ch 26, Ch 27, Ch 28):** Which mutations are non-idempotent (`requestId` dedup)? Which are destructive (`Soft Delete`, `validateOnly`, `Purge force: false`)? Do legal/audit requirements demand immutable `Resource Revisions`?
9. **Error & Retry Contract (Ch 10, Ch 29, Ch 30):** Standardize one machine-readable error schema (`RFC 9457 Problem Details` / `OperationError`), canonical HTTP status rules, and `Retry-After` seconds header.
10. **Authentication & Nonrepudiation (Ch 30):** Do third-party audits or regulated records require cryptographic nonrepudiation (asymmetric `RFC 9421` signatures), or are OAuth 2.0 / HMAC + TLS sufficient?

---

## 2. The 7 Endpoint Archetypes Matrix (Conditional Rules)

Map every endpoint in your API to one of these 7 archetypes so audits apply only the rules that fit:

| Archetype | Example | Mandatory (`T1`) | Recommended (`T2`) | Explicitly N/A (Do Not Demand) |
|---|---|---|---|---|
| **A1. Standard CRUD Resource** | `ChatRoom`, `Invoice` | Standard verbs (`GET`/`POST`/`PATCH`/`DELETE`), zero side effects, `read-your-writes`, no `403`/`404` leak, imperative `DELETE` (`404` on repeat). | `FieldMask` on `PATCH`, `requestId` on `POST`, `Soft Delete` if recovery matters, `ETag` if concurrent replaces exist. | `:run`, `Operation` (unless slow), `force: false`. |
| **A2. Collection Browser (`List`)** | `GET /chatRooms` | `maxPageSize` + opaque encrypted `pageToken` + `nextPageToken` from Day 1, access-filtered view, no `OFFSET`/`LIMIT`, strict filter errors, hermetic filter evaluation. | `filter: string` (AIP-160/CEL), `includeDeleted` (if soft delete enabled), `resultCountEstimate` only if essential. | `requestId`, `validateOnly`, exact `totalCount`, global `orderBy` over sharded stores. |
| **A3. Singleton Sub-Resource** | `GET/PATCH /drivers/*/location` | Parent required (no root singleton, no singleton-of-singleton), only `Get` + `Update` (return `405` on `Create`/`Delete`/`List`), cascading parent lifecycle. | `POST :reset` to restore defaults, `FieldMask` on `PATCH`. | `Create`, `Delete`, `List`, `Pagination`. |
| **A4. State-Transition / Action Custom Method** | `POST /emails/*:send`, `:copy`, `:move` | `POST` verb + `:` separator, imperative verb-noun name, reject conflicting inherited metadata, snapshot atomicity where feasible. | `requestId` dedup, `validateOnly`, return `Operation` if slow, Copy-on-Write for binary blobs. | Standard CRUD no-side-effects ban (side effects are explicitly allowed and documented here). |
| **A5. Long-Running / Scheduled Work** | `Operation`, `BackupJob` | Top-level `/operations/*`, `OperationError` inside `200 OK`, separate `GET :wait` (never `?wait=true`), parameterless `POST :run` on Jobs, read-only `Execution` snapshots. | `:cancel`, `:pause`/`:resume` (with `metadata.paused`), uniform completion-based `expireTime` (e.g., 30d). | Explicit `CreateOperation`, `CreateExecution`, `UpdateExecution`. |
| **A6. Collective / Bulk / Ingestion** | `:batchUpdate`, `:purge`, `:write`, `:import`, `:export` | Atomic Batch (all-or-nothing) + order preservation + conflict rejection; `Purge` defaults `force: false` + `purgeSample`; `:write` returns `void`/`202` (never LRO); Import/Export split `DataSource` from `InputConfig`. | Upper batch size cap (never paginate batches), `importRequestId` for retry-safe imports, `filter` on Export only (banned on Import). | Partial-success batch arrays, `filter` on `:import`, pagination on `:batchGet`. |
| **A7. Security / Regulated / Financial** | Payments, Health Records, Legal Contracts | String-serialized exact decimals & >53-bit ints, mandatory `requestId` + SHA-256 fingerprint, `RFC 9421` asymmetric signatures if nonrepudiation required, immutable `Resource Revisions` (if audit trail needed). | `validateOnly: true`, `Retry-After` seconds, `DeleteRevision` (`412` on current, hard-delete only). | Soft-deleting individual revisions, server-generated private keys. |

---

## 3. Reusable API Contract Template (Lock Tier 3 Decisions Once)

Every repository using this skill should commit an `API-CONTRACT.md` (or header block in its OpenAPI/Proto spec) locking these decisions:

```markdown
# API Design Contract: <Service Name>

- **Primary Protocol & IDL:** HTTP/JSON + OpenAPI 3.1 | gRPC + Protobuf v3
- **Field Casing (`T3`):** camelCase (JSON/OpenAPI) | snake_case (Protobuf)
- **URL Collection Casing (`T3`):** camelCase (`/chatRooms`) | kebab-case (`/chat-rooms`)
- **Resource ID Format (`T3`):** Crockford Base32 + Mod-37 Checksum (60-bit / 120-bit) | UUIDv7 (`RFC 9562`)
- **ID Ownership (`T2`):** Server-generated exclusively (exceptions documented per resource)
- **Versioning Strategy (`T2`):** Perpetual Stability | Agile Instability (cadence + deprecation window) | SemVer
- **Compatibility Bar (`T2`):** Additive fields compatible? Bug fixes (`200->400`) breaking? Latency SLA threshold?
- **Pagination Defaults (`T3`):** `maxPageSize` default = `25`, hard cap = `100`, token TTL = `60m` (AES-GCM encrypted)
- **Partial Updates (`T2`):** `PATCH` with implicit mask + explicit `?fieldMask=...` (repeated params)
- **Deduplication Transport (`T3`):** Body `requestId` (Book Ch 26) | `Idempotency-Key` Header (IETF Draft-09), sliding TTL = `5m`
- **Error Envelope (`T2`):** `RFC 9457 Problem Details` (`application/problem+json`) + `OperationError` for LROs
- **Authentication Tier (`T1/T2`):** OAuth 2.0 + TLS | HMAC | `RFC 9421` Asymmetric Signatures + `RFC 9530 Content-Digest`
- **LRO Expiration Policy (`T2`):** Uniform `30 days` from completion timestamp (`expireTime`)
```

---

## 4. Cross-Chapter Tension & Interaction Map (Critical Subtle Rules)

Many real production bugs happen at the **intersection** of two patterns. Memorize these deliberate contrasts and interactions from the book:

| Pattern A | Pattern B | Exact Rule at the Intersection |
|---|---|---|
| **Ch 8 (`FieldMask`)** | **Ch 22 (`Filtering`)** | **Deliberate Contrast:** Unknown fields in a `FieldMask` are silently treated as `undefined` (for cross-version evolution). Unknown fields or type mismatches in a `Filter` MUST immediately return `400 Bad Request` (silent failure hides typos and turns `Purge` catastrophic). |
| **Ch 7 (`Delete`)** | **Ch 25 (`Soft Delete`)** | Hard `Delete` returns `void` and fails with `404` on repeat. Soft `Delete` returns the **modified Resource** (with `deleted: true`, `expireTime`) and fails with **`412 Precondition Failed`** if already soft-deleted. |
| **Ch 18 (`Batch Delete`)** | **Ch 25 (`Soft Delete`)** | `BatchDelete` inherits the single-resource `Delete` semantics: if the resource uses soft delete, `BatchDelete` soft-deletes atomically, and permanent bulk removal requires `BatchExpunge`. |
| **Ch 25 (`Soft Delete`)** | **Ch 28 (`Resource Revisions`)** | Even if a resource supports soft deletion, **revisions themselves are never soft-deleted**. `:deleteRevision` always hard-deletes (needed for PII/legal scrubbing) and fails with `412` on the current revision. |
| **Ch 12 (`Singleton`)** | **Ch 10 (`LRO`) / Ch 25 (`Soft Delete`)** | A singleton acts like a property during parent deletion: if parent delete is an LRO, the singleton disappears only when the LRO finishes; if parent is soft-deleted, the singleton persists until the parent is expunged/expired. |
| **Ch 19 (`Purge`)** | **Ch 27 (`Request Validation`)** | Standard methods default to **execute** (`validateOnly: false`). `Purge` intentionally **inverts** the default to preview-only (`force: false`) because a typo like `fliter` yields an empty filter matching every record. |
| **Ch 20 (`Anonymous Writes`)** | **Ch 10 (`LRO`) & Ch 26 (`Dedup`)** | `:write` NEVER returns an LRO (creating an Operation per telemetry event defeats the space/compute savings and unaddressable entries cannot be tracked through pipelines). Use `202 Accepted` + `requestId` dedup instead. |
| **Ch 23 (`Import`)** | **Ch 6 (`IDs`) & Ch 26 (`Dedup`)** | Because `:import` ignores source `id` fields (when server-generated IDs are enforced), retrying a failed import causes duplicates unless entries carry a separate `importRequestId` deduplication field. |
| **Ch 26 (`Dedup`)** | **Ch 29 (`Retrial`)** | `500`, `502`, and `504` errors are **"Maybe Retriable"** because the server may have completed the mutation before failing. Non-idempotent endpoints can ONLY be safely retried on `500/502/504` when protected by `requestId` deduplication. |

---

## 5. The 4-Priority Implementation Roadmap

Build API capabilities in this order so foundational contracts never require breaking rewrites:

1. **Priority 1 - Irreversible Surface Foundations (Day 1):** Resource ERD & Naming (Ch 3-4), Data Types/Serialization/NFC (Ch 5), Permanent Unpredictable IDs (Ch 6), Standard Methods & Status Codes (Ch 7), Opaque Cursor Pagination (Ch 21), Error Envelope (Ch 10/30), Versioning Policy (Ch 24).
2. **Priority 2 - Safe Mutations & Core Extensions (v1.0 Launch):** `FieldMask` Partial Updates (Ch 8), Scoped Custom Methods `:` (Ch 9), Request Deduplication `requestId` + SHA-256 (Ch 26), Retrial & `Retry-After` (Ch 29), Authentication (Ch 30).
3. **Priority 3 - Scale, Async & Relationships (v1.x Growth):** LROs `/operations/*` (Ch 10), String Filtering (Ch 22), Relationship Patterns (Ch 12-16), Atomic Batch Operations (Ch 18), `validateOnly` Dry-Runs (Ch 27).
4. **Priority 4 - Advanced Lifecycle & Bulk Data (Specialized Needs):** Rerunnable Jobs + Executions (Ch 11), Soft Deletion (Ch 25), Resource Revisions (Ch 28), Import/Export (Ch 23), Copy/Move (Ch 17), Anonymous Writes (Ch 20), Criteria-Based Purge (Ch 19 - only if strictly necessary).

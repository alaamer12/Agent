# Book Chapters — Local Map

> One file per API design pattern from JJ Geewax's *API Design Patterns*. File prefix = sort order; chapter = prefix + 1 (stated in each H1). Audit codes for every chapter live in `../synthesis/32-pitfalls-catalog.md` (Source column maps code → chapter). Snippets use the book's TypeScript-idiomatic IDL as *notation* — the contracts are language-agnostic; per-stack idioms live in `../synthesis/31-stack-playbooks.md`.

| File | Chapter | Concern |
|---|---|---|
| `00-api-contract-and-archetypes.md` | Ch 1–2 (synthesis) | **Start here for new APIs:** 10-point pre-design checklist, 7 endpoint archetypes, API contract template, cross-chapter tension map, 4-priority roadmap. |
| `01-foundations-and-pattern-anatomy.md` | Ch 1 & 2 | Web APIs vs. libraries, stateful vs. stateless, RPC vs. resource-oriented, 4 quality pillars, Rigidity × Visibility, Twapi case study. |
| `02-naming.md` | Ch 3 | Expressive/simple/predictable names, American English, imperative mood, prepositions as smells, units, `maxPageSize`. |
| `03-resource-scope-and-hierarchy.md` | Ch 4 | Resource layout, ERDs, reference vs. M:N vs. hierarchy, inline vs. reference costs, 3 anti-patterns. |
| `04-data-types-defaults-and-serialization.md` | Ch 5 | 4-state value/zero/null/missing, stringified 64-bit/decimals, UTF-8 NFC, wire enums vs. strings, atomic lists, maps. |
| `05-resource-identification.md` | Ch 6 | 7 ID attributes, Crockford Base32, Mod-37 checksum, 60-bit vs. 120-bit, banning user-chosen IDs, tombstoning, UUIDv7. |
| `06-standard-methods.md` | Ch 7 | Get/List/Create/Update/Delete/Replace, `405` vs `403` vs `404`, zero side effects, read-your-writes, imperative Delete vs. RFC 9110. |
| `07-partial-updates-and-retrievals.md` | Ch 8 | `FieldMask` on GET/PATCH, repeated query transport, escaping rules, no array-index addressing, dynamic map key deletion. |
| `08-custom-methods.md` | Ch 9 | State transitions & side effects, `POST` + `:` syntax, resource vs. collection targets, `-` wildcard, stateless vs. anchored methods. |
| `09-long-running-operations.md` | Ch 10 | `Operation<ResultT, MetadataT>`, top-level `/operations/*`, polling vs. `:wait`, `OperationError` in `200 OK`, cancel/pause, uniform `expireTime`. |
| `10-rerunnable-jobs.md` | Ch 11 | Config vs. run permissions, `Job` sync CRUD, parameterless `:run`, immutable read-only `Execution` snapshots. |
| `11-singleton-sub-resources.md` | Ch 12 | Splitting by size/security/volatility, Get/Update/`:reset` only, cascading parent lifecycle, banning root/nested singletons. |
| `12-cross-references.md` | Ch 13 | `*Id` static refs, `targetId`+`targetType` dynamic refs, tolerating dangling pointers vs. circular locks. |
| `13-association-resources.md` | Ch 14 | M:N with metadata, composite uniqueness (`409`), immutable FKs, alias lists, referential integrity (`412`). |
| `14-add-and-remove-custom-methods.md` | Ch 15 | M:N without metadata, ID-only `:add` (`409`) & `:remove` (`412`), bidirectional listing. |
| `15-polymorphism.md` | Ch 16 | Unified listing test, immutable `type` discriminator, superset vs. union, banning polymorphic methods. |
| `16-copy-and-move.md` | Ch 17 | `:copy`/`:move` ID parity, cascading children, Copy-on-Write blobs, inherited-metadata conflict rejection. |
| `17-batch-operations.md` | Ch 18 | BatchGet/BatchCreate/Update/Delete, 100% atomicity, order preservation, hoisted conflict rejection, hard caps. |
| `18-criteria-based-deletion.md` | Ch 19 | `:purge` safety guardrails, empty-filter typo hazard, inverted safe default (`force: false`), `purgeCount`/`purgeSample`. |
| `19-anonymous-writes.md` | Ch 20 | Unaddressable `:write`/`:batchWrite`, `entry` vs. `resource`, `void`/`202` (never LRO), eventual consistency. |
| `20-pagination.md` | Ch 21 | `maxPageSize`, encrypted opaque `pageToken`, empty `nextPageToken` termination, keyset vs. `OFFSET` ban, TTL, `:read`. |
| `21-filtering.md` | Ch 22 | String DSL (AIP-160/CEL) vs. JSON query, hermetic AST evaluation, banning `tags[0]`, strict `400` errors. |
| `22-importing-and-exporting.md` | Ch 23 | Direct storage transfer, `DataSource`/`InputConfig` decoupling, import vs. backup/restore, `importRequestId`, partial export files. |
| `23-versioning-and-compatibility.md` | Ch 24 | Compatibility spectrum, Perpetual Stability vs. Agile Instability vs. SemVer, `Deprecation`/`Sunset` headers. |
| `24-soft-deletion.md` | Ch 25 | Output-only `deleted` + `expireTime`, Get/List/`includeDeleted`, Delete returns resource + `412`, `:undelete`, `:expunge`. |
| `25-request-deduplication.md` | Ch 26 | Client `requestId`, banning body-hash derivation, full response cache, deliberate stale replay, SHA-256 `409`, sliding TTL. |
| `26-request-validation.md` | Ch 27 | `validateOnly: boolean` (default `false`), dry-run for mutations & paid queries, skipping non-validatable side effects. |
| `27-resource-revisions.md` | Ch 28 | Random 60-bit `revisionId`, implicit/explicit `:createRevision`, `GET id@revId`, append-only `:restoreRevision`, `:deleteRevision`. |
| `28-request-retrial.md` | Ch 29 | 3-tier retry eligibility, bounded exponential backoff + non-additive jitter, `Retry-After` integer seconds only. |
| `29-request-authentication.md` | Ch 30 | Origin/Integrity/Nonrepudiation, client-only private keys, `RFC 9421` + `RFC 9530`, key rotation, asymmetric vs. HMAC vs. OAuth2. |
| `30-error-contracts-and-http-semantics.md` | Cross-chapter | Complete HTTP status map across all 30 chapters, `OperationError`, `RFC 9457 Problem Details`, security error masking. |

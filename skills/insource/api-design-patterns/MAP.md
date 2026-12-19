# MAP — Task → File Routing for `/api-design-patterns`

> **Obligations first — read this section before touching any reference file.**
>
> 1. **This map routes; it never replaces content.** You MUST open and read every file your task touches **fully** before designing, implementing, or auditing. Never emit a rule, finding, or code citation from memory of this map alone.
> 2. **SKILL.md is mandatory for every invocation** — the T1–T4 taxonomy, the 20 red-line rules, and the operating modes govern everything below.
> 3. **Mode A (build a new API):** MUST read `references/book/00` (start-here) + every `book/` chapter your endpoint archetypes touch + the `modules/` files for your stack concerns + `references/synthesis/33` phase gates.
> 4. **Mode B (full audit):** MUST read `references/synthesis/32-pitfalls-catalog.md`, `references/synthesis/33-audit-gates-and-verification.md`, and `references/modules/41-owasp-api-security-and-authz.md` **in full**, plus every `book/`/`modules/` file that owns any `API-xxx` code you cite. An audit that skips the catalog or the OWASP module is invalid.
> 5. **Mode C (targeted hardening):** read the 1–2 routed files + the matching `examples/` file, then verify against the named hostile suite in `synthesis/33`.
> 6. **Citing `API-xxx` requires opening its row in `synthesis/32`** — the per-file tails are pointers, not definitions.
> 7. **Uncertain which file owns a concern?** Open `references/README.md` → `book/README.md` / `modules/README.md` before guessing.

---

## IF YOU WANT XYZ → CHECK ABC

### Starting a new API or unsure what applies
| You want... | Read |
|---|---|
| The pre-design checklist, endpoint archetypes, contract template, roadmap | `references/book/00-api-contract-and-archetypes.md` |
| Why APIs break (rigidity × visibility), pattern anatomy, RPC vs. resource-oriented | `references/book/01-foundations-and-pattern-anatomy.md` |
| Which patterns apply to which endpoint type | `references/book/00` §2 archetype matrix |

### Naming, structure, and wire types
| You want... | Read |
|---|---|
| Resource/method/field names, units, casing, plurals | `references/book/02-naming.md` |
| Resource layout, ERD, hierarchy vs. references, inline vs. reference | `references/book/03-resource-scope-and-hierarchy.md` |
| null vs. missing vs. zero, JSON number safety, NFC, enums, lists/maps | `references/book/04-data-types-defaults-and-serialization.md` |
| ID formats, checksums, tombstoning, UUIDv7 | `references/book/05-resource-identification.md` |

### Core CRUD and mutations
| You want... | Read |
|---|---|
| Get/List/Create/Update/Delete semantics, 405/403/404, side-effect ban | `references/book/06-standard-methods.md` |
| PATCH + FieldMask, partial retrieval, dynamic map key deletion | `references/book/07-partial-updates-and-retrievals.md` |
| Custom `:verb` methods, state transitions, side effects | `references/book/08-custom-methods.md` |

### Async and long-running work
| You want... | Read |
|---|---|
| LROs, `/operations/*`, `:wait`, OperationError, cancel/pause | `references/book/09-long-running-operations.md` |
| Rerunnable jobs, `:run`, immutable executions | `references/book/10-rerunnable-jobs.md` |

### Relationships between resources
| You want... | Read |
|---|---|
| Singleton sub-resources, `:reset` | `references/book/11-singleton-sub-resources.md` |
| Cross-references, dangling pointers, dynamic `targetType` | `references/book/12-cross-references.md` |
| Many-to-many with metadata, association resources | `references/book/13-association-resources.md` |
| Many-to-many without metadata, `:add`/`:remove` | `references/book/14-add-and-remove-custom-methods.md` |
| Polymorphic resources vs. banned polymorphic methods | `references/book/15-polymorphism.md` |

### Collections, bulk, and data movement
| You want... | Read |
|---|---|
| `:copy`/`:move`, Copy-on-Write, inherited-metadata conflicts | `references/book/16-copy-and-move.md` |
| Batch operations, atomicity, ordering, `-` wildcard | `references/book/17-batch-operations.md` |
| `:purge` safety, `force: false` preview, purgeCount/purgeSample | `references/book/18-criteria-based-deletion.md` |
| Anonymous `:write`/`:batchWrite` ingestion | `references/book/19-anonymous-writes.md` |
| Pagination, pageToken, OFFSET ban, keyset vs. snapshot | `references/book/20-pagination.md` |
| `filter:` string DSL, hermetic AST, strict 400s | `references/book/21-filtering.md` |
| `:import`/`:export`, DataSource/InputConfig, importRequestId | `references/book/22-importing-and-exporting.md` |

### Lifecycle safety, retries, auth, errors
| You want... | Read |
|---|---|
| Versioning strategies, compatibility, deprecation headers | `references/book/23-versioning-and-compatibility.md` |
| Soft delete, `deleted`/`expireTime`, `:undelete`/`:expunge` | `references/book/24-soft-deletion.md` |
| `requestId`/`Idempotency-Key`, dedup cache, SHA-256 fingerprint | `references/book/25-request-deduplication.md` |
| `validateOnly` dry-run, zero side effects | `references/book/26-request-validation.md` |
| Resource revisions, `id@revId`, restore/delete revision | `references/book/27-resource-revisions.md` |
| Retry eligibility tiers, backoff + jitter, Retry-After | `references/book/28-request-retrial.md` |
| Request signing, RFC 9421/9530, key rotation, nonrepudiation | `references/book/29-request-authentication.md` |
| HTTP status map, OperationError, RFC 9457 Problem Details | `references/book/30-error-contracts-and-http-semantics.md` |

### Implementation concerns (the code behind the contract)
| You want... | Read |
|---|---|
| Routes, version layout, glossary, config/env SSOT | `references/modules/34-routing-version-layout-and-config.md` |
| Internal types, DTO boundaries, nullability, mass assignment | `references/modules/35-domain-typing-and-dto-boundaries.md` |
| Persistence, DB constraints, seeding, test DB isolation | `references/modules/36-persistence-constraints-and-seeding.md` |
| Handlers, error hygiene, adapter seams, dead code | `references/modules/37-implementation-architecture-and-seams.md` |
| Dates, timezones, i18n, digit formatting | `references/modules/38-dates-timezones-and-localization.md` |
| ETag/If-Match, Cache-Control, webhooks, uploads, observability | `references/modules/39-http-caching-concurrency-webhooks-and-uploads.md` |
| Test coverage classes, contract tests, dependency hygiene | `references/modules/40-testing-integrity-and-dependency-hygiene.md` |
| BOLA/BFLA/BOPLA, OWASP API Top 10, rate limits, SSRF | `references/modules/41-owasp-api-security-and-authz.md` |

### Synthesis layers
| You want... | Read |
|---|---|
| Idiomatic code for TS / Python / Go / Rust / C# | `references/synthesis/31-stack-playbooks.md` |
| The `API-001`–`API-385` pitfall catalog (SSOT for all codes) | `references/synthesis/32-pitfalls-catalog.md` |
| Audit gates, 25-area checklist, 7-field findings, 12 CI gates, test matrix, hostile suites | `references/synthesis/33-audit-gates-and-verification.md` |

### Worked examples (BEFORE/AFTER)
| You want a concrete contrast for... | Read |
|---|---|
| Naming/units, hierarchy, numeric corruption, NFC | `examples/01` |
| IDs, standard methods, FieldMask map deletion | `examples/02` |
| Custom methods, LROs, jobs, singletons, polymorphism | `examples/03` |
| Batch, purge, pagination, filtering | `examples/04` |
| Soft delete, dedup, validation, revisions | `examples/05` |
| Retrial, RFC 9421 auth, golden audit finding | `examples/06` |
| Routes/config/persistence/handler architecture | `examples/07` |
| Dates/i18n, ETag caching, contract tests | `examples/08` |

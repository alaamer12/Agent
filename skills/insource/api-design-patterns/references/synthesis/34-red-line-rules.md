# Twenty Non-Negotiable Red-Line Rules (`T1` Universal Blockers)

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

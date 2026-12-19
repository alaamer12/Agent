# 32: Comprehensive API Design, Security & Implementation Pitfalls Catalog (`API-001` - `API-385`)

Quick-reference index of classified API wire-design, OWASP security, and implementation failure modes drawn from all 30 chapters of *API Design Patterns*, Google AIP.dev, Zalando/Microsoft guidelines, modern IETF RFCs, OWASP API Security Top 10 (2023), and real-world engineering inventories. Use these exact `API-xxx` codes in `/api-design-patterns` audit reports.

---

## Risk-Prioritized Prevention Order (Start Here When Hardening Any API)

| Priority | Category | Representative `API-xxx` Codes |
|---|---|---|
| **`P0` (Critical)** | BOLA / BFLA / BOPLA / Mass Assignment / Existence Leaks | `API-051`, `API-316`, `API-321`, `API-380`, `API-381`, `API-382`, `API-385` |
| **`P0` (Critical)** | Fake Persistence / Prod DB in Tests / Swallowed Errors | `API-320`, `API-324`, `API-326`, `API-334` |
| **`P1` (High)** | Missing/Null/Zero/Temporal Semantics, `PATCH`/`PUT`/Side Effects | `API-030`, `API-033`, `API-034`, `API-052`, `API-063`, `API-350`–`API-352` |
| **`P1` (High)** | Idempotency/Dedup, Breaking Compatibility, Pagination & Resource Limits | `API-004`, `API-170`, `API-190`, `API-191`, `API-221`, `API-240`–`API-246`, `API-364`, `API-383` |
| **`P1` (High)** | Missing Real-Engine Integration Tests & Unverified Library Claims | `API-324`, `API-370`, `API-371`, `API-374`, `API-375` |
| **`P2` (Medium)** | Hardcoded Routes/Defaults, Weak Types, Duplication/God-Handlers, Dep Hygiene | `API-303`–`API-308`, `API-310`–`API-315`, `API-336`–`API-342`, `API-376`–`API-377` |

---

## Part 1: Foundations & Patterns (Ch 1 - Ch 2)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-001` | `T2` | Ch 1 | Missing expressive method forces consumer workarounds (calling `Translate` in a loop to detect language). | Expose dedicated expressive RPC (`DetectLanguage`). |
| `API-002` | `T2` | Ch 1 | Mega-RPC `ExecuteAction()` hides complexity in giant untyped config objects. | Decompose into clear resource methods and scoped custom methods. |
| `API-003` | `T2` | Ch 1 | Common case penalized by mandatory advanced-case ceremony (`Detect -> ListModels -> Translate`). | Accept simple default (`targetLanguage`) alongside optional override (`modelId`). |
| `API-004` | `T1` | Ch 2 | Unbounded `List` endpoint ships without pagination in v1, causing silent truncation bugs if added later. | Ship `maxPageSize`, `pageToken`, `nextPageToken` on Day 1. |
| `API-005` | `T2` | Ch 1 | Inconsistent field names for identical concepts across sibling endpoints (`text` vs. `inputText`). | Standardize canonical field glossary across entire API. |
| `API-006` | `T2` | Ch 2 | Synchronous export returns raw download URL with no config, progress, or cancellation. | Return `Operation<ExportResponse, ExportMetadata>` with `OutputConfig` + `DataDestination`. |

## Part 2: Naming, Scope, Hierarchy & Data Types (Ch 3 - Ch 5)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-010` | `T2` | Ch 3 | Non-American English or mixed spellings (`colour`/`Libreria`) in wire identifiers. | Use American English for all wire names; localize docs only. |
| `API-011` | `T2` | Ch 3 | Indicative-mood RPC names (`isValid()`, `hasPermission()`) imply local checks and ambiguous return shapes. | Use imperative mood (`ValidateDocument`, `GetValidationErrors`). |
| `API-012` | `T2` | Ch 3 | Prepositions in resource/RPC names (`BookWithAuthor`, `ListBooksWithAuthors`) cause combinatorial explosion. | Use `FieldMask`, views, or filter parameters instead. |
| `API-013` | `T1` | Ch 3 | Unitless ambiguous numeric fields (`size`, `timeout`, `impulse`) cause silent unit-mismatch failures. | Suffix units (`sizeBytes`, `timeoutSeconds`) or use rich unit-typed structs. |
| `API-014` | `T2` | Ch 3 | Ceiling/estimate fields omit qualifiers (`pageSize`, `totalCount`), misleading callers into early stop or exactness assumptions. | Name truthfully (`maxPageSize`, `resultCountEstimate`). |
| `API-015` | `T2` | Ch 3 | Cross-language reserved keywords (`from`, `class`, `default`, `type`) used as wire field names. | Use richer domain nouns (`sender`/`recipient`, `payer`/`payee`). |
| `API-016` | `T4` | Ch 3 | Mixed casing within the same schema tier (`user_settings` message next to `UserProfile`). | Lock one casing per tier in `API-CONTRACT.md` and enforce via CI linter. |
| `API-017` | `T2` | Ch 3 | Primitive obsession encodes structured measurements in formatted strings (`"1024x768"`). | Use typed nested objects (`Dimensions { lengthPixels, widthPixels }`). |
| `API-018` | `T2` | Ch 3 | Naive `singular + "s"` pluralization (`/persons`, `/foots`, `/octopuss`) or collapsing calendar recurrence into seconds. | Use proper American English plurals and explicit calendar units. |
| `API-020` | `T2` | Ch 4 | Deep hierarchy > 3 levels (`univ/school/course/semester/doc`) without cascading ownership need. | Flatten non-ownership tiers into references/filterable fields. |
| `API-021` | `T1` | Ch 4 | Mutable association modeled as parent-child hierarchy (`shelves/1/books/1`), breaking ID permanence on moves. | Model as top-level `books/*` with mutable `shelfId` reference. |
| `API-022` | `T2` | Ch 4 | "Resources for everything" turns tiny 1:1 non-independent value objects (`BoundingBox`) into full CRUD resources. | Keep as inline data types unless independently manipulated. |
| `API-023` | `T2` | Ch 4 | "In-line everything" embeds shared mutable entities (`Author` in `Book`), causing stale copies and update ambiguity. | Reference shared entities via `*Id` pointers. |
| `API-024` | `T2` | Ch 4 | Accidental high-fanout relationship added "just in case" without primary product need. | Include only purposeful relationships essential to core workflows. |
| `API-030` | `T1` | Ch 5 | Undefined distinction between `value`, `zero-value`, `null`, and `missing` across JSON/Protobuf/clients. | Specify 4-state semantics explicitly per endpoint in API Contract. |
| `API-031` | `T2` | Ch 5 | Negative boolean field names (`disallowChatbots`) create double-negative cognitive load or lock defaults into names. | Use positive names (`allowChatbots`) with explicit optional presence. |
| `API-032` | `T1` | Ch 5 | Numeric type used for non-arithmetic values (IDs, zip codes, phone numbers). | Always represent non-arithmetic tokens as `string`. |
| `API-033` | `T1` | Ch 5 | Raw JSON numbers used for >53-bit integers or currency/exact decimals, corrupting JS/IEEE-754 clients. | Serialize >53-bit ints and exact decimals as JSON strings. |
| `API-034` | `T1` | Ch 5 | Server silently truncates over-length strings/lists or parses trailing junk (`"10sec"` -> `10`). | Reject out-of-bounds or malformed input with `400 Bad Request`. |
| `API-035` | `T1` | Ch 5 | Missing UTF-8 NFC normalization enforcement on IDs and map keys allows byte-divergent duplicates (`è`). | Reject non-NFC UTF-8 strings on ingress (`400`). |
| `API-036` | `T3` | Ch 5 | Closed numeric wire enums (`eyeColor: 2`) obfuscate logs and break older clients when new values are added. | Use self-describing server-validated strings for open sets; closed enums only when truly immutable. |
| `API-037` | `T1` | Ch 5 | Unbounded list or map field (no max item count, no key/value length caps). | Enforce item count + key/value caps, or promote unbounded lists to subcollections. |
| `API-038` | `T1` | Ch 5 | List items modified by index or via dual entry points (inline array + separate row endpoint). | Treat lists as atomic values replaced in full; use Map or Subcollection for item edits. |
| `API-039` | `T2` | Ch 5 | Heterogeneous array mixes numbers and strings ambiguously. | Keep every list strictly homogeneous. |

## Part 3: Identification, Standard/Custom Methods, LROs & Jobs (Ch 6 - Ch 11)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-040` | `T1` | Ch 6 | Sequential auto-increment integer IDs exposed publicly, enabling enumeration attacks and leaking volume. | Use CSPRNG Crockford Base32 (+ Mod-37 checksum) or UUIDv7. |
| `API-041` | `T1` | Ch 6 | Deleted resource IDs are reused for newly created resources, corrupting historical references. | Guarantee single-use forever via high entropy + tombstoning/soft delete. |
| `API-042` | `T1` | Ch 6 | Hierarchical ID changes over resource lifetime because parent was not immutable owner. | Reserve hierarchical IDs strictly for immutable ownership. |
| `API-043` | `T2` | Ch 6 | ID checksum character stored inside database primary key column. | Compute/validate checksum at API boundary only; store raw ID bytes/int64. |
| `API-044` | `T2` | Ch 6 | User-chosen IDs allowed without justification, leaking PII in logs and risking predictable IDs. | Default strictly to server-generated IDs. |
| `API-045` | `T1` | Ch 6 | Resource local ID contains `/` or non-ASCII characters breaking URI routing/encoding. | Restrict local IDs to ASCII Crockford Base32 (or URL-safe UUID). |
| `API-050` | `T1` | Ch 7 | Unsupported standard method returns `404 Not Found` instead of `405 Method Not Allowed`. | Register route dispatch returning `405` + `Allow` header. |
| `API-051` | `T1` | Ch 7 | Unauthorized single-ID lookup returns `403` if exists vs. `404` if absent, leaking resource existence. | Return uniform `404` (or collection-level `403`) to unauthorized callers. |
| `API-052` | `T1` | Ch 7 | Standard CRUD method triggers external side effects (sending SMTP email, charging card, firing workflow). | Keep CRUD pure; move side effects to Custom Method (`:send`). |
| `API-053` | `T1` | Ch 7 | Standard `Create` is eventually consistent, causing immediate `Get` to fail with `404`. | Guarantee `read-your-writes`, OR use Custom Method (`:import`/`:write`) or LRO. |
| `API-054` | `T2` | Ch 7 | Standard `Update` only offers full-replacement `PUT`, causing lost concurrent updates and clobbering new fields. | Provide `PATCH` with `FieldMask` for standard updates. |
| `API-055` | `T2` | Ch 7/RFC 9110 | `GET` mutates state (violating RFC 9110 safety), OR repeat `DELETE` contract undocumented/inconsistent (`404` imperative clarity vs. RFC 9110 idempotent server effect). | Enforce safe `GET`, return `404` on nonexistent `DELETE` while documenting RFC 9110 effect idempotence, and use Ch 26 dedup for replayable status. |
| `API-056` | `T2` | Ch 7 | High-scale `List` computes exact `totalCount` or arbitrary global `sort` across sharded backends. | Omit exact count/global sort; use `resultCountEstimate` if count is mandatory. |
| `API-060` | `T2` | Ch 8 | `PATCH` wraps `{ resource, fieldMask }` in JSON body instead of passing resource directly as body. | Send resource as `PATCH` body and `fieldMask` in repeated query params. |
| `API-061` | `T1` | Ch 8 | `FieldMask` or `PATCH` permits addressing array items by index (`items[0]`). | Ban index addressing; use Map or Subcollection for per-item edits. |
| `API-062` | `T1` | Ch 8 | `PATCH` accepts `items.*.field` wildcard mutation on arrays instead of full replacement. | Allow `items.*.field` on `GET` partial retrieval ONLY; replace arrays in full on `PATCH`. |
| `API-063` | `T1` | Ch 8 | Server `.get()` conflates missing key with explicit `null`, failing to remove dynamic map keys. | Check explicit key presence (`hasOwnProperty` / `model_fields_set`) to delete keys. |
| `API-064` | `T2` | Ch 8 | Partial retrieval (`GET ?fieldMask=...`) enabled on only 1 resource instead of universally. | Support partial retrieval across ALL resources if enabled on any. |
| `API-065` | `T2` | Ch 8 | Comma-separated `fieldMask=a,b` or missing backtick escaping breaks map keys with dots/commas. | Use repeated `?fieldMask=...` params + Ch 8 backtick escaping rules. |
| `API-066` | `T2` | Ch 8 | Expensive/large field excluded from default `GET` without documentation or `*` opt-in. | Document excluded-by-default fields and honor `fieldMask=*`. |
| `API-070` | `T1` | Ch 9 | State transition with side effects triggered by patching `state` field. | Keep `state` output-only; expose `POST /{id}:<action>`. |
| `API-071` | `T2` | Ch 9 | Custom method uses `/` (`/rockets/1/launch`) instead of `:` (`/rockets/1:launch`), colliding with sub-resources. | Always separate custom action verb with `:`. |
| `API-072` | `T1` | Ch 9 | Custom method bound to `HTTP PATCH`. | Use `POST` (or `GET` if strictly safe/idempotent; `DELETE` only for explicit delete variants). |
| `API-073` | `T2` | Ch 9 | Multi-item collection action attached to parent (`users/1:exportEmails`) instead of collection. | Target the collection (`users/1/emails:export`). |
| `API-074` | `T2` | Ch 9 | Custom methods proliferate as duct tape for a broken resource model or parameterized CRUD (`CreateRocketForMars`). | Fix resource layout and use standard methods + request fields. |
| `API-075` | `T2` | Ch 9 | Stateless custom method left unanchored when billing/IAM/model customization will be needed. | Anchor to parent container (`projects/*`) or domain model resource early. |
| `API-080` | `T2` | Ch 10 | Slow (>2s) operation blocks synchronously over HTTP with no progress or cancel handle. | Return `Operation<ResultT, MetadataT>` (`202 Accepted`). |
| `API-081` | `T2` | Ch 10 | Operations scattered under nested paths (`chatRooms/1/operations/2`) preventing unified listing. | Centralize all LROs under top-level `/operations/*`. |
| `API-082` | `T1` | Ch 10 | Blocking wait implemented as `?wait=true` on `GetOperation`, polluting latency SLOs. | Expose dedicated `GET /operations/*:wait` endpoint. |
| `API-083` | `T1` | Ch 10 | `GetOperation` returns HTTP 5xx for background task failure, indistinguishable from `GetOperation` crash. | Return HTTP `200 OK` with `done: true` and `result: OperationError`. |
| `API-084` | `T1` | Ch 10 | `OperationError` omits machine-readable `code`/`details`, forcing clients to parse `message`. | Always provide stable `code` + structured `details`. |
| `API-085` | `T2` | Ch 10 | LRO expiration varies per operation type or starts from creation time instead of completion time. | Enforce one uniform completion-based `expireTime` across all LROs. |
| `API-086` | `T2` | Ch 10 | `paused` boolean placed on base `Operation` interface even for non-pausable LROs. | Put `paused: boolean` inside `MetadataT` only for pausable LRO types. |
| `API-090` | `T1` | Ch 11 | Rerunnable job `:run` accepts runtime config overrides, breaking Dev/Ops IAM separation. | Keep `Run<Job>Request` strictly `{ id: string }` only. |
| `API-091` | `T1` | Ch 11 | Job `Execution` sub-resource exposes `Create` or `Update`, permitting forged history. | Support `Get`, `List`, and optional `Delete` only (`405` on `Create`/`Update`). |
| `API-092` | `T2` | Ch 11 | `Execution` stores only mutable `jobId`, losing the config snapshot that produced the result. | Embed an immutable snapshot of the `Job` config inside `Execution`. |
| `API-093` | `T2` | Ch 11 | LRO TTL hacked to "forever" for one job type instead of persisting durable `Execution` resources. | Materialize child `/jobs/*/executions/*` resources for durable outputs. |
| `API-094` | `T2` | Ch 11 | Job CRUD methods unnecessarily return LROs instead of instant synchronous responses. | Keep Job config CRUD synchronous; return LRO only from `:run`. |

## Part 4: Resource Relationships & Polymorphism (Ch 12 - Ch 16)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-100` | `T1` | Ch 12 | Singleton sub-resource exposes `Create`, `Delete`, or `List`. | Support `Get`, `Update`, and `:reset` only (`405` on others). |
| `API-101` | `T1` | Ch 12 | Root-level global singleton (`/settings`) acts as a global write lock across all tenants. | Attach singletons under a parent resource (`orgs/*/settings`). |
| `API-102` | `T2` | Ch 12 | Singleton nested inside another singleton (`drivers/1/profile/location`). | Place singletons as siblings under the full parent resource. |
| `API-103` | `T2` | Ch 12 | `DELETE` repurposed to reset a singleton sub-resource instead of `POST :reset`. | Expose `POST /{id}:reset` returning default state. |
| `API-104` | `T2` | Ch 12 | Singleton uses plural segment (`/locations`) or `parent` request field instead of singular `id`. | Use singular path (`/location`) and `id` request parameter. |
| `API-105` | `T2` | Ch 12 | High-volatility or high-security attribute left inline on parent causing lock contention/IAM leaks. | Extract into a Singleton Sub-Resource. |
| `API-110` | `T2` | Ch 13 | Reference field omits `Id` suffix (`author: "authors/1"`) or embedded copy keeps `Id`. | Suffix pointers with `Id` (`authorId`); omit `Id` on embedded values. |
| `API-111` | `T2` | Ch 13 | Dynamic cross-reference stores `targetId` without `targetType`. | Pair `targetId` + `targetType` on dynamic references. |
| `API-112` | `T1` | Ch 13 | Strict `Restrict` referential integrity creates undeletable circular reference deadlocks. | Tolerate dangling pointers on general cross-references. |
| `API-113` | `T1` | Ch 13 | Standard `Delete` triggers unbounded cascading `SET NULL` write storm across millions of rows. | Decouple cross-references; let consumers handle `404` on dereference. |
| `API-114` | `T2` | Ch 13 | Mutable foreign resource embedded inline allows ambiguous nested mutations on `PATCH`. | Store `*Id` reference; compose reads via `BatchGet` or GraphQL/BFF. |
| `API-115` | `T1` | Ch 13 | Referential integrity guarantee quietly dropped in a minor version, crashing existing clients. | Never promise global integrity you cannot uphold, or treat removal as breaking major change. |
| `API-120` | `T2` | Ch 14 | Unbounded many-to-many array (`group.memberIds[]`) inlined on resource. | Model as Association Resource (Ch 14) or Add/Remove Custom Methods (Ch 15). |
| `API-121` | `T1` | Ch 14 | Duplicate association pair `(userId, groupId)` allowed instead of returning `409 Conflict`. | Enforce composite uniqueness returning `409 Conflict`. |
| `API-122` | `T1` | Ch 14 | `UpdateMembership` allows mutating `userId`/`groupId` foreign keys in place. | Treat association FK fields as immutable/output-only; delete + recreate to change ends. |
| `API-123` | `T1` | Ch 14 | Deleting an entity triggers unbounded `Cascade` or `Set Null` avalanche across association links. | Use `Restrict (412)` or `Do Nothing` (dangling pointer). |
| `API-124` | `T2` | Ch 14 | Alias list method reverses owner/target order (`ListGroupUsers` vs. `ListUserGroups`). | Follow `List<SingularOwner><PluralTarget>`. |
| `API-130` | `T1` | Ch 15 | `:add` custom method accepts full resource object instead of ID string, implying upsert/mutation. | Accept associated resource ID string ONLY (`userId: string`). |
| `API-131` | `T2` | Ch 15 | Duplicate `:add` silently returns `200` instead of `409 Conflict`. | Return `409 Conflict` for imperative consistency. |
| `API-132` | `T2` | Ch 15 | `:remove` of non-member returns `200` or ambiguous `404` instead of `412 Precondition Failed`. | Return `412` when both resources exist but link is absent (`404` if resource missing). |
| `API-133` | `T2` | Ch 15 | Add/Remove pattern chosen despite relationship needing metadata (role, quantity, timestamp). | Use Association Resource (Ch 14). |
| `API-134` | `T2` | Ch 15 | Symmetric duplicate `:add`/`:remove` methods exposed on both sides of relationship. | Designate one managing resource (or switch to Ch 14 for symmetric peers). |
| `API-140` | `T1` | Ch 16 | Polymorphic method (`DELETE /*/*`, `UpdateResource`) operates across independent resource types. | Always define per-resource methods so lifecycles evolve independently. |
| `API-141` | `T1` | Ch 16 | Polymorphic `type` field can be mutated in place via `PATCH`, breaking referencing assumptions. | Make `type` immutable after creation. |
| `API-142` | `T2` | Ch 16 | Polymorphic `type` discriminator uses numeric enum instead of string. | Use validated string discriminator. |
| `API-143` | `T2` | Ch 16 | Divergent concepts (`ChatRoom` + `Broadcast`) jammed into one polymorphic resource. | Split into independent resources when access patterns/lifecycles diverge. |
| `API-144` | `T1` | Ch 16 | Polymorphic creation skips subtype-specific validation on required fields (or crashes on irrelevant extra fields). | Strictly validate required fields for `type`; silently discard irrelevant subtype fields. |

## Part 5: Collective Operations (Ch 17 - Ch 23)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-150` | `T1` | Ch 17 | `:copy` accepts `destinationId` even though `Create` bans user-chosen IDs (loophole!). | Mirror `Create`'s ID policy strictly on `:copy`. |
| `API-151` | `T1` | Ch 17 | `:copy` silently generates fallback ID on `destinationId` collision instead of `409 Conflict`. | Abort with `409 Conflict`. |
| `API-152` | `T1` | Ch 17 | `:copy`/`:move` silently truncates or creates invalid zombie resources violating destination inherited metadata. | Reject and abort the entire operation with full violation details. |
| `API-153` | `T1` | Ch 17 | `:copy`/`:move` leaves child resources orphaned under old parent. | Recursively include child resources (and update internal refs on `:move`). |
| `API-154` | `T1` | Ch 17 | `:copy` shares mutable external blob by reference so editing copy mutates original. | Use Copy-on-Write (CoW) or deep copy by value. |
| `API-155` | `T1` | Ch 17 | `:copy`/`:move` uses global write lock creating trivial DoS attack vector. | Use DB transactions/snapshots, or avoid `:copy`/`:move` if unsupported. |
| `API-156` | `T2` | Ch 17 | `:move` exposed on top-level resource with server-only IDs (no parent, no rename -> meaningless). | Omit `:move` completely. |
| `API-160` | `T1` | Ch 18 | Batch method returns partial-success arrays instead of 100% atomic all-or-nothing. | Enforce atomic rollback on any item failure (even 1 of 10,000). |
| `API-161` | `T1` | Ch 18 | Batch response returns resources out of input order, breaking `BatchCreate` ID correlation. | Preserve exact 1-to-1 input order in `response.resources[]`. |
| `API-162` | `T1` | Ch 18 | Batch silently overrides conflicting hoisted `parent` or `fieldMask` instead of `400`. | Reject any hoisted vs. item-level conflict with `400 Bad Request`. |
| `API-163` | `T2` | Ch 18 | Batch targets parent resource (`/chatRooms/*:batchUpdateMessages`) instead of collection. | Target the collection (`/chatRooms/*/messages:batchUpdate`). |
| `API-164` | `T2` | Ch 18 | `BatchDelete` / `BatchUpdate` use `HTTP DELETE` / `PATCH` instead of `POST`. | Use `GET` for `BatchGet`; `POST` for `BatchCreate`/`Update`/`Delete`. |
| `API-165` | `T1` | Ch 18 | Batch endpoint has no hard upper item limit, or erroneously adds pagination. | Enforce documented hard batch cap (e.g., 100-1,000); never paginate batches. |
| `API-166` | `T2` | Ch 18 | Cross-parent `-` wildcard enabled on parent-sharded storage without distributed txn capability. | Restrict to single parent unless cross-shard atomicity is guaranteed forever. |
| `API-170` | `T1` | Ch 19 | Criteria-based `:purge` deletes immediately by default instead of preview-only (`force: false`). | Default `force` to `false`; return `purgeCount` + `purgeSample` preview. |
| `API-171` | `T1` | Ch 19 | `:purge` preview omits `purgeSample` IDs or systematically underestimates `purgeCount`. | Return ~100 sample IDs and never underestimate `purgeCount`. |
| `API-172` | `T1` | Ch 19 | `:purge` accepts loose filter parsing or blank filter silently wiping everything on typos (`fliter`). | Enforce strict Ch 22 filter errors and reject blank filter (or require explicit `*`). |
| `API-173` | `T2` | Ch 19 | `:purge` exposed unnecessarily where `BatchDelete` or retention TTL suffices. | Omit `:purge` unless strictly essential. |
| `API-180` | `T2` | Ch 20 | High-volume telemetry/logs forced into standard `Create` with unused resource IDs. | Use custom `:write` / `:batchWrite` accepting anonymous `entry` items. |
| `API-181` | `T1` | Ch 20 | Anonymous `:write` returns an LRO `Operation`, causing storage/compute explosion. | Return `void` (`202 Accepted`) + support `requestId` for dedup. |
| `API-182` | `T2` | Ch 20 | `:write` names payload field `resource` instead of `entry`. | Use `entry` to signal unaddressable semantics. |
| `API-183` | `T2` | Ch 20 | `:write` targets parent instead of entry collection. | Target `/{parent}/statEntries:write`. |
| `API-184` | `T2` | Ch 20 | Individually-addressable business entity misclassified as anonymous `:write`. | Use standard `Create` whenever individual lookup/edit/delete is needed. |
| `API-190` | `T1` | Ch 21 | `List` endpoint returns unbounded collection without pagination. | Implement `maxPageSize`, `pageToken`, `nextPageToken` from v1. |
| `API-191` | `T1` | Ch 21 | API exposes `offset`/`limit` or numeric `page` pagination, leaking SQL internals and duplicating rows. | Use opaque cursor `pageToken` backed by keyset/snapshot internally. |
| `API-192` | `T1` | Ch 21 | `pageToken` is plaintext or unencrypted Base64 exposing internal cursor structure. | Encrypt cursor payload (AES-GCM) before Base64URL encoding. |
| `API-193` | `T1` | Ch 21 | Client/docs terminate paging on `results.length < maxPageSize` or empty `results: []`. | Terminate ONLY when `nextPageToken` is empty/null. |
| `API-194` | `T1` | Ch 21 | Negative `maxPageSize` accepted instead of `400 Bad Request`. | Reject `< 0` with `400`; cap oversized values cleanly. |
| `API-195` | `T2` | Ch 21 | `pageToken` lifetime undocumented or varies arbitrarily across collections. | Document one short uniform TTL (e.g., 60 minutes). |
| `API-196` | `T1` | Ch 21 | Intra-resource `:read` returns corrupted stitched chunks when resource mutates mid-stream. | Enforce strong consistency on `:read` and abort (`409`/`412`) on concurrent mutation. |
| `API-200` | `T2` | Ch 22 | Structured JSON filter object (`{ $or: [...] }`) forces client SDK upgrades on new operators. | Use `filter: string` parsed server-side (AIP-160 / CEL). |
| `API-201` | `T1` | Ch 22 | Raw `filter` string interpolated into SQL/NoSQL query (injection vulnerability). | Parse into strict allowlisted AST and emit parameterized queries. |
| `API-202` | `T1` | Ch 22 | Filter silently returns empty list on unknown field typo (`ttile`) or type mismatch (`userCount="abc"`). | Surface strict `400 Bad Request` with exact offset and reason immediately. |
| `API-203` | `T1` | Ch 22 | Filter allows array-index addressing (`tags[0] = "new"`). | Support membership check (`tags: "new"`) only. |
| `API-204` | `T1` | Ch 22 | Filter triggers external service calls or unbounded cross-resource joins. | Keep filter evaluation strictly hermetic to one resource. |
| `API-205` | `T2` | Ch 22 | Ad-hoc wildcard characters (`title = "*(new)"`) added without escaping instead of custom functions. | Expose explicit documented functions (`endsWith(title, "(new)")`). |
| `API-210` | `T2` | Ch 23 | `:import`/`:export` executes synchronously instead of returning an LRO. | Return `Operation<Response, Metadata>`. |
| `API-211` | `T2` | Ch 23 | Storage transport and byte transformation options collapsed into one flat config interface. | Separate polymorphic `DataSource`/`DataDestination` from `InputConfig`/`OutputConfig`. |
| `API-212` | `T2` | Ch 23 | `:import` exposes a `filter` parameter, wasting download/parse work and failing on derived fields. | Support `filter` on `:export` ONLY; ban on `:import`. |
| `API-213` | `T2` | Ch 23 | `:export` buries `filter` inside `OutputConfig` instead of request root. | Place `filter` sibling to `outputConfig`. |
| `API-214` | `T1` | Ch 23 | `:import` honors client `id` when server-only IDs apply, OR lacks `importRequestId` retry dedup. | Ignore `id` on import; deduplicate retries via per-record `importRequestId`. |
| `API-215` | `T2` | Ch 23 | `:export` tries to delete partial files from customer storage on failure. | Leave partial export artifacts untouched; deny delete permission on customer buckets. |
| `API-216` | `T2` | Ch 23 | Import/Export conflated with consistent multi-resource Backup/Restore. | Scope Import/Export to single leaf resource type; document smear semantics honestly. |

## Part 6: Safety, Versioning, Retrial, Auth & Errors (Ch 24 - Ch 30)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-220` | `T2` | Ch 24 | Public API ships with zero versioning strategy or deprecation timeline. | Lock Perpetual Stability, Agile Instability, or SemVer + compatibility policy in v1. |
| `API-221` | `T1` | Ch 24 | Breaking rename, removal, or `200->400` tightening shipped in-place without major version. | Isolate breaking changes in new major version with deprecation period. |
| `API-222` | `T1` | Ch 24 | Field default value or response ordering changed silently in-place. | Treat default/semantic shifts as breaking per compatibility policy. |
| `API-223` | `T2` | Ch 24 | 10x+ latency regression or ML model swap shipped silently without opt-in pinning. | Version ML models explicitly; guard latency SLOs as compatibility contracts. |
| `API-224` | `T2` | Ch 24 | Deprecated version shut down without advance notice or `Deprecation`/`Sunset` headers. | Emit `RFC 9745 Deprecation` + `RFC 8594 Sunset` headers ahead of removal. |
| `API-225` | `T2` | Ch 24 | No automated CI breaking-change diff (`oasdiff` / `buf breaking`). | Gate every PR with automated contract compatibility diffing. |
| `API-230` | `T1` | Ch 25 | `deleted` flag writable directly via `PATCH` instead of output-only. | Ignore `deleted` on `Create`/`Update`; mutate only via `DELETE` / `:undelete`. |
| `API-231` | `T2` | Ch 25 | Overloading `state="deleted"` loses prior state (`active` vs. `suspended`) on `:undelete`. | Keep orthogonal `deleted: boolean` alongside `state`. |
| `API-232` | `T2` | Ch 25 | `Get` returns `404` on soft-deleted resource instead of returning resource with `deleted: true`. | Return `200 OK` with resource on direct `Get`. |
| `API-233` | `T1` | Ch 25 | `List` exposes soft-deleted resources by default or omits `includeDeleted` flag. | Hide soft-deleted by default; add orthogonal `includeDeleted?: boolean`. |
| `API-234` | `T2` | Ch 25 | Repeat soft-delete or `:undelete` of active resource returns `200` instead of `412`. | Return `412 Precondition Failed` for imperative state mismatch. |
| `API-235` | `T1` | Ch 25 | Permanent delete exposed via `DELETE ?expunge=true` instead of dedicated `POST :expunge`. | Separate `:expunge` method for clear intent and clean IAM separation. |
| `API-236` | `T2` | Ch 25 | `:expunge` rejects active resources, forcing pointless two-step delete. | Allow `:expunge` directly on both active and soft-deleted resources. |
| `API-237` | `T1` | Ch 25 | `expireTime` not cleared to `null` upon `:undelete`, causing restored data to vanish on schedule! | Always reset `expireTime = null` atomically on `:undelete`. |
| `API-240` | `T1` | Ch 26 | Non-idempotent mutating endpoint lacks `requestId` / `Idempotency-Key` deduplication. | Add client-generated `requestId` / `Idempotency-Key` support. |
| `API-241` | `T1` | Ch 26 | Server derives dedup ID by hashing request body instead of explicit client ID. | Require explicit client `requestId`; never implicitly deduplicate by body hash. |
| `API-242` | `T1` | Ch 26 | Dedup cache returns cached response without checking SHA-256 request payload fingerprint + caller scope. | Verify `(caller, endpoint, requestId)` + SHA-256 hash; return `409` on mismatch! |
| `API-243` | `T2` | Ch 26 | Weak/malformed `requestId` (`"1"`, `"abc"`) accepted instead of `400`. | Enforce Ch 6 entropy/format validation on `requestId`. |
| `API-244` | `T2` | Ch 26 | Dedup cache refreshes cached response from live DB instead of returning original response. | Return the original cached response unchanged (deliberately stale). |
| `API-245` | `T1` | Ch 26 | Concurrent identical in-flight requests race and execute twice. | Acquire atomic lock/pending record and return `409` while first call is in-flight. |
| `API-246` | `T1` | Ch 26 | Critical mutation dedup fails open silently if external cache drops. | Fail closed (`503`) or store idempotency record in same ACID DB transaction. |
| `API-250` | `T1` | Ch 27 | `validateOnly: true` mutates DB, charges billing, or sends emails/webhooks. | Guarantee 100% zero side effects; skip non-validatable external mutations. |
| `API-251` | `T2` | Ch 27 | `validateOnly` duplicates validation logic into a separate drifting branch. | Share one validation pipeline between dry-run and live execution. |
| `API-252` | `T1` | Ch 27 | `validateOnly: true` writes into `requestId` dedup cache, poisoning subsequent live call. | Never write or consume dedup keys during `validateOnly: true`. |
| `API-253` | `T2` | Ch 27 | Standard method defaults `validateOnly` to `true`. | Default `validateOnly` to `false` (only `Purge` inverts via `force: false`). |
| `API-254` | `T2` | Ch 27 | Destructive or expensive query API provides no `validateOnly` preview. | Add `validateOnly?: boolean` for zero-cost preflight checks. |
| `API-260` | `T2` | Ch 28 | Revision IDs use sequential numbers (`1,2,3`) or timestamps instead of random IDs. | Use random 60-bit Crockford Base32 + checksum; order via `revisionCreateTime`. |
| `API-261` | `T1` | Ch 28 | Standard `DELETE /{id}` overloaded to delete single revisions (`id@rev`), risking full resource wipe. | Require dedicated `DELETE /{id}@rev:deleteRevision`. |
| `API-262` | `T1` | Ch 28 | `:deleteRevision` allows deleting the current active revision. | Return `412 Precondition Failed` on current revision. |
| `API-263` | `T1` | Ch 28 | `:restoreRevision` rewrites old revision timestamp instead of creating a new revision copy. | Append a brand-new revision with fresh `revisionId` and timestamp. |
| `API-264` | `T2` | Ch 28 | `GET id@revId` strips `@revId` from returned `resource.id`, violating `res.id == req.id`. | Echo requested `id@revId` verbatim in `resource.id`. |
| `API-265` | `T1` | Ch 28 | Individual revisions are soft-deleted instead of hard-deleted, leaving scrubbed PII alive. | Always hard-delete revisions on `:deleteRevision`. |
| `API-266` | `T1` | Ch 28 | Newly created revisable resource leaves `revisionId` null/blank. | Populate `revisionId` + `revisionCreateTime` immediately on `Create`. |
| `API-270` | `T1` | Ch 29 | Client/SDK retries non-idempotent mutation on `500`/`502`/`504` without `requestId`. | Only auto-retry `500/502/504` on idempotent or dedup-protected calls. |
| `API-271` | `T1` | Ch 29 | Client auto-retries permanent `400`/`403`/`404`/`405`/`412` errors. | Limit retries strictly to `408/421/425/429/503` (+ conditional `500/502/504`). |
| `API-272` | `T1` | Ch 29 | Retry loop lacks `maxRetries` or `maxDelayMs` cap. | Always enforce finite retry count and ceiling delay. |
| `API-273` | `T2` | Ch 29 | Exponential backoff omits random non-additive jitter, causing stampeding herds. | Add per-attempt non-additive jitter (or Full Jitter). |
| `API-274` | `T1` | Ch 29 | Server sends `Retry-After` as HTTP-Date timestamp vulnerable to client clock skew. | Always send `Retry-After` as integer seconds. |
| `API-275` | `T2` | Ch 29 | `429` or scheduled `503` omits `Retry-After` header. | Emit `Retry-After: <seconds>` whenever reset time is known. |
| `API-280` | `T1` | Ch 30 | Server generates or retains user private signing key, destroying nonrepudiation. | Generate private keys strictly on client; register public key only. |
| `API-281` | `T1` | Ch 30 | Request signature covers only body and omits method, path, host, or timestamp. | Sign canonical fingerprint (`@method`, `@path`, `@authority`, `created`/`date`, `content-digest`). |
| `API-282` | `T1` | Ch 30 | Signed auth skips timestamp freshness window or nonce check, permitting replay attacks. | Reject stale timestamps (>5m) and enforce nonce/dedup where needed. |
| `API-283` | `T1` | Ch 30 | Server trusts client-declared `algorithm` without allowlist or omits signing `@signature-params`. | Enforce strict algorithm allowlist (`ed25519`/`ecdsa-p256-sha256`) and `RFC 9421`. |
| `API-284` | `T1` | Ch 30 | Server hashes re-serialized JSON object instead of exact raw wire body bytes. | Compute `Content-Digest` strictly over raw HTTP request body bytes. |
| `API-285` | `T3` | Ch 30 | Symmetric HMAC/bearer token used where legal third-party nonrepudiation is required. | Use asymmetric digital signatures (`RFC 9421`) when third-party nonrepudiation is required. |
| `API-286` | `T2` | Ch 30 | Single `publicKey` field on `User` offers no zero-downtime key rotation. | Model `users/*/publicKeys/*` subcollection with `keyId` + expiration. |
| `API-290` | `T1` | Ch 10/30 | Sync endpoint returns HTTP `200 OK` wrapping an error payload. | Return proper 4xx/5xx HTTP status (reserve `200`+`OperationError` strictly for LRO `GetOperation`). |
| `API-291` | `T1` | Ch 10/30 | Errors lack stable machine `code`/`type`, forcing fragile regex over English messages. | Emit `RFC 9457 Problem Details` with stable `code`, `type`, and structured `errors[]`. |
| `API-292` | `T2` | Ch 30 | Proxy/framework returns HTML or raw stack traces on `405`/`429`/`500`. | Normalize all gateway/framework errors into `application/problem+json` without internals. |
| `API-293` | `T2` | Ch 30 | Validation errors omit field-level `errors[]` array. | Include per-field path, code, and offending token/offset. |

## Part 7: Implementation Engineering, Persistence, Dates/i18n, HTTP Ops, Testing & OWASP Security (Modules 34 - 41)

| Code | Tier | Source | Pitfall / Failure Mode | Fix |
|---|---|---|---|---|
| `API-300` | `T2` | Mod 34 | Terminology drift (`user`/`account`/`member` used interchangeably for the same entity). | Maintain canonical domain glossary; enforce one term per concept. |
| `API-301` | `T2` | Mod 34 | Inconsistent abbreviations across modules (`userID`, `userId`, `userIdentifier`). | Lock a shared abbreviation dictionary per layer. |
| `API-302` | `T2` | Mod 34 | Conflated domain verbs (`remove`, `delete`, `archive` used as synonyms). | Enforce strict Verb Semantics Matrix (`remove`=unlink, `archive`=inactive, `delete`=remove/soft-del, `expunge`=wipe). |
| `API-303` | `T2` | Mod 34 | Hardcoded route strings, duplicated route definitions, or constants drifting from OpenAPI/Proto contract SSOT. | Make OpenAPI/Proto the contract SSOT backed by centralized URL-encoding Route Builders. |
| `API-304` | `T2` | Mod 34 | Repeated `/api/v1` prefix or hardcoded version strings scattered across handlers. | Mount prefix/version once via framework route grouping. |
| `API-305` | `T3` | Mod 34 | Flat unversioned route directory lacking version boundaries, OR blindly assuming URL `/v1` equals folder layout. | Separate code version boundaries (`api/v1/`) from public versioning mechanism (Google URL vs. Zalando header/additive). |
| `API-306` | `T2` | Mod 34 | Shared constants (`DEFAULT_LOCALE = "en"`) duplicated across files or ignoring DB-driven settings. | Establish one canonical config/settings loader with single fallback default. |
| `API-307` | `T2` | Mod 34 | Only secrets in `.env` while operational environment values (`BASE_URL`, CORS, buckets) are hardcoded. | Move all environment-varying operational knobs into startup-validated env config. |
| `API-308` | `T1` | Mod 34 | Scattered `hostname === "localhost"` / `127.0.0.1` or inconsistent dev/prod detection across modules. | Centralize environment mode detection in one frozen startup config object. |
| `API-310` | `T2` | Mod 35 | Overly generic internal types (`status: string`) where a finite set of domain values applies. | Use narrow literal unions, branded types, or domain enums internally; validate wire strings at boundary. |
| `API-311` | `T2` | Mod 35 | Weak typing workarounds (`any`, unsafe `as` casts, `@ts-ignore`/`# type: ignore`) masking type errors. | Fix root type mismatch with boundary parser (`unknown` -> validated DTO). |
| `API-312` | `T2` | Mod 35 | Blanket nullable mapping on scraped/external/domain fields without verifying source constraints. | Inspect authoritative source schema; make mandatory fields non-nullable and fail loudly on upstream break. |
| `API-313` | `T2` | Mod 35 | Inconsistent field optionality (`email` required in one schema, optional in another for same op). | Derive schemas from one shared base entity validator; document intentional exceptions. |
| `API-314` | `T4` | Mod 35 | Oversized positional parameter lists (`createUser(a,b,c,d,e,f)`) or inconsistent parameter-object usage. | Use typed parameter objects/structs consistently once >3-4 parameters. |
| `API-315` | `T2` | Mod 35 | Different modules represent the same domain entity using incompatible ad-hoc shapes. | Standardize canonical internal domain models + explicit boundary mappers. |
| `API-316` | `T1` | Mod 35 | Mass-assignment vulnerability spreading raw `req.body` into DB/ORM `.create()` or `.update()`. | Always construct writes from an explicit allowlist of validated input DTO fields. |
| `API-320` | `T1` | Mod 36 | Fake persistence: upload or mutation returns success while saving only in RAM, session, `/tmp`, or stub. | Wire real durable database/object storage and prove persistence inside real storage in tests. |
| `API-321` | `T1` | Mod 36 | Raw database/ORM entity returned directly from API handler leaking secrets/internal columns. | Map every query result through an allowlisted Response DTO serializer. |
| `API-322` | `T1` | Mod 36 | API validation out of sync with DB constraints, or raw SQL `IntegrityError`/`DataError` leaking as HTTP `500`. | Align API rules with DB constraints and map SQLSTATE `23505`/`23503`/`22001` cleanly to `409`/`400`. |
| `API-323` | `T2` | Mod 36 | Conflicting default values defined independently in API code and DB schema. | Assign single clear ownership per default and align via shared constants/tests. |
| `API-324` | `T1` | Mod 36 | Tests connect to production DB, dev/prod share one DB, OR DB tests substitute an incompatible in-memory DB fake. | Strictly isolate environments, abort on non-test `DATABASE_URL`, and test against the real production DB engine. |
| `API-325` | `T2` | Mod 36 | Incomplete E2E seed data omitting roles/states/empty/large/disabled accounts, or missing `db:reset`. | Build deterministic scenario-complete seeds covering edge states + ship non-prod-guarded `db:reset`. |
| `API-326` | `T1` | Mod 36 | Test fixtures, `if (NODE_ENV === "test")` branches, or fake arrays embedded inside production handlers. | Keep all fixtures/mocks strictly under `tests/` and inject via interfaces/DI. |
| `API-330` | `T2` | Mod 37 | Generic `new Error("Something went wrong")` or invented ad-hoc error format bypassing existing error system. | Reuse and extend project's established `AppError` hierarchy and central error middleware. |
| `API-331` | `T2` | Mod 37 | Hardcoded duplicated error strings (`"Failed to refresh data"`) repeated across unrelated functions. | Centralize stable error codes and message catalogs. |
| `API-332` | `T2` | Mod 37 | Uninformative `"Invalid input"` validation error omitting field-specific failure details. | Return structured per-field `errors[]` (keeping login `401` combined for anti-enumeration). |
| `API-333` | `T1` | Mod 37 | Internal diagnostics or raw cryptic codes (like `XTF`) leaked into user-facing or admin UIs without audience separation. | Separate Developer logs, Admin operational context, and End-User localized copy. |
| `API-334` | `T1` | Mod 37 | Empty exception handler (`catch (err) {}` / `except: pass`) silently swallowing errors. | Handle, wrap/rethrow, log with context, or narrow-catch with documented reason. |
| `API-335` | `T2` | Mod 37 | Inconsistent error handling structures across sibling API modules. | Route all errors through one shared error mapping middleware. |
| `API-336` | `T2` | Mod 37 | Oversized god-handler mixing routing, validation, domain logic, DB access, and formatting. | Keep handlers thin (~15-30 lines) delegating to domain services and repositories. |
| `API-337` | `T2` | Mod 37 | Long nested `if/else` chains controlling API dispatch or polymorphic branches. | Replace with typed dispatch tables / strategy maps with exhaustiveness checks. |
| `API-338` | `T2` | Mod 37 | Same validation, calculation, or transformation logic duplicated across multiple endpoints. | Extract one shared reusable domain function/service (avoiding premature abstraction). |
| `API-339` | `T2` | Mod 37 | Missing testing seams force running an entire queue/pipeline to test one record. | Isolate single-record domain functions with injectable dependencies. |
| `API-340` | `T2` | Mod 37 | Reinventing established libraries, bypassing native framework features, OR marrying volatile third-party SDKs directly in business logic. | Adopt vetted libraries/framework primitives behind thin domain adapters/builders ("date, don't marry"). |
| `API-341` | `T2` | Mod 37 | Unused helper functions, dead exports, or installed-but-unused dependencies left in codebase. | Run dead-code/unused-dep checks (`knip`/`ruff`/`vulture`/`depcheck`) in CI. |
| `API-342` | `T4` | Mod 37 | Multi-thousand-line god-modules or inconsistent architecture across sibling features. | Enforce uniform vertical-slice/layered module conventions across features. |
| `API-350` | `T1` | Mod 38 | Naive timestamp without timezone/offset stored or emitted for absolute instants. | Use RFC 3339 UTC (`TIMESTAMPTZ`) for all absolute instants. |
| `API-351` | `T1` | Mod 38 | Civil calendar date (`birthDate`, `dueDate`) converted to UTC timestamp causing off-by-one-day bugs. | Store and transmit civil dates as ISO date-only `"YYYY-MM-DD"` (`SQL DATE`). |
| `API-352` | `T1` | Mod 38 | Future wall-clock scheduled event stored only as UTC or fixed offset without IANA timezone, breaking across DST changes. | Store `(localDateTime, ianaTimeZone)` (e.g., `"Africa/Cairo"`) as source of truth. |
| `API-353` | `T2` | Mod 38 | Hardcoded `locale = "en"` scattered across API and frontend instead of centralized locale config. | Centralize default locale + BCP-47 fallback chain (or DB-driven tenant locale). |
| `API-354` | `T2` | Mod 38 | Translated UI text embedded directly inside API business logic. | Emit language-neutral codes/params from business logic; localize at presentation/edge layer. |
| `API-355` | `T2` | Mod 38 | Mixed untranslated language leaks or random mixing of `123` and `١٢٣` digits in Arabic/localized UIs. | Enforce localization policy, CI missing-key checks, and one centralized digit-script formatter. |
| `API-356` | `T1` | Mod 38 | Non-ASCII localized digits (`١٢٣`) emitted inside JSON numeric/decimal/date wire fields. | Emit strictly ASCII `0-9` on the API wire; format digits only at display time. |
| `API-360` | `T2` | Mod 39 | Concurrent mutable resource lacks `ETag`/`If-Match` optimistic concurrency guard (`412`). | Emit strong `ETag` and enforce `If-Match` returning `412 Precondition Failed` on mismatch. |
| `API-361` | `T1` | Mod 39 | Authenticated/localized responses lack `Cache-Control: private` or proper `Vary` headers. | Set `Cache-Control: private, no-store` (or `must-revalidate`) + `Vary: Authorization, Accept-Language`. |
| `API-362` | `T1` | Mod 39 | Outbound webhooks lack cryptographic signatures, replay timestamps, backoff/DLQ, or SSRF IP blocking. | Sign `timestamp.rawBody`, enforce 5m replay window, block private/loopback/metadata IPs, add DLQ. |
| `API-363` | `T1` | Mod 39 | File uploads buffered unbounded in RAM, trust client MIME headers, or use client filenames as paths. | Stream or use presigned object-store uploads, verify magic bytes, generate Ch 6 storage keys. |
| `API-364` | `T1` | Mod 39 | Missing request body size limits (`413`), server timeouts, or wildcard CORS with credentials. | Enforce per-route body caps, read/write/handler timeouts, and explicit CORS origin allowlist. |
| `API-365` | `T2` | Mod 39 | Missing `traceparent`/`X-Request-Id`, unredacted secrets in logs, or `/healthz` querying DB. | Propagate trace IDs, centrally redact secrets/PII, keep `/healthz` pure process-alive and `/readyz` for deps. |
| `API-370` | `T2` | Mod 40 | Happy-path-only API tests omitting negative, boundary, authz, concurrency, failure, or E2E loading/empty/console-error states. | Cover all 6 mandatory test scenario classes + E2E browser console & state checks. |
| `API-371` | `T2` | Mod 40 | Tests assert HTTP status only without strict response/error schema validation. | Validate every test response against strict OpenAPI/Zod/Pydantic schema (`additionalProperties: false`). |
| `API-372` | `T2` | Mod 40 | Tests depend on shared mutable state, execution order, incompatible DB fakes, or heavy full-queue runs. | Isolate real-engine DB per test and inject focused unit seams. |
| `API-373` | `T2` | Mod 40 | Test code uses `any` or untyped mocks, hiding DTO/signature contract drift. | Enforce strict project typing standards inside test suites too. |
| `API-374` | `T1` | Mod 40 | Lint, typecheck, build, or spec checks skipped or silenced with unjustified `eslint-disable`/`@ts-ignore`/`# noqa`. | Run all quality checks automatically and fix root causes instead of suppressing warnings. |
| `API-375` | `T1` | Mod 40 | Unverified claims or stale remembered behavior of third-party libraries/frameworks. | Verify directly against installed source/types or official docs; save references in `docs/`. |
| `API-376` | `T2` | Mod 40 | Hand-typed guessed package versions bypassing package manager/lockfiles, ignored warnings, or monorepo drift. | Use package manager resolution, investigate peer/security warnings, and sync workspace versions. |
| `API-377` | `T2` | Mod 40 | Unused installed dependencies left in `package.json` / `pyproject.toml`. | Verify active usage and prune unused packages in CI. |
| `API-380` | `T1` | Mod 41 | **BOLA (OWASP API1):** Endpoint authenticates user but skips ownership/tenant authorization on target `resourceId` or indirect body/batch IDs. | Scope every repository lookup by `caller.tenantId`/`ownerId` (or RLS) and mask unauthorized single lookups with `404`. |
| `API-381` | `T1` | Mod 41 | **BFLA (OWASP API5):** Privileged/admin route or custom method lacks explicit function-level role/scope guard. | Default-deny route authorization; declare required role/scope per route and assert `403` for regular users. |
| `API-382` | `T1` | Mod 41 | **BOPLA (OWASP API3):** Missing role-based property-level read/write allowlists allowing unauthorized field reads or privilege escalation. | Enforce explicit role-scoped Input/Output DTO allowlists (`strict()` / `extra="forbid"`). |
| `API-383` | `T1` | Mod 41 | **OWASP API4:** Missing rate limits on login/password-reset/expensive compute ops, or unbounded query/batch/upload complexity. | Enforce tiered rate limits (`429` + `Retry-After` seconds), body/batch/page caps, and AST complexity ceilings. |
| `API-384` | `T1` | Mod 41 | **OWASP API9 / API10:** Undocumented shadow/beta endpoints left active in prod, or unvalidated/unbounded upstream API consumption. | Maintain OpenAPI inventory, sunset stale versions, and validate/timeout/bound all upstream third-party responses. |
| `API-385` | `T1` | Mod 41 | Endpoint treats UUID/Base32 unpredictability as a substitute for object-level authorization. | Always enforce explicit object-level AuthZ regardless of ID entropy. |

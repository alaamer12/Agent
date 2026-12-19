# 07: Partial Updates and Retrievals (Chapter 8)

## 1. First-Principles Motivation (The "Why")

Treating resources solely as atomic all-or-nothing blobs creates two production failures:

1. **Partial Retrieval (Bandwidth & Constrained Devices):** Large resources with hundreds of fields waste bandwidth, CPU, and memory -- magnified across `List` responses and fatal on memory-constrained IoT devices or metered networks.
2. **Partial Update (Concurrency & Forward-Schema Data Loss):**
   - **Lost Concurrent Updates:** User 1 fetches `ChatRoom`, edits `title`, calls `Replace`. Concurrently User 2 fetches `ChatRoom`, edits `description`, calls `Replace`. User 1's `title` edit is silently wiped out even though the fields never conflicted!
   - **Old-Client Clobbering (Version Drift):** Server adds a backward-compatible `description` field. New client populates `description`. An older client (whose DTO only knows `id` and `title`) fetches `ChatRoom`, updates `title`, and calls `Replace` -- **silently erasing `description` to `null`!**

---

## 2. Wire Transport & Exact `FieldMask` Grammar

A `FieldMask` is a `string[]` listing the exact field paths to retrieve (`GET`) or modify (`PATCH`).

### 2.1 Transport Rules (Why Query Parameters, Not Body or Headers)
- `GET` requests forbid HTTP bodies (proxies/servers strip them).
- `PATCH` request body MUST remain the **resource itself** -- wrapping `{ "chatRoom": {...}, "fieldMask": [...] }` breaks resource-oriented `PATCH` consistency.
- Query parameters beat HTTP headers for debuggability and browser accessibility.
- **Repeated Parameter Format:** Prefer repeated keys (`?fieldMask=title&fieldMask=description`) over comma-separated (`?fieldMask=a,b`) because commas collide with map keys containing commas and nested escaping! (Note framework quirks: Express/Flask/Spring accept repeated params; PHP uses `fieldMask[]`).

### 2.2 Five Formal Escaping Rules for Nested Interfaces & Dynamic Maps
1. Separate nested path segments with a dot (`.`).
2. Refer to all fields of a nested message (or root resource) with an asterisk (`*`).
3. Map keys MUST always be strings (Ch 5).
4. Any segment (field name or map key) that cannot be written as an unquoted identifier MUST be wrapped in **backticks** (`` ` ``) -- including numeric-looking keys, keys containing dots, spaces, or literal asterisks.
5. Escape a literal backtick inside a quoted key by **doubling it** (```` `` ````).

| Target Inside `ChatRoom` | Exact `FieldMask` Entry |
|---|---|
| Entire resource (including non-default fields) | `*` |
| `loggingConfig.maxSizeMb` | `loggingConfig.maxSizeMb` |
| All keys under `settings` map | `settings.*` |
| Map key `"1234"` under `settings` | ``settings.`1234` `` |
| Map key `` "`hello`" `` under `settings` | ``settings.```hello``` `` |
| Map key `"*"` under `settings` | ``settings.`*` `` |
| Map key `"test.value"` (literal dot) | ``settings.`test.value` `` |
| Nested map `settings.test.value` | `settings.test.value` |
| Map key `` "`hello.world`" `` (Ch 8 Exercise 5) | ``settings.```hello.world``` `` |

### 2.3 Repeated Fields (Arrays): Read-Only Wildcard, NEVER Index Addressing (`T1`)
- **Hard Ban on Index Addressing (`administrators[0]`):** Array indices are unstable identifiers (inserting/reordering shifts every index) and force the API to guarantee strict persistent ordering forever. If items need individual addressing, use a **Map** (local stable keys) or a **Subcollection** (global IDs).
- **Partial Retrieval Across Array Elements (`*` as for-each):** `GET /chatRooms/1?fieldMask=administrators.*.name` is **VALID** -- returns only `{ name }` for every item in `administrators`.
- **Partial Update Across Array Elements:** `PATCH /chatRooms/1?fieldMask=administrators.*.name` is **FORBIDDEN**! Without stable indices/ordering, the server cannot know which element index 0 or 1 refers to. **Always replace repeated fields atomically in full.**

---

## 3. Defaults, Implicit Masks & Dynamic Map Key Deletion

### 3.1 Defaults
- **`GET` Default:** All standard fields (except explicitly documented expensive/huge opt-in fields, which MUST be marked as excluded-by-default in docs). Passing `fieldMask=*` forces **every** field including excluded-by-default fields.
- **`PATCH` Default (Implicit Field Mask):** Defaulting `PATCH` to `*` would silently turn `PATCH` into `PUT`. Instead, when `fieldMask` is omitted on `PATCH`, **infer the field mask recursively** from all keys present in the JSON payload:

```typescript
function inferFieldMask(resource: Record<string, unknown>): string[] {
  const mask: string[] = [];
  for (const [key, value] of Object.entries(resource)) {
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      for (const child of inferFieldMask(value as Record<string, unknown>)) {
        mask.push(`${key}.${child}`);
      }
    } else if (value !== undefined) {
      mask.push(key); // Explicit `null` IS included in the inferred mask!
    }
  }
  return mask;
}
```

- **Crucial `null` vs. `missing` Distinction:**
  - `PATCH /chatRooms/1 { "description": null }` -> inferred mask `["description"]` -> sets `description` to explicit `null`.
  - `PATCH /chatRooms/1 { "title": "Hi" }` -> `description` is omitted -> untouched!

### 3.2 Deleting a Key From a Dynamic Map (`undefined` in JSON)
JSON has `value` and `null`, but NO `undefined`. How do you *remove* key `"test"` from `settings` (not set it to `null`) without replacing the entire map?

**Canonical Trick: Explicit `FieldMask` + Omitted Key in Body:**

```http
PATCH /chatRooms/1?fieldMask=settings.test HTTP/1.1
Content-Type: application/json

{}
```

- Because `settings.test` is named in `fieldMask` AND absent from the JSON body, the server deletes the key from `settings`!
- **Python Implementation Trap (Ch 8.3.6):** NEVER write `val = body.get("settings", {}).get("test")` -- that returns `None` for BOTH explicit `null` AND missing key, corrupting key-removal into `settings["test"] = None`! Check key membership explicitly (`"test" in body.get("settings", {})`).

### 3.3 Invalid / Unknown Fields in `FieldMask` (Forward Compatibility)
- **Do NOT throw `400`** when a `FieldMask` references a field that does not exist on the resource (e.g., a field removed or added across versions).
- Treat every structure as dynamic and resolve unknown fields as `undefined` (ignored on retrieval; treated as missing on update). *(Contrast sharply with Ch 22 Filtering, where unknown fields MUST throw `400`!)*

---

## 4. Formal Contract

```typescript
type FieldMask = string[];

abstract class ChatRoomApi {
  @get("/{id=chatRooms/*}")
  GetChatRoom(req: GetChatRoomRequest): ChatRoom;

  @patch("/{resource.id=chatRooms/*}")
  UpdateChatRoom(req: UpdateChatRoomRequest): ChatRoom;
}

interface GetChatRoomRequest {
  id: string;
  fieldMask?: FieldMask;
}

interface UpdateChatRoomRequest {
  resource: ChatRoom;
  fieldMask?: FieldMask;
}
```

---

## 5. Trade-Offs & Alternative Implementations

- **Universal Support Rule:** Partial updates (`PATCH`) are **mandatory** for mutable resources. Partial retrieval (`GET ?fieldMask=...`) is **optional** -- BUT if you enable partial retrieval on *even one* resource, you MUST support it **universally across all resources** in the API for predictability.
- **Not a Query Language:** Do not stretch `FieldMask` into SQL-like relational joins across resources. If consumers need cross-resource graph projections, use **GraphQL**.
- **JSON Patch (`RFC 6902`):** Array of sequential ops (`add`, `remove`, `replace`, `copy`, `test`). More powerful (supports atomic `test` assertions on indices and field-to-field copies), but far more verbose and complex for common updates.
- **JSON Merge Patch (`RFC 7396`):** Purely implicit merge where `null` means delete. Simpler, **but cannot distinguish "set key to `null`" from "remove key from dynamic map"** and does not recurse into arrays.

---

## 6. Cross-Chapter Contracts

- **Ch 8 -> Ch 5 (Data Types):** Applies Ch 5's 4-state model (`value`/`zero`/`null`/`missing`) and list atomicity directly.
- **Ch 8 -> Ch 18 (Batch Ops):** `BatchGet` hoists one `fieldMask` for all resources; `BatchUpdate` supports per-request `fieldMask` OR a hoisted shared `fieldMask` (reject conflicts).
- **Ch 8 -> Ch 21 (Intra-Resource Paging):** `ReadAttachmentResponse` uses `fieldMask` to specify which fields arrived in each byte chunk.
- **Ch 8 -> Ch 22 (Filtering):** Opposite strictness rule on unknown fields (silent `undefined` in `FieldMask` vs. strict `400` error in `Filter`).

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `PATCH` body is the resource; `fieldMask` travels in repeated query params; implicit mask inferred when omitted; explicit mask + missing key deletes dynamic map entries; no array-index addressing; unknown mask fields resolve silently to `undefined`.
- **2026 Bridge:** In Protobuf/gRPC APIs, use `google.protobuf.FieldMask` (`update_mask` / `read_mask`, AIP-134/157). In JSON REST APIs, `RFC 7396` Merge Patch (`Content-Type: application/merge-patch+json`) is an acceptable `T3` alternative ONLY if your resources contain no dynamic maps needing explicit `null` values; otherwise implement `FieldMask`.
- **Audit Codes:** `API-060` (PATCH wraps resource + fieldMask together in body instead of raw resource), `API-061` (Array index addressing allowed in FieldMask or PATCH), `API-062` (PATCH supports `items.*.field` mutation instead of full array replacement), `API-063` (Python `.get()` conflates explicit `null` with missing key during map deletion), `API-064` (Partial retrieval enabled inconsistently on only some resources), `API-065` (Unescaped dots/backticks break dynamic map FieldMask parsing), `API-066` (Excluded-by-default expensive field undocumented).

# 30: Error Contracts & Canonical HTTP Semantics (Cross-Chapter)

## 1. First-Principles Motivation (The "Why")

A Web API's error surface is half its public contract. When errors return inconsistent status codes (`200 OK` with `{"error": "failed"}`, `404` for unsupported methods, `500` for validation errors) or force clients to regex-parse English prose (`"Cannot delete room 123"`), automated SDKs, retry loops, and AI agents break silently on the first typo fix.

---

## 2. Canonical HTTP Status Map Across All 30 Chapters

| Status | Meaning | Exact Triggers in This Playbook | Retry Eligibility (Ch 29) |
|---|---|---|---|
| **`200 OK`** | Sync success (or LRO `GetOperation` containing `OperationError`!) | `Get`, `List`, `Update`, `Replace`, `Soft Delete` (returns resource), `GetOperation` (even when background op failed!), `Purge` preview/exec. | N/A |
| **`201 Created`** | Sync resource created (`T3` alternative to `200`) | Standard `Create` (with `Location` header). | N/A |
| **`202 Accepted`** | Async work queued / pipeline ingested | Initiating an `LRO` (`Operation` body), Anonymous `:write` / `:batchWrite` (`void` body). | N/A |
| **`204 No Content`** | Sync action with `void` body (`T3` alt to `200` empty) | Hard `Delete`, `:expunge`, `:batchDelete`, `:add`, `:remove`, `:deleteRevision`. | N/A |
| **`400 Bad Request`** | Malformed input, syntax error, invalid checksum | Bad Base32 Mod-37 checksum (typo!), over-bound string/list/map, non-NFC Unicode ID, negative `maxPageSize`, invalid `Filter` field/type, conflicting hoisted Batch fields, malformed `requestId`. | **NEVER** |
| **`401 Unauthorized`** | Missing/invalid identity or broken signature | Failed `Digest`/`Content-Digest`, invalid `RFC 9421` signature, expired `Date` replay window, expired token. | **NEVER** (until re-auth) |
| **`403 Forbidden`** | Caller authenticated but denied permission | Valid method on immutable/write-protected instance, unauthorized collection access. **(Never leak existence of single secret IDs -> mask with `404`!)** | **NEVER** |
| **`404 Not Found`** | Valid ID/format, resource absent (or existence-masked) | `Get` nonexistent valid-checksum ID, repeat imperative hard `Delete`, `:expunge` missing ID. **(NEVER for unsupported method -> `405`! NEVER for soft-deleted `Get` -> `200`!)** | **NEVER** |
| **`405 Method Not Allowed`** | Method structurally unsupported on this resource type | `Create`/`Delete`/`List` on Singleton Sub-Resource; `Create`/`Update` on `Execution`; `Update` on immutable `Job`. (Include `Allow` header.) | **NEVER** |
| **`408 Request Timeout`** | Client stalled sending request | Slow upload / truncated body before server processed. | **YES** (Safe) |
| **`409 Conflict`** | Uniqueness or concurrency collision | Duplicate Association `(userId, groupId)`, duplicate `:add`, `:copy` existing `destinationId`, `requestId` hash collision or in-flight duplicate, intra-resource `:read` mid-stream mutation. | **NEVER** (except in-flight backoff) |
| **`412 Precondition Failed`** | State precondition violated | Soft-deleting already-deleted resource, `:undelete` active resource, `:remove` non-member, `:deleteRevision` on current revision, `Restrict` referential integrity block, failed `ETag`/`If-Match`. | **NEVER** |
| **`421` / `425`** | Misdirected Request / Too Early | Routing mismatch / TLS 0-RTT replay guard. | **YES** (Safe) |
| **`429 Too Many Requests`** | Rate limit / quota exhausted | Burst exceeded. **MUST include `Retry-After` in integer seconds!** | **YES** (Honor `Retry-After`) |
| **`500 Internal Server Error`** | Unhandled server crash | Bug / panic. (NEVER use `500` on `GetOperation` for background job error!) | **MAYBE** (Only if idempotent / dedup!) |
| **`501 Not Implemented`** | Endpoint/feature unimplemented | Unimplemented capability. | **NEVER** |
| **`502` / `504`** | Bad Gateway / Gateway Timeout | Downstream proxy/service failure or timeout (mutation outcome unknown!). | **MAYBE** (Only if idempotent / dedup!) |
| **`503 Service Unavailable`** | Overloaded / maintenance / dedup store down | Load shedding, fail-closed dedup outage. Include `Retry-After` seconds when known. | **YES** (Safe) |

---

## 3. Machine-Readable Error Envelope: `OperationError` & `RFC 9457 Problem Details`

### Golden Rule from Chapter 10 (`T1`)
> **If the human-readable `message`/`detail` string were removed completely, programmatic clients MUST lose zero actionable information.**

Never force callers to parse prose strings! Combine the book's `OperationError` discipline with **`RFC 9457` (`application/problem+json`)** for all synchronous HTTP errors:

```json
HTTP/1.1 400 Bad Request
Content-Type: application/problem+json

{
  "type": "https://api.example.com/errors/invalid-filter",
  "title": "Invalid filter expression",
  "status": 400,
  "code": "INVALID_FILTER_FIELD",
  "detail": "Unknown field 'ttile' at character offset 0.",
  "instance": "/chatRooms?filter=ttile%3D%22New%22",
  "errors": [
    {
      "field": "filter",
      "offset": 0,
      "token": "ttile",
      "reason": "UNKNOWN_FIELD",
      "suggestion": "title"
    }
  ]
}
```

### Mandatory Error Envelope Rules
1. **Stable Machine `code` + `type` URI:** Once published, never rename a machine error `code` within a major version.
2. **Structured `details` / `errors[]`:** Field-level validation arrays, byte/char offsets, conflicting IDs, or allowed ranges belong in structured JSON fields -- never buried solely inside English sentences.
3. **Zero Internal Leakage:** Never expose stack traces, SQL queries, internal hostnames, or raw secrets in `detail`/`details` in production!
4. **Uniform Error Format Across Auth, Gateway & App:** Proxy/WAF/framework `401`/`405`/`429`/`503` responses must emit the exact same `application/problem+json` schema, not raw HTML error pages.

### Audit Codes
- `API-290` (API returns `200 OK` with error body for synchronous HTTP failures)
- `API-291` (Error responses lack stable machine-readable `code`/`type`, forcing prose parsing)
- `API-292` (Framework/proxy emits raw HTML or stack trace on `405`/`429`/`500` instead of `application/problem+json`)
- `API-293` (Validation errors omit structured field-level `errors[]` context)

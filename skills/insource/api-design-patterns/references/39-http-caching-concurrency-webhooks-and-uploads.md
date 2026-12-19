# 39: HTTP Caching, Optimistic Concurrency, Webhooks, Uploads & Observability

## 1. First-Principles Motivation (The "Why")

Four real-world HTTP production mechanics sit directly alongside the book's 30 chapters: **(1)** preventing lost concurrent updates and wasted bandwidth (`ETag`/`If-Match`/`304`), **(2)** delivering reliable async server-to-client notifications (**Webhooks**), **(3)** safely handling large binary **Uploads & Streaming** without OOMing API servers, and **(4)** end-to-end **Observability & Ingress Hardening**.

---

## 2. HTTP Caching & Optimistic Concurrency (`ETag`, `If-Match`, `If-None-Match`)

### 2.1 Preventing Lost Updates on Concurrent `PATCH` / `PUT` (`ETag` + `If-Match`)
Even with `PATCH` partial updates (Ch 8), two users editing the **same field** concurrently (`title` or `balance`) will still overwrite each other unless guarded by **Optimistic Concurrency Control**:

```http
# 1. Client reads resource and receives a strong ETag (derived from revisionId or version counter)
GET /chatRooms/r1 HTTP/1.1
-> 200 OK
ETag: "v7-7K9M2P4Q"

# 2. Client updates with If-Match precondition
PATCH /chatRooms/r1 HTTP/1.1
If-Match: "v7-7K9M2P4Q"
{ "title": "Updated" }

# -> If still v7: 200 OK + new ETag: "v8-9A1B2C3D"
# -> If someone else updated to v8 meanwhile: 412 Precondition Failed!
```

- **Rule:** Return `ETag` (also optionally exposed as `etag: string` on the resource body per Google AIP-154) on any resource prone to concurrent edits. When `If-Match` fails, return **`412 Precondition Failed`** (NEVER `409` for HTTP conditional header mismatch per `RFC 9110`).

### 2.2 Read Caching (`Cache-Control`, `If-None-Match` -> `304`, `Vary`)
- **Explicit `Cache-Control` on Every Response:**
  - Private/authenticated user data: `Cache-Control: private, no-store` (or `private, max-age=0, must-revalidate` with `ETag` + `If-None-Match` -> `304 Not Modified`).
  - Public immutable assets/revisions (`GET /docs/d1@rev`): `Cache-Control: public, max-age=31536000, immutable`.
- **Always Set `Vary` Correctly:** If responses differ by `Authorization`, `Accept-Language`, or `Accept-Encoding`, include them in `Vary` (never let a CDN cache User A's response or Arabic copy and serve it to User B!).

---

## 3. Outbound Webhooks & Async Event Contracts

When polling LROs (Ch 10) or `List` endpoints is too slow/wasteful, servers push domain events via **Webhooks**. Treat every outbound webhook with the same contract rigor as an inbound API:

1. **Canonical Event Envelope:**
   ```json
   {
     "id": "events/ev_01j8x...",
     "type": "invoice.paid",
     "apiVersion": "2026-12-01",
     "occurredAt": "2026-12-19T20:23:00Z",
     "data": { "invoiceId": "invoices/inv_9k2m~" }
   }
   ```
   *(Thin-event option: send resource ID so receiver fetches authoritative fresh state, OR snapshot payload — never mix arbitrarily.)*
2. **Cryptographic Signing + Replay Window (`T1`):** Sign every outbound webhook over `timestamp + "." + rawBody` (HMAC-SHA256 or asymmetric `RFC 9421`) with dual-secret rotation support so receivers verify origin, integrity, and reject deliveries >5 minutes old.
3. **At-Least-Once Delivery & Receiver Idempotency:** Retries with bounded exponential backoff + jitter (Ch 29) mean receivers **will** see duplicate deliveries; `event.id` is the permanent deduplication key.
4. **Delivery Guardrails:** Strict per-delivery timeout (e.g., 5-10s), treat only `2xx` as acknowledged, cap retries, move exhausted deliveries to an inspectable Dead-Letter Queue (DLQ) with manual `:replay`, and enforce **SSRF protection** (block private/loopback/metadata IPs `127.0.0.0/8`, `10.0.0.0/8`, `169.254.169.254` on webhook destination URLs!).

---

## 4. File Uploads, Downloads & Request Hardening

### 4.1 Direct-to-Object-Storage Presigned Uploads vs. Multipart API Uploads
- **Small Files (< ~5-10 MB):** Standard `multipart/form-data` with strict server byte caps and streaming (never buffering unbounded uploads in RAM!).
- **Large Files / Media (> 10 MB):** Use a **3-step Presigned Upload** flow so multi-GB bytes never bottleneck API application servers:
  1. `POST /uploads` -> returns `{ uploadId, presignedPutUrl, expireTime, maxSizeBytes }` (pending state).
  2. Client uploads bytes directly to S3/GCS/R2 using `presignedPutUrl`.
  3. `POST /uploads/{id}:complete` (or storage event callback) -> API verifies object exists, size matches, magic bytes match allowed MIME types, and transitions status to `ready`.
- **Upload Security (`T1`):**
  - Never trust client-declared `Content-Type` or filename extension — inspect **magic bytes**!
  - Never use client-supplied filenames directly as storage paths (prevents path traversal `../../`); generate Ch 6 server IDs for object keys and return `Content-Disposition: attachment` + `X-Content-Type-Options: nosniff` on untrusted downloads.

### 4.2 Ingress Hardening Defaults (`T1`)
- **Explicit Request Body Size Caps:** Set strict limits per route (e.g., `1 MB` JSON default; tighter on auth/filter routes) and return **`413 Content Too Large`** cleanly.
- **Explicit Server Timeouts:** Configure header-read, body-read, handler-execution, and idle keep-alive timeouts (defending against Slowloris attacks).
- **Strict CORS Allowlist:** Never reflect arbitrary `Origin` headers or combine `Access-Control-Allow-Origin: *` with `Access-Control-Allow-Credentials: true`.

---

## 5. Observability, Correlation & Health Probes

1. **Request & Trace Correlation:** Accept or generate W3C **`traceparent`** (and/or `X-Request-Id`), attach it to every structured JSON log line, echo it in response headers (and error responses), and propagate it to all downstream service calls and LRO metadata.
2. **Structured Redacted Logging:** Log `method`, `routeTemplate` (NOT raw URL with secrets/query tokens!), `status`, `latencyMs`, `tenantId`, `traceId`, `errorCode`. **Redact** `Authorization`, `Cookie`, `Signature`, passwords, API keys, and PII centrally in the logger sink.
3. **Liveness vs. Readiness Probes:**
   - `GET /healthz` (**Liveness**): Pure process-alive check (zero DB/Redis calls — otherwise a transient DB blip triggers a cascading container restart storm!).
   - `GET /readyz` (**Readiness**): Verifies critical dependencies (DB connection pool, migrations applied) before load balancers route traffic (`200` vs. `503`).

---

## 6. Audit Codes Covered by This Module

- `API-360` (Concurrent mutable resource lacks `ETag`/`If-Match` optimistic concurrency protection or returns wrong status instead of `412`)
- `API-361` (Authenticated/localized responses lack `Cache-Control: private` or proper `Vary` headers, risking cross-user cache leaks)
- `API-362` (Outbound webhooks lack signature/timestamp verification, retry backoff, DLQ, or SSRF IP blocking)
- `API-363` (Large file uploads buffered in API memory without size caps, magic-byte MIME validation, or path-traversal-safe keys)
- `API-364` (Missing request body size cap `413`, server timeouts, or unsafe wildcard CORS with credentials)
- `API-365` (Missing `traceparent`/`X-Request-Id` propagation, unredacted secrets in logs, or `/healthz` querying external DBs)

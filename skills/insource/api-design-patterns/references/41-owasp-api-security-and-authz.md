# 41: OWASP API Security Top 10, Object/Property AuthZ & Resource Limits

## 1. First-Principles Motivation (The "Why")

Digital signatures (Ch 30) and unpredictable IDs (Ch 6) prove *who* sent an untampered request, **but they do NOT prove the caller is allowed to touch THAT specific object, THAT specific field, or THAT specific volume of compute**. In real-world production breaches, the #1 API failure is **Broken Object Level Authorization (BOLA)** — authenticating the caller on the route while forgetting to enforce ownership/tenant authorization on the target resource ID.

---

## 2. The Four-Pillar API Security Model (Never Conflate Them!)

Every protected API request must consciously answer **four orthogonal security questions**:

| Pillar | Question Answered | Mechanism | Common Agent Failure |
|---|---|---|---|
| **1. Authentication (AuthN)** | *Who* is making this request? | OAuth 2.0 / OIDC JWT, mTLS, `RFC 9421` Signatures. | Assuming a valid JWT means the user can act on any ID. |
| **2. Authorization (AuthZ)** | Is this caller allowed to call *this method*, on *this object*, touching *these properties*? | BFLA (method/role), **BOLA (object/tenant ownership)**, **BOPLA (per-field read/write allowlists)**. | Checking `isAuthenticated` on `/users/:id` without verifying `target.tenantId === caller.tenantId`. |
| **3. Request Integrity** | Was the method, path, host, timestamp, or body altered in transit? | TLS + `RFC 9421` Signatures + `RFC 9530 Content-Digest` + webhook HMAC. | Signing only body (empty `DELETE` replays) or skipping freshness window. |
| **4. Request Deduplication** | Was this non-idempotent request already processed? | `Idempotency-Key` / `requestId` + SHA-256 fingerprint + in-flight lock (Ch 26). | Relying on AuthN/JWT to prevent double-charges on retries. |

**CRITICAL AXIOM (`T1`):** **UUIDs / Crockford Base32 IDs NEVER replace Authorization!** Unpredictable IDs provide defense-in-depth against enumeration, NOT access control. IDs leak constantly in URLs, browser histories, referrer headers, support screenshots, and logs.

---

## 3. Mandatory OWASP API Security Top 10 (2023) Controls

### 3.1 API1:2023 — Broken Object Level Authorization (BOLA) (`P0` / `T1` Blocker)
- **Failure Mode:** `GET /api/v1/orders/ord_123` verifies the caller has a valid session, then runs `db.orders.findUnique({ where: { id } })` without scoping to `caller.tenantId` / `caller.userId`!
- **Mandatory Defense:**
  1. **Tenant/Owner-Scoped Data Access by Default:** Push `tenantId` / `ownerId` predicates directly into the repository query (`WHERE id = $1 AND tenant_id = $2`) or PostgreSQL Row-Level Security (RLS) so unscoped lookups are structurally impossible.
  2. **Existence Masking (Ch 7):** When an unauthorized caller probes an existing resource ID in another tenant, return **`404 Not Found`** (identical shape to nonexistent IDs) so attackers cannot confirm object existence.
  3. **Audit Every Nested & Indirect ID:** Check BOLA on **all** referenced IDs in request bodies, query params, batch arrays (`ids[]`), `:copy` source + destination parents, and `:add`/`:remove` targets!

### 3.2 API3:2023 — Broken Object Property Level Authorization (BOPLA) (`P0` / `T1` Blocker)
Combines two lethal vulnerabilities:
1. **Excessive Data Exposure (Read-Side):** Returning raw ORM rows (`passwordHash`, `ssn`, `internalRiskScore`, `adminNotes`). Fix: explicit allowlisted **Output DTOs** filtered by caller role (e.g., `PublicUserDto` vs. `SelfUserDto` vs. `AdminUserDto`).
2. **Mass Assignment (Write-Side):** Spreading raw `req.body` into ORM writes so a normal user sends `{ "role": "admin", "emailVerified": true, "balanceUsd": "999999.00" }`. Fix: explicit **Input DTO allowlists** with strict unknown-key rejection (`.strict()` / `extra="forbid"`), plus output-only enforcement on server-managed fields (`id`, `createdAt`, `deleted`, `state`, `role`).

### 3.3 API4:2023 — Unrestricted Resource Consumption (`P1` / `T1`)
Every public and internal endpoint MUST declare and enforce explicit numeric ceilings:
- **Request Body Cap:** Max JSON payload (e.g., `1 MB`, returning `413 Content Too Large`) and max upload size.
- **Collection & Batch Caps:** Hard ceiling on `maxPageSize` (e.g., `100`), hard ceiling on batch array length (e.g., `100`–`1,000`), and max list/map bounds (Ch 5).
- **Filter & Query Complexity Caps:** Max filter AST depth/nodes (Ch 22) and query timeout budgets.
- **Tiered Rate Limits (`429` + `Retry-After` integer seconds):**
  - Strict brute-force limits on **Auth / Login / OTP / Password Reset** endpoints (per-IP + per-account).
  - Cost-weighted limits on **expensive compute / AI / export / search** endpoints.

### 3.4 API5:2023 — Broken Function Level Authorization (BFLA) (`P0` / `T1`)
- **Failure Mode:** Relying on UI hiding admin buttons while leaving `POST /api/v1/admin/users/{id}:expunge` or `DELETE /api/v1/reports/{id}` callable by regular authenticated tokens.
- **Rule:** Default-deny authorization middleware on every route group; declare required role/scope explicitly alongside every route definition in the Route Registry; verify regular-user tokens receive `403` on every privileged endpoint in automated tests!

### 3.5 API6–API10 Operational Security Guards
- **API6 (Sensitive Business Flows):** Guard signups, coupon redemptions, bookings, and referrals against automated scalping/abuse (rate limits, idempotency, fraud velocity checks).
- **API7 (SSRF):** Validate any user-supplied URL (webhooks, `:import` sources, avatar fetchers) against resolved DNS IPs, blocking loopback (`127.0.0.0/8`, `::1`), link-local/cloud metadata (`169.254.169.254`), and RFC1918 private ranges (`10/8`, `172.16/12`, `192.168/16`), re-checking on HTTP redirects!
- **API8 (Security Misconfiguration):** Disable verbose stack traces and debug endpoints in prod, lock explicit CORS origins (never `*` with credentials), enforce HTTPS/HSTS, return `405` on unsupported methods.
- **API9 (Improper Inventory Management):** Maintain an up-to-date OpenAPI/Protobuf registry of every deployed version (`v1`, `v2`), retire deprecated/shadow/beta endpoints on schedule (`Deprecation`/`Sunset`), and never leave undocumented dev routes mounted in prod.
- **API10 (Unsafe Consumption of Third-Party APIs):** Treat all upstream third-party API/scraper responses as **untrusted input** — enforce strict timeouts, response size limits, schema validation (never blindly trust upstream nullability or types!), and circuit breakers.

---

## 4. Audit Codes Covered by This Module

- `API-380` (**BOLA / OWASP API1** — Endpoint checks authentication/route access without verifying caller ownership/tenant authorization on the target resource ID or indirect body/batch IDs)
- `API-381` (**BFLA / OWASP API5** — Privileged/admin route or custom method lacks explicit function-level role/scope enforcement)
- `API-382` (**BOPLA / OWASP API3** — Missing role-based property-level read/write allowlists allowing unauthorized field reads or privilege escalation)
- `API-383` (**OWASP API4** — Missing rate limits on login/password-reset/expensive ops, or unbounded search/batch/upload/filter complexity)
- `API-384` (**OWASP API9 / API10** — Undocumented shadow/beta endpoints left active in production, or unvalidated/unbounded consumption of third-party upstream APIs)
- `API-385` (Security relies on UUID/Base32 obscurity without object-level authorization checks)

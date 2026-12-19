# 37: Implementation Architecture, Error Discipline & Code Hygiene

## 1. First-Principles Motivation (The "Why")

A well-designed API still becomes unmaintainable and bug-ridden when every endpoint dumps HTTP parsing, nested `if/else` routing, duplicated validation, raw SQL, swallowed `catch {}` blocks, tight third-party library coupling, and reinvented crypto/validation helpers into 800-line controller files. Clean API implementation requires strict **layer boundaries**, **reusing existing project architecture**, **adapter seams**, and **zero dead code**.

---

## 2. Error Handling Architecture in Code (Extending Ch 10 & Module 30)

### 2.1 Reuse Existing Error Architecture — NEVER Invent a Parallel One!
- **Anti-Pattern:** Project already has `AppError` + centralized `errorHandler` middleware emitting `RFC 9457`, yet a new module invents its own `{ ok: false, errMsg: "..." }` format or throws `new Error("Something went wrong")`.
- **Rule:** Inspect the repository's existing error classes/factories FIRST. Reuse and extend them with typed subclasses (`ValidationError`, `AuthError`, `ForbiddenError`, `NotFoundError`, `ConflictError`, `InfrastructureError`). **Ban generic `throw new Error("Something went wrong")`.**

### 2.2 Three-Channel & Three-Audience Error Separation (`T1`)
Never conflate three distinct audiences inside one error string:
1. **Developer / Internal Diagnostics (Server Logs & Traces ONLY):** Stack trace, SQL error, upstream timeout, `traceId`, internal entity IDs — NEVER sent to clients in production!
2. **Admin / Operator Surface (Actionable Operational Context):** Clear human-readable operational description + `traceId` + stable documented code — **NEVER dump raw cryptic internal codes like `"Error: XTF"` with no explanation into an admin dashboard!**
3. **End-User Surface (Localized Friendly Copy):** Resolved from a centralized message catalog / i18n key using the stable machine wire `code` (`INVALID_EMAIL_FORMAT`, `INSUFFICIENT_FUNDS`) + structured parameters — NEVER hardcoded in business logic or duplicated across 15 handlers (`"Failed to refresh data"`).

### 2.3 Granular Field Validation vs. Security Anti-Enumeration (Resolving the Tension!)
- **Input Validation (`400 Bad Request`):** NEVER return a lazy `"Invalid input"` when you know the exact failing fields! Return structured field-specific errors:
  ```json
  {
    "code": "VALIDATION_FAILED",
    "errors": [
      { "field": "email", "code": "INVALID_FORMAT" },
      { "field": "age", "code": "BELOW_MINIMUM", "min": 18 }
    ]
  }
  ```
- **Authentication / Account-Recovery Security Exception (`401`):** On login or password reset, intentionally keep the error combined (`"Invalid email or password"` / `INVALID_CREDENTIALS`) to prevent account enumeration — while STILL returning field-specific `400` errors for structural syntax issues (e.g., missing password field or malformed email syntax) BEFORE checking credentials!

### 2.4 Zero Empty Exception Handlers (`T1` Blocker)
- **Hard Ban:** `catch (error) {}` or Python `except Exception: pass` is **forbidden**.
- **Allowed Actions in `catch`:** (a) handle and recover explicitly, (b) wrap and rethrow as a domain `AppError` preserving `cause`, (c) log structured error + metric, or (d) if genuinely ignorable (e.g., cleanup of already-deleted temp file), catch the **exact narrow error type** (`ENOENT`) and document *why* in a comment.

---

## 3. Clean Handler & Module Architecture

### 3.1 Thin Handlers, Thick Domain Services (Zero God-Functions)
An HTTP route handler MUST NEVER contain routing, validation, business logic, SQL queries, and response serialization in one 300-line function. Enforce strict single-responsibility layers:

```text
Route Handler (Thin: ~15-30 lines)
  1. Extract validated DTO (middleware/framework schema)
  2. Extract auth/tenant context + traceId + Idempotency-Key
  3. Call pure Domain Service method (injectable dependencies!)
  4. Map Domain Result -> Versioned Response DTO + HTTP status
```

- **Decompose Bloated Modules:** Split files before they grow into multi-thousand-line monoliths. Organize consistently across the repo (uniform `routes`, `schemas`, `service`, `repository`, `mapper` modules — never mixing unrelated architectural patterns across sibling features without justification).

### 3.2 Replace Giant `if/else` Chains With Dispatch Tables / Strategy Maps
- **Anti-Pattern:** A 150-line nested `if (type === "s3") ... else if (type === "gcs") ... else if (type === "samba") ...` controlling API dispatch or polymorphic validation.
- **Fix:** Use a typed **registry / dispatch map** (`Record<DataSourceType, StorageAdapter>`) or strategy pattern so adding a new subtype is a single typed registration with compile-time exhaustiveness checking!

### 3.3 Extract Shared Business Logic — Without Premature Over-Abstraction
- Whenever two endpoints enforce the same validation, calculation, route construction, pagination, or error mapping, extract ONE shared domain function/service so rules can never diverge.
- **Guardrail Against Premature Abstraction:** Extract abstractions when real duplication or boundary isolation demands it — do NOT wrap trivial one-liners in pointless speculative indirection layers.

### 3.4 Design Explicit Testing Seams (Cheap, Focused Unit & Integration Tests)
- **Anti-Pattern:** Testing one record's transformation requires spinning up an entire message queue, external scraper, and 50-record batch worker (`External Scraper -> Queue -> Processing Service` fused together)!
- **Rule:** Separate **pure single-item domain logic** (`processRecord(record, deps)`) from **orchestration/queue adapters** (`drainQueue()`). Inject external gateways (clock, ID generator, email sender, storage client) through minimal interfaces so single-record tests execute in milliseconds with zero heavy orchestration.

---

## 4. Adopting Libraries Without Marrying Them ("Date, Don't Marry")

### 4.1 Use Established Libraries & Native Framework Features — Stop Reinventing Wheels!
- **Anti-Pattern:** Writing custom JWT verification, manual multipart parsers, DIY rate-limiters, manual HTTP query parsers, or hand-rolled JSON serializers when the framework (FastAPI, Hono, Axum, ASP.NET Core, NestJS) or a vetted standard library already provides them!
- **Rule:** Evaluate native framework primitives and established libraries first, and actually integrate installed packages instead of leaving them unused alongside DIY fallbacks.

### 4.2 Don't Marry Third-Party Libraries (Thin Adapter / Builder Seams)
- **Anti-Pattern:** Importing a volatile third-party SDK (charts library, scraping engine, payment gateway, email vendor, storage SDK) directly inside 40 core business-logic files (`Application Business Logic -> Third-Party SDK`).
- **Rule:** Keep core business logic vendor-neutral by placing a **thin domain Adapter / Builder seam** (`Application -> PaymentGateway / ChartBuilder / StorageAdapter -> Vendor SDK`) whenever swapping or mocking the vendor is plausible. You get BOTH benefits: battle-tested library power + painless vendor replacement and fast unit tests!

### 4.3 Zero Dead Code, Unused Exports & Ghost Dependencies
- Detect and prune unused helper functions, orphaned exports, unreachable routes, and installed-but-unused dependencies (`knip`/`ts-prune`, `vulture`/`ruff`, `deadcode`, `cargo-udeps`, `depcheck`), distinguishing planned public SDK exports from forgotten dead helpers.

---

## 5. Audit Codes Covered by This Module

- `API-330` (Generic `new Error("Something went wrong")` or invented ad-hoc error format bypassing existing project error architecture)
- `API-331` (Hardcoded duplicated error messages scattered across functions instead of centralized error codes/catalog)
- `API-332` (Uninformative `"Invalid input"` error omitting structured field-level validation details)
- `API-333` (Internal developer diagnostics or cryptic raw codes like `XTF` leaked into user-facing or admin UI without audience separation)
- `API-334` (Empty `catch (err) {}` / `except: pass` swallowing failures silently)
- `API-335` (Inconsistent error structures across sibling API modules)
- `API-336` (Oversized god-handler mixing routing, validation, domain logic, DB queries, and formatting)
- `API-337` (Long nested `if/else` chains controlling API dispatch instead of typed strategy/dispatch tables)
- `API-338` (Duplicated business logic across sibling endpoints)
- `API-339` (Missing testing seams forcing expensive full-queue/full-workflow execution to test single-record logic)
- `API-340` (Reinventing established production libraries, bypassing native framework features, OR tightly coupling business logic to volatile third-party SDKs without an adapter seam)
- `API-341` (Dead unused helper functions, unused exports, or installed-but-unused dependencies)
- `API-342` (Inconsistent module/layer architecture across sibling features or multi-thousand-line god-modules)

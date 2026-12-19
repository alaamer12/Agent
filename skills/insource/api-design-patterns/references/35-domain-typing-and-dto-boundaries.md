# 35: Domain Typing, Nullability, Parameter Design & DTO Boundaries

## 1. First-Principles Motivation (The "Why")

A clean wire schema (Ch 5) still fails in production if the **internal implementation** uses `any`, leaves `status: string` wide open, maps mandatory scraped/source fields as nullable out of laziness, allows mass assignment directly onto ORM models, or lets five modules represent the same `User` with five incompatible object shapes.

---

## 2. Resolving the Deliberate Tension: Wire Strings vs. Narrow Internal Domain Types

Chapter 5 warns against **numeric wire enums** that break older clients when new values are added on the server. That rule governs the **wire contract**, NOT your internal application code!

| Boundary | Rule | Example |
|---|---|---|
| **Wire / Serialization Layer (Ch 5)** | Self-describing validated `string` (clients handle unknown future strings defensively). | JSON `"status": "pending_review"` |
| **Internal Domain & Server Code (`T1`/`T2`)** | **STRICT narrow types!** Literal unions, branded/opaque IDs, closed domain enums, or constrained value objects — NEVER raw `string` when only a finite set of values is valid! | `type OrderStatus = "draft" | "paid" | "shipped" | "canceled";` |

- **Why Both Are True:** Inside your server, `status: string` lets typos like `"shiped"` compile silently and breaks exhaustive `switch` checks. At the HTTP boundary, validate incoming strings into your narrow internal `OrderStatus` type (`400 Bad Request` on invalid value), and serialize back out as readable strings!

---

## 3. Zero Weak-Typing Workarounds (`T1` / `T2`)

- **Ban `any`, Unsafe Casts & Compiler Suppressions:** Never silence a real type mismatch with `as any`, `as unknown as Foo`, `# type: ignore`, `@ts-ignore`, `@ts-expect-error` (without an explicit linked upstream bug + expiry), or unchecked dynamic dicts.
- **Root-Cause Rule:** Every type error at an API boundary signals either a missing runtime validation parser (Zod / Pydantic / Serde) or an unmodeled nullability/shape mismatch. Parse `unknown` ingress payloads through a typed boundary validator once, then pass strictly typed values everywhere downstream.
- **Branded / Opaque Domain IDs:** Prevent accidentally swapping `userId` and `chatRoomId` (both raw `string`s) by using branded types (`type UserId = string & { readonly __brand: "UserId" }` in TS, `NewType("UserId", str)` in Python, `type UserID string` in Go, tuple structs `struct UserId(String)` in Rust).

---

## 4. Accurate Nullability & Optionality Mapping

### 4.1 Verify Source Constraints Before Modeling Nullability (Scrapers, Feeds & External APIs)
- **Anti-Pattern:** Marking every scraped or third-party field `string | null | undefined` "just to be safe" without inspecting the actual source schema, HTML/API invariants, or database constraints.
- **Damage:** Forces defensive `?.` null checks across 50 downstream call sites, masks real upstream schema breakages as silent `null` rows, and bloats API responses with bogus nullable fields.
- **Rule:** Inspect the authoritative source schema/samples first. Mark a field nullable ONLY when the domain or source genuinely allows absence; fail loudly with a structured parse/ingestion alert when a supposedly mandatory source field goes missing!

### 4.2 Four-State Separation in Code (`Required` vs. `Optional` vs. `Nullable` vs. `Empty`)
Echoing Ch 5 at the code layer:
- **Required & Non-Nullable:** Must be present and non-null (and non-empty if string constraint applies).
- **Optional (Omitted Allowed):** Key may be absent (`undefined` / omitted from `model_fields_set`), meaning "leave untouched" on `PATCH` or "apply default" on `Create`.
- **Nullable (`null` Allowed):** Key may carry explicit `null`, meaning "no value / clear field."
- **Empty (`""`, `[]`, `{}`):** Explicit concrete zero-value — NEVER silently coerced to `null` or `undefined` unless explicitly documented for a specific field.

### 4.3 Shared Validation Schemas (Consistent Optionality Across Modules)
- **Anti-Pattern:** `email` is required in `CreateUserSchema` in the web route, optional in the admin route, and unchecked in the CSV import worker for the exact same user creation rule!
- **Rule:** Define **one reusable base schema/validator per domain entity** (e.g., `UserBaseSchema`) and derive operation-specific schemas cleanly (`CreateUserSchema`, `UpdateUserSchema = UserBaseSchema.partial()`) so optionality, regexes, and length bounds can NEVER drift silently. Explicitly document any intentional exception (e.g., admin invite without phone number).

---

## 5. Parameter Ergonomics & Canonical Domain Shapes

### 5.1 Parameter Objects Over Long Positional Signatures
- **Anti-Pattern:** `createUser(name, email, age, role, status, country, locale, isVerified)` — easy to transpose two adjacent `string` arguments with zero compiler warning!
- **Rule:** Once a function/service method exceeds ~3-4 parameters (or has >= 2 adjacent parameters of the same type), accept a **typed parameter object / struct / dataclass / record** (`CreateUserInput`).
- **Consistency Rule:** Use the same parameter-object style consistently across comparable sibling functions in the codebase rather than mixing positional calls in one service and input structs in another.

### 5.2 Canonical Domain Types vs. Explicit Boundary DTOs (Anti-Corruption Layer)
- **Anti-Pattern:** Module A uses `{ id, full_name, role }`, Module B uses `{ userId, displayName, roles[] }`, and the controller passes the raw ORM row straight to `res.json(userRow)`.
- **Three Distinct, Cleanly Mapped Layers:**
  1. **Wire Request/Response DTOs (`api/v1/schemas`):** Public HTTP/JSON contract (`camelCase`, stringified `int64`/decimals, redacted secrets, version-specific fields).
  2. **Canonical Domain Models (`domain/models`):** One single internal shape per entity across all services, workers, and jobs.
  3. **Persistence Entities (`infra/db/models`):** ORM tables, foreign-key columns, internal timestamps, password hashes, soft-delete tombstones.
- **Explicit Mappers & Mass-Assignment Defense (`T1`):** ALWAYS construct persistence writes from an explicit allowlist of validated DTO fields — NEVER spread raw `req.body` into `db.users.create({ data: req.body })` or `User.objects.create(**request.data)` (prevents attackers from injecting `isAdmin: true`, `deleted: false`, or `balance: 999999`!).

---

## 6. Audit Codes Covered by This Module

- `API-310` (Overly generic internal types like raw `status: string` where a finite domain union/enum applies)
- `API-311` (Weak typing workarounds: `any`, unsafe `as` assertions, or compiler/linter suppressions hiding real type mismatches)
- `API-312` (Blanket nullable mapping on scraped/external/domain fields without verifying source constraints)
- `API-313` (Inconsistent field optionality across sibling schemas/endpoints for the same domain operation)
- `API-314` (Oversized positional function signatures (>4 args) or inconsistent parameter-object usage across sibling services)
- `API-315` (Incompatible internal shapes representing the same domain entity without canonical domain types and mappers)
- `API-316` (Mass-assignment vulnerability spreading unallowlisted request fields directly into DB/ORM writes)

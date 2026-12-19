# 34: Routing, Version Layout, Domain Glossary & Config SSOT

## 1. First-Principles Motivation (The "Why")

Even an API with a spotless OpenAPI specification collapses in practice when its **implementation surface** scatters route strings, version prefixes, inconsistent synonyms, and environment checks across dozens of files. When `/api/v1/users` is hardcoded in 40 places, `user`/`account`/`member` drift across modules, and `if (hostname === "localhost")` lives inside business logic, every refactor breaks silently and every new engineer invents a conflicting convention.

---

## 2. Canonical Domain Naming Governance (Extending Ch 3)

Maintain three short, living contract artifacts inside the repository (`docs/api-glossary.md` or inside `API-CONTRACT.md`) so humans and coding agents never improvise synonyms:

### 2.1 Canonical Domain Glossary
- **Rule:** One canonical noun per business entity across database, domain services, API paths, DTOs, and UI copy.
- **Anti-Pattern:** Calling the same entity `user` in auth, `account` in billing, and `member` in projects without defining distinct business meanings.
- **Fix:** If `User` (authenticated identity), `Account` (billing tenant), and `Member` (user-in-org association) are genuinely distinct concepts, document their exact boundaries in the glossary; if they are the same thing, pick ONE term and enforce it everywhere.

### 2.2 Shared Abbreviation Dictionary
- **Anti-Pattern:** `userID`, `userId`, `usr_id`, and `userIdentifier` scattered across sibling modules.
- **Rule:** Lock every permitted abbreviation once (`Id`, `Url`, `Uri`, `Utc`, `Iso`, `Http`, `Rgb`, `Gb` vs. `Bytes`) and its exact casing per layer (`userId` in JSON/TS, `user_id` in SQL/Python/Protobuf, `UserID` in Go structs). Ban ad-hoc contractions (`usr`, `cfg`, `mgr`, `desc`, `txn`) unless explicitly registered.

### 2.3 Business Verb Semantics Matrix (Never Treat Distinct Actions as Synonyms!)
Never use `remove`, `delete`, `archive`, `expunge`, and `purge` interchangeably:

| Verb | Exact Semantic Meaning | Recoverable? | Typical API Pattern |
|---|---|---|---|
| **`remove`** | Detaches a **relationship/link** between two existing resources without destroying either resource. | Re-addable | `POST /groups/{id}/users:remove` (Ch 15) |
| **`archive`** | Moves a resource to read-only / inactive historical status while keeping it queryable. | Yes (`:unarchive`) | `POST /chatRooms/{id}:archive` (Ch 9) |
| **`delete`** (Hard) | Permanently destroys one resource by ID (or soft-deletes if Soft Delete is enabled). | No (Hard) / Yes (Soft) | `DELETE /chatRooms/{id}` (Ch 7 / Ch 25) |
| **`expunge`** | Irreversibly destroys a resource immediately, bypassing or emptying soft-delete retention. | **Never** | `POST /chatRooms/{id}:expunge` (Ch 25) |
| **`purge`** | Bulk criteria-based destruction matching a filter (requires `force: true`). | Depends on soft-delete | `POST /messages:purge` (Ch 19) |

### 2.4 Dialect, Pluralization & Resource Operation Consistency
- **Dialect Lock:** Commit to American English (`color`, `canceled`, `organization`) across identifiers, docs, and DB schemas (Ch 3).
- **Explicit Irregular Plurals Table:** Never rely blindly on naive `inflect`/`pluralize` libraries; pin irregular nouns (`person -> people`, `octopus -> octopuses`, `index -> indices`, `foot -> feet`) in the route registry.
- **Ban Action-Verb Routes:** Never mix `/getUsers`, `/fetchUsers`, `/user-details/{id}`, and `/users/{id}`. All CRUD routes follow `/<pluralCollection>` and `/<pluralCollection>/{id}`.

---

## 3. Routes, Contract SSOT & Versioned Directory Layout

### 3.1 Contract-First SSOT + Centralized Route Builders (`T2`)
- **Important Distinction:** Putting route strings in a constants file eliminates duplicate strings, **but constants alone are NOT the full Single Source of Truth!** The machine-readable **OpenAPI (3.1 / 3.2.1) or Protobuf contract** is the true SSOT that generates documentation, typed client SDKs, and contract tests — backed in code by a centralized **Route Registry + Typed Route Builders** shared by server registration, redirects, and tests:

```typescript
// src/shared/api/route-builders.ts
export const API_V1_PREFIX = "/api/v1" as const;

export const v1Routes = {
  users: {
    collection: () => `${API_V1_PREFIX}/users`,
    item: (userId: UserId) => `${API_V1_PREFIX}/users/${encodeURIComponent(userId)}`,
    courses: (userId: UserId) => `${API_V1_PREFIX}/users/${encodeURIComponent(userId)}/courses`,
  },
} as const;
```

- **Always URL-Encode Path Segments:** Route builders MUST encode dynamic segments (`encodeURIComponent`) so special characters never break path routing or inject traversal segments (`../`).

### 3.2 Code Directory Versioning vs. Public URL Versioning (Conditional Rule `T3`!)
- **Two Separate Decisions:** Putting transport code in `src/api/v1/` (code version boundaries) is **independent** from placing `/v1` in the public URL path!
  - **URL Path Versioning (`/api/v1/...`):** Favored by **Google AIP** for clarity and easy gateway routing.
  - **URL-Free Additive / Header / Media-Type Versioning:** Favored by **Zalando RESTful API Guidelines** (avoiding breaking permanent resource URIs when versions evolve).
- **Rule:** Never assume `/v1` in URLs blindly out of habit! Lock the versioning transport mechanism in `API-CONTRACT.md` (Ch 24), mount any prefix ONCE via framework route grouping (`app.route(prefix, v1Router)`), and keep transport modules (`src/api/v1/`) cleanly separated from version-agnostic domain services (`src/domain/`).
- **Consistent Nesting Rules:** Only nest routes (`/users/{id}/courses` or `/chatRooms/{id}/messages`) according to your locked Ch 4 / Ch 14 / Ch 15 relationship rules; never mix nested and flat styles arbitrarily across sibling modules.

---

## 4. Constants, Configuration & Environment SSOT

### 4.1 Zero Hardcoded Shared Values
- Never duplicate operational constants (`"/api/v1"`, `DEFAULT_LOCALE = "en"`, `MAX_PAGE_SIZE = 100`, `TOKEN_TTL_SECONDS = 3600`, pagination defaults, rate limits) across multiple files.
- **One Typed Config Module:** Parse, validate (Zod / Pydantic `BaseSettings` / envconfig), and freeze all config once at process startup. Fail fast on boot if any required config variable is missing or malformed!

### 4.2 Environment Variables Are Not Just for Secrets
- **Anti-Pattern:** Putting only `DATABASE_PASSWORD` and `JWT_SECRET` in `.env`, while hardcoding operational values (`BASE_URL`, `CORS_ORIGINS`, `DEFAULT_LOCALE`, `LOG_LEVEL`, `RATE_LIMIT_RPM`, `FEATURE_FLAGS`, `STORAGE_BUCKET`) in source code.
- **Rule:** Every value that differs across `development`, `test`, `staging`, and `production` belongs in validated environment configuration — secrets via secret manager/env, non-secret operational knobs via typed env config with documented safe defaults.

### 4.3 Database-Driven vs. Code-Driven Configuration (3-Bucket Ownership)
- **Anti-Pattern:** Storing languages/translations or tenant settings in a database table while hardcoding `const DEFAULT_LOCALE = "en"` in 6 source files — OR conversely stuffing immutable protocol constants into the DB!
- **Three Clean Buckets:**
  - **Static Invariant Constants** (HTTP header names, protocol constants) -> Code Constant SSOT.
  - **Environment / Deployment Knobs** (DB URL, Redis host, CORS origins, log level) -> Startup-Validated Env Config.
  - **Business / Tenant / User Settings** (tenant default language, feature entitlements, supported currencies, retention days) -> Database / Settings Service with cached SSOT loader + single documented fallback.

### 4.4 Centralized Environment Detection (`T1` Safety Rule)
- **Hard Ban on Scattered Hostname/Env Checks:** NEVER write `if (hostname === "localhost")`, `if (url.includes("127.0.0.1"))`, or ad-hoc `process.env.NODE_ENV !== "production"` checks scattered across handlers.
- **Rule:** Expose one explicit `env` config object (`env.mode: "development" | "test" | "staging" | "production"`, `env.isProduction`, `env.allowDevShortcuts`) validated at boot, so dev-only shortcuts can NEVER leak into production.

---

## 5. Audit Codes Covered by This Module

- `API-300` (Terminology drift: synonyms like `user`/`account`/`member` used interchangeably without glossary)
- `API-301` (Inconsistent abbreviations across modules: `userID` vs `userId` vs `userIdentifier`)
- `API-302` (Conflated domain verbs: `remove`/`delete`/`archive` treated as synonyms)
- `API-303` (Hardcoded route strings, duplicated endpoint definitions, or route constants drifting from OpenAPI/Proto contract SSOT)
- `API-304` (Repeated `/api/v1` prefix or version strings scattered across handlers instead of centralized grouping)
- `API-305` (Flat unversioned route directory lacking version boundaries, or URL versioning conflated blindly with code folder layout)
- `API-306` (Duplicated shared constants like `DEFAULT_LOCALE = "en"` or ignoring DB-driven settings)
- `API-307` (Non-secret operational environment values hardcoded instead of env-configured)
- `API-308` (Scattered `hostname === "localhost"` / `127.0.0.1` or inconsistent dev/prod detection across modules)

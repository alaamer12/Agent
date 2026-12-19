# Implementation Modules — Local Map

> Non-book implementation-engineering modules (Mod 34–41) covering the code behind the wire contract. Audit codes live in `../synthesis/32-pitfalls-catalog.md` (Source: Mod NN).

Ecosystems named in snippets (Zod, Prisma, FastAPI, Pydantic, Hono, Axum, ASP.NET, Testcontainers…) are **illustrative examples, not mandates** — the rules are stack-agnostic; per-stack idioms live in `../synthesis/31-stack-playbooks.md`.

| File | Module | Concern |
|---|---|---|
| `34-routing-version-layout-and-config.md` | Mod 34 | Canonical domain glossary, abbreviation dictionary, verb semantics matrix (`remove`/`archive`/`delete`/`expunge`/`purge`), OpenAPI/Proto SSOT + URL-encoded route builders, Google vs. Zalando versioning, 3-bucket Config/Env SSOT, banning scattered `localhost` checks. |
| `35-domain-typing-and-dto-boundaries.md` | Mod 35 | Narrow internal types vs. wire strings, banning `any`/suppressions, branded IDs, verifying source nullability, shared validation schemas, parameter objects, canonical domain models vs. DTOs, mass-assignment defense. |
| `36-persistence-constraints-and-seeding.md` | Mod 36 | Banning fake persistence (`/tmp`/RAM/session), ORM-to-DTO isolation, API-to-DB constraint & default parity, real-engine test DB isolation, scenario-complete seeding + `db:reset`, zero fixtures in prod. |
| `37-implementation-architecture-and-seams.md` | Mod 37 | Reusing project error architecture, 3-audience error separation, field validation vs. login anti-enumeration, banning empty `catch {}`, thin handlers, dispatch tables, testing seams, "date, don't marry" adapters, dead-code hygiene. |
| `38-dates-timezones-and-localization.md` | Mod 38 | Temporal decision gate (5 types: Instant, Civil Date, Wall-Clock + IANA TZ, Legal Cutoff, Duration), centralized locale config, mixed-language & digit-script consistency (`123` vs `١٢٣`), translations out of business logic. |
| `39-http-caching-concurrency-webhooks-and-uploads.md` | Mod 39 | `ETag`/`If-Match` (`412`), `Cache-Control`/`Vary`/`304`, signed outbound webhooks + DLQ + SSRF blocking, presigned uploads + magic-byte checks, body caps (`413`), timeouts, `traceparent`, `/healthz` vs. `/readyz`. |
| `40-testing-integrity-and-dependency-hygiene.md` | Mod 40 | 6-class test coverage + E2E state/console checks, strict schema verification, real-engine DB isolation & cheap seams, strict test typing, zero warning suppressions, verifying library claims, lockfiles & monorepo sync, unused deps. |
| `41-owasp-api-security-and-authz.md` | Mod 41 | Four-pillar security model (AuthN/AuthZ/Integrity/Dedup), **BOLA (API1)**, **BOPLA (API3)**, **API4** resource consumption, **BFLA (API5)**, API7/8/9/10, UUIDs never replace AuthZ. |

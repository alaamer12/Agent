# Examples — Local Map

> BEFORE/AFTER contrast files. Each shows the anti-pattern and the corrected pattern side by side, with automated test assertions where useful. Load the matching `references/` file alongside for the full contract.

Snippets are illustrative: HTTP/JSON blocks are wire-neutral by nature; test assertions are shown in TypeScript as notation. The same contracts apply in any stack — see `../references/synthesis/31-stack-playbooks.md`.

| File | Covers |
|---|---|
| `01-naming-hierarchy-and-types.md` | Bad naming/units, deep hierarchy flattening, null vs. missing vs. zero-value, JS 64-bit/float corruption, Unicode NFC collisions (Ch 3–5). |
| `02-ids-standard-methods-and-field-masks.md` | Sequential IDs vs. Crockford Base32 + Mod-37 / UUIDv7, `403`/`404` existence leaks, hidden side effects, `PUT` clobbering, dynamic map key deletion (Ch 6–8). |
| `03-custom-methods-lros-jobs-and-relationships.md` | Hanging sync calls vs. `Operation` + `:wait`/`:cancel`, `Job` + `Execution`, Singleton `:reset`, Polymorphic Resource vs. banned Polymorphic Method (Ch 9–12, 16). |
| `04-copy-move-batch-purge-pagination-and-filtering.md` | Partial-success batch vs. atomic ordered Batch, `Purge` typo disaster vs. `force: false` preview, `OFFSET`/`LIMIT` vs. encrypted `pageToken`, JSON query vs. strict hermetic filter (Ch 17–22). |
| `05-versioning-soft-delete-dedup-validation-and-revisions.md` | `state="deleted"` ambiguity vs. `deleted: boolean`, duplicate payment vs. `Idempotency-Key` + SHA-256, `validateOnly` dry-run, append-only `:restoreRevision` (Ch 23–28). |
| `06-retrial-auth-testing-and-audit-outputs.md` | Stampeding herd & `Retry-After` clock skew, `RFC 9421` + `RFC 9530` request signing, golden 7-field audit finding (Ch 29–30 + audit format). |
| `07-routes-config-persistence-and-architecture.md` | Hardcoded routes & `hostname === "localhost"` vs. Route Registry & Config SSOT; fake persistence, ORM leak, mass assignment, empty `catch {}`, thin handler + testing seam (Mod 34–37). |
| `08-dates-i18n-caching-testing-and-dependencies.md` | UTC-shifted birthdays, DST-broken meetings, mixed `123`/`١٢٣` digits vs. 5 temporal types & centralized i18n; `ETag`/`If-Match` `412`; strict schema-verified isolated contract test (Mod 38–40). |

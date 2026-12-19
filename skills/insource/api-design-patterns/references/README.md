# API Design Patterns — Reference Map

> Local map for the `references/` directory of the `api-design-patterns` skill. Read `../SKILL.md` first for modes, the T1–T4 rule taxonomy, and the 20 red-line rules; this file only tells you which reference file owns which concern.

The reference set is organized into three corpora, mirroring how the skill was assembled:

| Directory | Corpus | Files | Read For |
|---|---|---|---|
| `book/` | JJ Geewax, *API Design Patterns* (30 chapters) + 2 front-matter syntheses | 31 | Wire-design rules: naming, IDs, methods, pagination, filtering, LROs, versioning, soft delete, dedup, validation, revisions, retrial, auth, errors. Each file follows the same template: Why → Contract → Edge cases → Trade-offs → Cross-chapter contracts → Book rule / 2026 bridge / audit codes. |
| `modules/` | Implementation-engineering modules (Mod 34–41, non-book) | 8 | The code behind the contract: routing & config SSOT, domain typing & DTOs, persistence & seeding, handler architecture & seams, dates/i18n, HTTP caching/webhooks/uploads, testing & dependency hygiene, OWASP API security. |
| `synthesis/` | Cross-cutting layers built on top of both corpora | 3 | `31-stack-playbooks` (per-stack idioms), `32-pitfalls-catalog` (the `API-001`–`API-385` SSOT every file points to), `33-audit-gates-and-verification` (the audit engine: phase gates, 25-area checklist, 7-field findings, 12 CI gates, test matrix, hostile suites). |

## Numbering legend

File prefixes are sort order, **not** chapter numbers. For `book/` files `02`–`29`, the chapter is prefix + 1 (`book/22-…` = Chapter 23); `book/00` and `book/01` cover Chapters 1–2; `book/30` is cross-chapter. Each file's H1 states its chapter explicitly. `modules/` prefixes (`34`–`41`) match their module numbers. `synthesis/` files have no chapter.

## Which layer for which mode

- **Mode A (build a new API):** `book/` patterns for the wire contract, `modules/` for the implementation, `synthesis/31` for stack idioms, `synthesis/33` for the phase gates.
- **Mode B (full audit):** `synthesis/33` + `synthesis/32` + `modules/41` are the audit engine; every finding cites an `API-xxx` code owned by `synthesis/32`.
- **Mode C (targeted hardening):** one `book/` or `modules/` file plus its matching `examples/` file.

Per-directory maps: `book/README.md`, `modules/README.md`. Examples: `../../examples/README.md`.

**Snippet notation:** code blocks across `book/` use the book's TypeScript-idiomatic IDL as *notation* — the contracts are language-agnostic. Per-stack idioms live in `synthesis/31-stack-playbooks.md`; never read a TS snippet as a stack mandate.

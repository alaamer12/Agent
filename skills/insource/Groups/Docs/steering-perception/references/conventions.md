# Conventions & Authoring Rules (`steering-perception`)

> Authoring standards for `{docs-root}/steering-perception/`. See [`index.md`](index.md).

## 1. Core Rules

1. **One fact, one file:** Never duplicate a business rule across `shared/` and `<area>/` or across folders.
2. **Strict one-way isolation:** `steering-perception/` **never** links to `steering-tech/`, `steering-topology/`, code paths, or schemas. Technical docs link *up* to perception.
3. **Passage-level splitting:** Split mixed specs sentence by sentence using [`placement.md`](placement.md).
4. **Plain prose over fragile tables:** Express business rules in clear, readable prose unless content is genuinely a lookup table.
5. **Descriptive filenames:** Name files after the concern (`user-tiers.md`, `non-negative-balance.md`).
6. **Minimalist shared + area delta:** Only universal facts enter `shared/`; area files link to `shared/` and state local deltas only ([`layout.md`](layout.md)).
7. **Living truth, no tombstones:** Replace outdated prose directly; never write `Moved to`, `retired`, or silent `Assumption` labels.

---

## 2. Drafting Open-Topic Lifecycle (No Silent Pending)

When a drafting pass uncovers an unanswered business question:

1. **Disclose immediately:** State what is unknown, what it blocks, and ask whether to settle now or defer explicitly (use `close-topics` if several questions surface).
2. **If deferred, write a structured marker only:**
   ```text
   Pending (Drafting) — {question}. Blocks: {claims or paths}. Discovered: {step}. Close before: Draft [DR] completion.
   ```
   Never write bare `pending`, `TBD`, `TODO`, or `not defined yet`.
3. **Record in Viber when active:** Log open questions in `.viber/memory.md` and move settled answers to their owning perception file + a <=2-line pointer in `.viber/settled.md`.
4. **Close before Draft `[DR]` finishes:** Zero unresolved `Pending (Drafting)` markers remain when `[DR]` completes.

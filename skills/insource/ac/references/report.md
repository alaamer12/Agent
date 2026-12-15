# Ledger and report formats

## The ledger (step 5, kept up to date through step 6)

```
| id | AC | concept | owner (new or existing, path) | concrete sites | move | tier | risk | verification | status |
|---|---|---|---|---|---|---|---|---|---|
| L01 | AC-3 | risk level vocabulary | src/risk/levels.ts (new) | a.py:13, b.py:13, c.ts:3 | table of levels + per-level attributes; callers look up | 1 | unknown level must fail loudly | unit tests; compare | done |
| L02 | AC-12 | "stale" | docs/glossary.md (existing) | 3 docs | one entry; others link | 2 | the three definitions disagree | ask which is right | asked |
| L03 | AC-4 | surge a/b | — | src/a.py, src/b.py | — | 3 | the two thresholds change for different reasons | — | left alone |
```
Status values: `planned` · `done` · `reverted (<why>)` · `asked` · `left alone (<why>)`.

## Final report (step 8), short

1. **Scope and checkpoint**: what was scanned; how the work can be reverted.
2. **Done**: ledger items applied, each with where the owner lives and how many concretes now fill it.
3. **Verified**: baseline vs compare results; any `LOST`/`ADDED` literals and their explanations; the `refs` result for docs (every concrete references its owner).
4. **Divergences found**: copies that disagreed, and the decision or the open question.
5. **Left alone (Tier 3)**: item and reason, so they are not proposed again.
6. **Asked (Tier 2)**: the decisions needed, each with a recommendation.
7. **Metrics** (before → after): duplicate regions, repeated literals, repeated vocabularies, owners, files touched, lines removed, and "places to edit for decision X".
8. **Next candidates**: what a further pass would find.

Keep it to what the reader needs to act on. No narration of the scanning.

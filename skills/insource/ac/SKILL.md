---
name: ac
last_updated_at: 2026/12/17
description: Apply the Abstraction–Concrete (AC) pattern to documentation and source code. Give every shared concept ONE abstract owner (its definition, named slots, closed vocabulary, thresholds, defaults) and make every place that uses it concrete (it fills the slots, picks from the vocabulary, records exceptions). Scans all files for opportunities (the same rule or definition repeated, blocks duplicated with only literals changed, magic numbers/strings/colors, parallel switch/if chains on the same options, copy-pasted components, repeated tables, one term defined in several places, configs that differ only by overrides), ranks them, and applies them without changing behaviour or meaning, verifying every step. Use whenever the user mentions DRY, duplication, drift, single source of truth, consolidating, extracting constants, config, shared components or a glossary, "the same rule is in many places", "make this more maintainable", abstraction vs concrete, or `/ac`, even if they never say "refactor".
---

# AC: Abstraction–Concrete

Finds every place where a shared concept is stated, implemented or configured more than once, gives it one owner, and turns
the other places into thin, concrete fills of that owner. It works on **docs, source code, configs, styles, schemas and
tests**, in any language, and it only changes what it can prove stays equivalent.

## The pattern in sixty seconds

| | **Abstract owner** (one per concept) | **Concrete** (many) |
|---|---|---|
| defines | the concept, its conditions, invariants | nothing: it *uses* the concept |
| provides | **slots** (what each concrete must supply) · a closed **vocabulary** of options · named **parameters** with defaults | **points to its owner** · fills the slots · chooses from the vocabulary · states only **exceptions**, marked and justified |
| changes when | the rule changes | this place's behaviour or wording differs |

The eight moves (details: `references/pattern.md`): **owner** · **slots** · **vocabulary** · **parameters** (named thresholds,
defaults) · **defaults** (the owner supplies, the concrete states deviations) · **exceptions** (marked, counted) ·
**derived content** (generated, never hand-edited) · **layer split** (definition ≠ implementation ≠ presentation: for
example "what a low-data state *is*" versus "how this chart *shows* it").

Why it matters: a rule stated in five places drifts in five directions, and nobody can say which copy is true.

**Language- and tool-neutral.** The pattern is the same in any language or format; the examples use several families and
every mechanism named anywhere is an *example* (`[like this]`), never a mandate: a hybrid or unlisted answer is always
acceptable. The two scripts need a Python 3 interpreter and are optional: without it, follow `references/manual-scan.md`.
The catalog (AC-1 to AC-14) and the tiers are lenses, not exhaustive lists.

## Non-negotiables

1. **Behaviour and meaning stay identical**, verified by running things, never assumed. (`references/safety.md`)
2. **Reuse existing owners** (constants modules, config, tokens, glossaries, shared components, central docs) before creating new ones.
3. **One ledger item at a time, each reversible.** A failed check reverts that item and moves on.
4. **Better or don't.** Every change must be demonstrably better (fewer places to edit for one decision, a divergence removed, a single owner) and no worse on readability, hot paths, coupling or public surface. (`references/judging.md`)
5. **Don't abstract coincidences.** Two things that look alike but change for different reasons stay separate; record that decision.
6. **Respect the project:** its conventions, public API, generated and vendored files, applied migrations, licences.
7. **Every concrete says where it comes from.** An explicit, resolvable reference to its owner: the import or call in code, a relative link with an anchor in docs (an `**Owner:**` line), the `extends`/`$ref` in config. Exceptions name the owner rule they deviate from. (`references/pattern.md`, rule 11)
8. **Report what you left alone and why.**

## Workflow

**0 · Frame and checkpoint.** Fix the scope (paths; docs, code or both) and the mode. Make sure the work is reversible: a clean
VCS branch, or a backup copy. Ask only if scope or tooling is unclear (a short batch with a recommended default).

**1 · Baseline.** Record the "before" with the project's own commands plus the generic checks:
`scripts/verify.py baseline --out .ac/base.json --cmd "<the project's test command>" --cmd "<its build / lint / type-check command>" --docs <docs dirs> --inventory <dirs>`
If the project has no tests, say so, restrict yourself to Tier 1 moves that are provably equivalent, and let the literal
inventory and link check carry the proof (or ask to add a characterization check).

**2 · Map existing owners.** Find where the project already centralizes things (constants, config, theme/tokens, enums,
schemas, message catalogs, glossary, shared components, central docs). New owners follow the same conventions and locations.

**3 · Scan.** `scripts/scan.py <paths> --top 40` finds repeated regions, literals, vocabularies, sentences, definitions,
table schemas, near-duplicate files and files that change together. Then do a **read-through** for what a script cannot see:
the same rule in different words, the same concept under different names (lens questions in `references/judging.md`).

**4 · Judge.** Run each candidate through the five tests (same concept · same reason to change · clear slots · simpler after ·
safe and reversible). Classify: **Tier 1** mechanical and verifiable · **Tier 2** needs a decision (copies disagree, public
surface, behaviour could shift) · **Tier 3** leave alone, with the reason. Use the opportunity catalog (`references/catalog.md`, AC-1 to AC-14).

**5 · Plan.** Write the ledger (`references/report.md`): id · concept · owner (existing or new, path) · concrete sites · move ·
risk · verification. Show it before applying when the user asked for a report or when Tier 2 items exist.

**6 · Apply, one item at a time.** (a) create or extend the owner, touching no concrete yet; (b) convert concrete sites so they
fill the slots **and carry an explicit reference to the owner**; (c) remove the restatements; (d) fix imports, links, anchors; (e) run
`scripts/verify.py compare --baseline .ac/base.json`, for docs also `scripts/verify.py refs --owner <owner file> --scope <docs dirs>`, and the project's own checks; (f) tick the ledger, or revert the item and record why.
When copies had **diverged**, do not pick a winner silently: surface the difference and ask (Tier 2).

**7 · Measure.** Re-run `scan.py`; compare the before/after counts and the "places to edit per decision" for the items done.

**8 · Report.** Done, skipped (Tier 3 with reasons), asked, divergences found, metrics, next candidates.

## Modes

| mode | does |
|---|---|
| `/ac scan [paths]` | steps 0–5 only: find, judge, plan; edits nothing |
| `/ac apply [paths\|ids]` | the full workflow; applies Tier 1 with verification, asks before Tier 2 |
| `/ac check [paths]` | after others have edited: re-scan, and confirm concretes still fill (not restate) their owners and still reference them (`verify.py refs`) |

## Acceptance bar ("better")

A change qualifies only if at least one holds: one decision now needs fewer edits · a divergence was removed · a concept
gained a single owner · a name now says what the thing is; **and** none of these got worse: readability for the next
maintainer, performance on hot paths, coupling (no new cycles, no god-owner), public surface.

## Resources

| file | read when |
|---|---|
| `references/pattern.md` | the anatomy of an owner and a concrete, the rules, the smells |
| `references/catalog.md` | classifying a candidate (AC-1 to AC-14: signals, move, docs and code forms, risks) |
| `references/judging.md` | the five tests, lens questions, scoring, tiers, divergence handling |
| `references/safety.md` | before touching anything; per-artifact checks; no-go list; no tests available |
| `references/languages.md` | choosing the idiomatic mechanism in the project's language or format (several families) |
| `references/manual-scan.md` | no Python available, or a language the scripts cover poorly |
| `assets/templates/` | writing an owner, a concrete, or the ledger |
| `references/report.md` | the ledger and the final report |
| `scripts/scan.py` | step 3 (`--help` for options; output is evidence, not verdicts) |
| `scripts/verify.py` | steps 1 and 6 (`baseline`, `compare`, and `refs` for the docs traceability rule) |
| `examples/docs-before-after.md`, `examples/code-before-after.md` | what a good AC change looks like (code in five languages, all compiled and run), and what not to abstract |

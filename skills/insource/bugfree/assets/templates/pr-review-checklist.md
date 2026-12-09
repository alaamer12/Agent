# Bugfree PR review checklist

Language-neutral. Reviewers check **helper names (or scenario keys)**, not edge cases. Names in `[brackets]` are examples; use your project's. Equivalents per language: `references/language-notes.md`.

## Leaks (outside owner folders)
- [ ] No new case-folding or trimming of text (`[toLowerCase]`, `[.lower()]`, `[strings.ToLower]`, `[trim]`/`[strip]`), **including on constants and enums**. Use the text/code helper.
- [ ] No new missing-value fallbacks inline (`[?? "—"]`, `[or "-"]`, `[|| 0]`). Use the formatter / placeholder.
- [ ] No new number parsing on external input (`[parseFloat]`, `[float()]`, `[strconv.ParseFloat]`). Use the parser primitive.
- [ ] No new inline rounding/formatting (`[toFixed]`, `[round()]`, `[%.2f]`, `[toLocaleString]`). Use the formatter or a profile key.
- [ ] No new inline plural logic (`[n === 1 ? ...]`).
- [ ] No new clock reads or date parsing in feature/helper logic (`[Date.now]`, `[time.time]`, `[time.Now]`). Inject `now`.
- [ ] No new presence chains (`[x === null || x === ""]`, `[if not x]`). Use the presence helpers.
- [ ] No copy-pasted visual micro-blocks (line clamp, focus ring). Use the mixin/token.

## Rules hidden in small code
- [ ] An expression with units/precision/overflow/currency has a **named** function (private/local if used once).
- [ ] A code or identifier that crosses stages (locale, currency, status, slug) is formed by its owner helper in every stage.

## Layers
- [ ] Each new or changed file belongs to **one** layer (conventions / primitives / shorthands / business, or your equivalents); no file mixes a primitive with a business function.
- [ ] Product wording, thresholds and policy live in the business layer; the mechanism they call is generic.
- [ ] Imports point only downward; the layer check (import-linter / lint rule) passes.

## Reuse
- [ ] I searched for an existing helper or profile before adding code.
- [ ] If one nearly fit, I extended it rather than forking it.

## New or changed helper
- [ ] Named for the business (not for the mechanics), in the project's style.
- [ ] Contract written (doc comment + registry entry).
- [ ] Right layer; no upward import.
- [ ] Total over values; configuration validated at startup.
- [ ] Return shape justified (placeholder / absent / outcome).
- [ ] Edge-battery tests added; golden vectors updated if shared.
- [ ] **Behavior changes for existing call sites are listed in the PR description.**

## Notation profiles (if used)
- [ ] New scenario = new row, keyed by business meaning (not by look or UI spot).
- [ ] No call site passes raw options or overrides profile fields.
- [ ] The shared table and vectors are updated for every consumer.

## Boundaries
- [ ] Omitted / null / empty handled per the registry at every new API boundary.
- [ ] Other consumers (clients, services, jobs) checked for the same semantics.

## Escape hatches
- [ ] Every `bugfree-allow` has a reason I agree with.

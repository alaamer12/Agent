---
name: bugfree
state: stable
last_updated_at: 2026/12/17
description: Bugfree is a language-agnostic defensive coding discipline that removes a class of silent bugs by making every micro-decision (trim/case-fold, null vs empty vs omitted, number/date/money formatting, plurals, fallback glyphs, canonical forms of codes, "stale vs missing", formulas with a rule) exactly once in a named single-origin helper, or one engine plus a table of business-scenario profiles, instead of inline in many files. Use whenever the user mentions "bugfree", or when writing, reviewing, refactoring or auditing code in ANY language that repeats small operations inline (trim/lower, parseFloat/float(), toFixed/round, clock reads, `x == null || x == ""`, manual plurals), when logic must be shared between files, services, apps or platforms, when null/empty/omitted semantics are unclear, or when designing format/normalize helpers or business functions like formatNAV. Trigger even without the word "bugfree" when the user describes drift ("file A does it differently than file B").
specialized: none
argument-hint: "[write|review|audit|adopt|share|profiles|boundary|explain] [target]"

---

# Bugfree

**Core idea:** every time code touches a value, someone makes a micro-decision (is it empty? how is it rounded? what form is this code in? what does "today" mean?). If each file decides privately, decisions eventually disagree and the result is a subtle production bug that types and happy-path tests do not catch. Bugfree pulls each decision into **one named definition**, so the project agrees with itself.

Bugfree is not shame about a language or its syntax. `lower()`, `== null` and `+` are fine; they just appear in one place when they carry a rule.

> **Standing notes.**
> 1. **The name is what fits the business, not what this skill says.** Every name here (`isBlank`, `formatNAV`, `UNKNOWN`, layer names like "primitive/shorthand/business", folder names) is an example. Use the project's vocabulary and style; never rename what the user chose.
> 2. Options in `[brackets]` are illustrative, not a closed menu. A hybrid or unlisted approach is always acceptable. Language is never mandated: examples appear in several (TypeScript, Python, Go, Kotlin, Swift, Rust, Ruby, C#).

## The doctrine (the author's; treat as authoritative)

1. **Wrap rules, not syntax.** A one-line operation that encodes a convention gets a helper. Even case-folding a *constant* does, because a code's form crosses stages (`"en"` vs `"EN"`).
2. **Convention contracts come first:** what omitted, null, `""`, whitespace, NaN and zero mean. → `references/convention-contracts.md`
3. **Layers with one-way dependencies** (conventions → primitives → shorthands → business) and **one file, one layer**: never mix a primitive and a business function in the same file; use a directory per layer. → `references/layers.md`
4. **One owner per operation.** Fix the helper, fix every consumer.
5. **Total over values, fail-fast over configuration.** Bad data returns a defined result; bad config fails at startup.
6. **Meaning is defined once, in a doc comment at the definition site;** the name is free.
7. **Notation profiles** (the author's extension for business code): few functions per feature plus a **table of named business scenarios** that configure one engine, instead of a function per scenario. → `references/notation-profiles.md`
8. **Audit for leaks** with a guard captured from the language itself, not a hard-coded list. → `references/guard-script-spec.md`

**Recommended extensions** (offer; the user decides): discriminated outcomes, lint enforcement, golden vectors for parity between implementations, injected clock/locale.

## Choose the mode

| Situation | Mode | Read |
|---|---|---|
| Writing code that touches values | **Write** | `references/catalog.md`, `references/helper-design.md` |
| Reviewing a diff or file | **Review** | `references/audit-and-enforcement.md`, `assets/templates/pr-review-checklist.md` |
| "Find the inconsistencies" in a repo | **Audit** | `references/guard-script-spec.md` (a procedure you carry out in the project's language) |
| Introducing Bugfree to existing code | **Adopt** | `references/adoption-and-migration.md` |
| Several consumers share logic (apps, services, jobs, platforms) | **Share** | `references/cross-platform.md` |
| Many numeric/display scenarios | **Profiles** | `references/notation-profiles.md`, `examples/07-notation-profiles.md` |
| Deciding whether to wrap | **Boundary** | `references/when-not-to-wrap.md`, `examples/06-constants-and-one-time-formulas.md` |
| Explaining Bugfree | **Explain** | `references/philosophy.md`, `examples/` |

## Core workflow (Write mode)

1. **Spot the decision.** Two tests: *could two reasonable developers implement it differently?* and *does the value's form cross stages (storage, transport, UI)?* Yes to either means one definition. Do not ask "is it trivial?".
2. **Search before creating.** Reuse or extend an existing helper or profile.
3. **Pick the shape:** a primitive/helper, a business function, a named private function (a formula used once), or a **profile row** (three or more scenarios sharing an engine).
4. **Settle the contract before code** (`assets/templates/helper-contract.md`): input domain, output for every edge input, what is not handled. Ask the user when it is a product decision.
5. **Implement:** total over values, pure (inject clock, locale, timezone), dependencies only downward.
6. **Test the edge battery** and, for anything shared, golden vectors. Mutation-check once (break it; a test must fail).
7. **Record the convention** in the registry (`assets/templates/CONTRACTS.md`).
8. **Call sites state intent:** `formatNAV(x)` or `metric.format(x, "fund_nav")`, never the mechanics.

## Tooling: ask, do not assume

Detect the language(s) and tools the repo already uses, then choose enforcement (`references/audit-and-enforcement.md`). Know the limits: Ruff's banned-api cannot match methods like `s.lower()`; Pylint's bad-builtin matches builtins only; Semgrep and a guard match method calls across languages. Reference implementations: `assets/reference-implementations/{typescript,python}/`.

## Always

- **Surface behavior changes** when unifying call sites; divergence is the bug Bugfree finds.
- **Ask, do not guess,** for product decisions (whose "today", is zero valid, rounding mode, canonical code form).
- **Match the project's language, style and existing owners.**
- **Say what you could not check** (e.g. receiver-blind regex, dynamic access, code you could not see).

## Never

- Never wrap generic operations with no rule (`lengthOf`, `add(a, b)`), but do name a formula or convention even if it is one line or used once (keep it private if the language allows).
- Never put functions from different layers in one file (a `format` file holding both `format_number` and `format_age`), and never let a lower layer import a higher one, or let call sites pass raw options where a profile key will do.
- Never throw on messy *values*; never defer *configuration* errors to render time.
- Never dictate names, layer vocabulary, tools or a single language.

## Bundled resources

- `references/`: philosophy, convention contracts, layers, helper design, catalog, **notation profiles**, **guard-script spec**, audit/enforcement, adoption, sharing across consumers, when-not-to-wrap, language notes (with an equivalence table).
- `assets/templates/`: registry (`CONTRACTS.md`), helper contract, PR checklist, guard config, enforcement configs for ESLint, Ruff, Pylint, Semgrep, golangci-lint, and layer-direction checks (import-linter, ESLint imports).
- `assets/reference-implementations/`: the same helper set, profile engine and tests in TypeScript and Python, one directory per layer, passing shared vectors.
- `assets/fixtures/`: language-neutral golden vectors, profile table and profile vectors.
- `examples/`: seven worked cases (search drift, funds NAV, JSON presence, audit report, sharing logic, constants and formulas, notation profiles).

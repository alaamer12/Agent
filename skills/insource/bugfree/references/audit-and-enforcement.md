# Audit and enforcement

> **Standing note.** Tools, folders and thresholds named here are examples. Use what the project already runs, in its own language. A hybrid or unlisted mechanism is always acceptable.

Discipline that relies on memory decays. This file covers finding leaks, judging them, and making the rule automatic.

## Contents
1. Running an audit
2. Triaging a hit
3. Reporting findings
4. Code-review checklist
5. Automatic enforcement: what each tool can and cannot match
6. Keeping the owner folders clean

## 1. Running an audit

Follow `guard-script-spec.md`: capture the universe by reflection, mine the owner folders, ratify with the user, build the matcher, scan, group by decision, find divergent twins. There is no bundled script on purpose: the procedure is language-neutral and you carry it out in the project's own language.

Before judging leaks, **find the existing owners** (`format*`, `normalize*`, `presence*`, a `present/` folder): the gap between a helper and its non-users is the highest-value list. If a helper `formatNumber` exists, look for inline rounding next to it.

## 2. Triaging a hit

| Verdict | Meaning | Action |
|---|---|---|
| **Leak** | encodes a rule and duplicates or contradicts a helper | replace with the helper; note any behavior change |
| **Missing helper** | encodes a rule, appears more than once, no helper exists | propose a helper (contract first) |
| **Divergent twin** | two copies of one decision that differ | **bug candidate**: report both, decide the contract, unify |
| **Exception** | genuinely no rule, or a deliberate reviewed exception | allow-marker with a reason |
| **Inside owner** | the helper's own implementation | ignore |

Notes:
- "No rule" is rarer than it looks. A case-fold on a constant, a one-line trim, a formula with units are all decisions (`when-not-to-wrap.md`). Do not wave hits through as legit because the code is small.
- Ask for each hit: could two reasonable developers differ? does the value cross stages? what input breaks it (absent, `NaN`, whitespace, Arabic, clock skew)? is it on a money, identity or user-visible path?

Prioritize: (1) divergent twins, (2) money/identity/permissions, (3) user-visible text, (4) internal tooling.

## 3. Reporting findings

Group by **decision**, not by file (`examples/04-audit-report-sample.md`). Per finding: locations, what each copy does, what differs, a concrete failing input, the proposed helper or contract. State what you did **not** check: generated code, other repos, dynamic access, and the regex's receiver-blindness.

## 4. Code-review checklist

Reviewers verify the helper name, not the edge cases. Full list: `assets/templates/pr-review-checklist.md`. Short form:
- [ ] New raw micro-operations outside owner folders (case-fold, trim, parse, format, clock, compare, plural)?
- [ ] Does an existing helper already cover it?
- [ ] New helper: contract documented, total over values, tested on the edge battery, right layer, no upward import?
- [ ] Call sites state intent (a scenario or business name), not mechanics?
- [ ] Registry updated if a convention changed?

## 5. Automatic enforcement: what each tool can and cannot match

The thing to understand before choosing: **different tools match different shapes.** Shipped starting configs are in `assets/templates/enforcement/`.

| Tool | Can match | Cannot match |
|---|---|---|
| `[ESLint no-restricted-syntax / -globals / -properties]` | method calls by name, globals (`parseFloat`), `Date.now` | receiver type |
| `[Ruff flake8-tidy-imports banned-api]` | module-level functions and attributes by qualified name, **through aliases** (`dt.now`) | **methods on values** (`s.lower()`): a `"str.lower"` entry does nothing |
| `[Pylint bad-builtin]` | calls to listed builtins (`float`, `round`) | methods |
| `[Semgrep]` | method-call patterns (`$X.lower(...)`) across many languages | receiver type unless typed metavariables |
| `[golangci-lint forbidigo]` | identifiers by regex (`strings.ToLower`) | (config schema differs between golangci-lint major versions: check yours) |
| `[a generated guard]` | anything the spec describes | receiver type (regex) |

So for Python a practical setup is: Ruff/Pylint for module-level and builtin leaks, plus Semgrep or a guard for methods. Generate those pattern lists from the ratified guarded set so lint and guard never disagree.

Rollout:
1. Ban selected categories everywhere, allow in owner folders (per-file-ignores / ignores / excludes).
2. Start at warning level to measure, then ratchet to error folder by folder.
3. Escape hatch with a mandatory reason, in a form the tool understands, e.g. `eslint-disable-next-line ... -- bugfree-allow: <reason>`; `grep bugfree-allow` lists all for review.
4. CI ratchet: the hit count may only go down (`hits <= baseline`), then `== 0`.
5. Pick only the categories that have bitten the project; do not ban everything at once.
6. Owner folders are the layer directories; the guard's `owners` list is those directories.

## 5b. Enforcing the layer direction

Separately from leaks, enforce that **lower layers never import higher ones**, and that business modules do not import each other. With a directory per layer this is one rule per directory (`layers.md` section 10):

| Ecosystem | Example mechanism | Template |
|---|---|---|
| Python | `[import-linter]` `layers` + `independence` contracts | `assets/templates/enforcement/importlinter.bugfree.ini` |
| TypeScript/JavaScript | `[ESLint no-restricted-imports]` per directory | `assets/templates/enforcement/eslint.layers.mjs` |
| JVM / Go / others | `[ArchUnit]`, `[depguard or go-arch-lint]`, `[dependency-cruiser]`: check each tool's docs | |

A violation is also a review finding: a primitive that needs business knowledge is in the wrong layer, or the business rule should be promoted down as a generic mechanism plus a business-owned parameter.

## 6. Keeping the owner folders clean

- One owner per decision; merge duplicates inside the owner area.
- Owner folders do not import feature code.
- Each helper has a doc comment and tests; the registry lists conventions.
- Periodically list helpers with zero call sites, and decisions with many near-duplicates.

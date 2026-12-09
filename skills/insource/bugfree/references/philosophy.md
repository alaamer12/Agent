# Philosophy: why Bugfree exists

## Contents
1. The observation
2. Anatomy of drift
3. Why types and tests do not catch it
4. Why teams make it worse
5. What Bugfree is and is not
6. The functional flavor (without the dogma)
7. The one test that decides everything

## 1. The observation

Most subtle, hard-to-diagnose production bugs do not come from complex algorithms. They come from tiny everyday micro-operations written inline and repeated inconsistently:

- trimming and lowercasing a search string
- showing a fallback when a number is missing
- pluralizing a count
- marking a bounded count as a floor (`20+`)
- clamping a number, truncating text, parsing a string to a number

Each looks too trivial to wrap in a function. That is exactly why they drift.

## 2. Anatomy of drift

Drift is several developers (or one developer, months apart) making the same decision differently without noticing there was a decision.

| Operation | File A | File B | File C |
|---|---|---|---|
| Normalize search text | `.trim().toLowerCase()` | `.toLowerCase()` (forgot trim) | also collapses spaces, strips diacritics |
| Missing number | renders `0` | renders `""` | renders `-`, and `NaN` leaks as `"NaN"` |
| Bounded count | `"—+"` when unknown | drops the `+`, presents a capped scan as exact | correct |
| Plural | `` `${n} videos` `` ("1 videos") | ternary, correct | ternary, wrong irregular plural |

Every file "works" in isolation. The bug is in the **gap between** them: the same data shows differently on two screens, a search finds a record in one view and not another, a tooltip disagrees with a table cell, web and mobile disagree.

## 3. Why types and tests do not catch it

- Types check shape, not meaning. `NaN` and `Infinity` are `number`. `""` and `null` are both "no value" to a human and different values to a program.
- Tests written on mock data (`count = 5`, ASCII names) never hit `1`, `0`, `"   "`, or Arabic diacritics.
- Code review sees each call site as plausible. No single line is wrong; the *inconsistency* is wrong, and it is invisible in a diff.

## 4. Why teams make it worse

Not every human reaches the same micro-decision. One developer remembers `.trim()`, another never thought about it. The more people and platforms touch a codebase, the more private decisions exist. Bugfree turns "everyone must remember" into "everyone calls the same function".

It matters most in moments like these (none is required for Bugfree to pay off, and none is "the" case):
- **Team growth:** new people copy the nearest example, drift included.
- **A new consumer of the same logic:** a mobile client added to a web app (where the author first felt it), a second service, a batch job, an admin console. All inline decisions must now be re-derived or, with Bugfree, imported.
- **Values crossing stages:** a code lowercased in one stage and stored uppercase in another (`"en"` vs `"EN"`), a number rounded differently in a tooltip and a table.
- **Time:** the same developer six months later is a different decision-maker.

## 5. What Bugfree is and is not

**Is:**
- Turning *decisions* into named, single-origin contracts.
- A hierarchy: conventions → primitives → shorthands → business functions.
- A review shortcut: reviewers check "did they call the right helper", not "did they remember null, NaN, whitespace".
- A blast-radius reducer: fixing the helper fixes every consumer.

**Is not:**
- Shame about the language. `trim()` and `== null` are fine; they live in one place.
- A ban on all primitives. Taken literally ("never use any primitive") the code becomes unreadable. The rule is about operations that encode a rule.
- A framework or library. It is a discipline; the helpers are ordinary functions.

## 6. The functional flavor (without the dogma)

Bugfree nudges toward a functional style because it works well here, but does not require the paradigm:
- helpers are **pure** where possible (same input, same output; inject time/locale instead of reading globals)
- helpers are **total** (defined for every input, no throwing on messy data)
- call sites are **declarative** (state what, not how to guard)
- composition builds upward (`formatFloor` calls `formatNumber`)

Classes, services, and mutation elsewhere in the codebase are untouched.

## 7. The one test that decides everything

> **If two reasonable developers could implement it differently, it needs one definition. If they could not, it does not.**

`array.length` needs none. `trim().toLowerCase()` does (should it collapse inner whitespace? strip diacritics? fold Arabic digits?). "Is NAV empty?" does (missing? zero? not updated today? whose timezone?). Everything in this skill is an application of that sentence.

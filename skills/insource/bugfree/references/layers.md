# Layers: conventions, primitives, shorthands, business

> **Standing note.** The layer *names*, the function names and the folder names below are examples. Use the vocabulary that fits the business and the codebase; three layers or five are equally fine. What is not negotiable is (1) **one file belongs to exactly one layer** and (2) **dependencies point only downward**. A hybrid or unlisted structure is always acceptable.

## Contents
1. The hierarchy
2. The one rule: dependencies point downward
3. One file, one layer: never mix
4. How to decide which layer a function belongs to
5. Worked split of a mixed file
6. What belongs in each layer
7. Domain states
8. Promotion and demotion
9. Folder layout: a directory per layer
10. Enforcing the layers
11. Worked example: NAV
12. When the business layer starts to sprawl
13. Common mistakes

## 1. The hierarchy

```
conventions        what "nothing" means; the one placeholder         presence, UNKNOWN
      ▲
primitives         mechanics of ONE raw kind, no product opinion     to_number, format_number, normalize_text, to_epoch_ms
      ▲
shorthands         domain-agnostic rules composed from primitives    format_floor, plural, text_includes, format_compact
      ▲
business           product wording, thresholds, policy, domain       format_age, format_nav, nav_state, metric profiles
      ▲
call sites         components, hooks, services, screens
```

## 2. The one rule: dependencies point downward

`format_nav` may call `format_number`. `format_number` must never know NAV exists. Lower layers stay reusable and testable without the domain; a domain change cannot silently alter an unrelated screen; fixes propagate up automatically. If a business function needs a rule that is generally useful ("never append `+` to the placeholder"), **promote** the rule down instead of copying it.

## 3. One file, one layer: never mix

**A file (module) belongs to exactly one layer.** Do not put a primitive and a business function in the same file, even when they are "both formatting". A mixed file defeats the layering in three ways:

- **Dependencies become unreadable.** If `format.py` holds `format_number` (primitive) and `format_age` (business), then "primitives never import business" cannot even be stated, let alone checked, because they share a module.
- **Reuse drags policy along.** Another app that wants `format_number` imports a file that also carries your product's "just now / 3mo" wording.
- **Ownership blurs.** A designer who tunes age labels is now editing the file the rounding rules live in.

So: **separate directories per layer, separate files per concern** (section 9), and a check that fails when the direction is violated (section 10). Tests mirror the same split.

## 4. How to decide which layer a function belongs to

Ask in order; the first "yes" decides:

1. **Does it define what a *state* or the *placeholder* means** (absent, blank, `UNKNOWN`)? → **conventions**.
2. **Does it carry product wording, thresholds, policy, or domain knowledge** that a product owner, designer or domain expert would tune ("just now", `3mo`, a 60-second step, "stale after one trading day", a fallback width)? → **business**, even if it looks like a generic utility.
3. **Does it compose primitives into a rule that any product would use unchanged** (`plural`, `format_floor`, `text_includes`, compact notation)? → **shorthand**.
4. **Is it the mechanics of one raw kind** (parse a number, round and group, normalize text, parse an instant) with no product opinion? → **primitive**.

The trap is rule 2. `format_age` *reads* like a formatting utility, but its labels and where they switch are product copy. That makes it business, and the instant parsing it needs is a separate primitive.

The same split applies **inside** a feature: a profile-driven metric formatter is *business* because it owns which scenarios exist and the fallback policy, while the generic renderers it calls (compact, ordinal, timer) are *shorthands* that know nothing about profiles.

## 5. Worked split of a mixed file

A single `format.py` that grew:

```python
# format.py  (MIXED: do not do this)
UNKNOWN = "—"                       # convention
def fixed(n, places): ...           # primitive
def format_number(v): ...           # primitive
def format_decimal(v, places): ...  # primitive
def format_percent(ratio): ...      # shorthand
def format_floor(value, more): ...  # shorthand
def plural(count, word): ...        # shorthand
def format_age(at, now): ...        # BUSINESS: product wording and thresholds
def format_clock_time(at): ...      # primitive (mechanics of an instant)
```

Split by layer and concern (this is what `assets/reference-implementations/` does):

| Function | Layer | New home | Why |
|---|---|---|---|
| `UNKNOWN` | convention | `conventions/placeholder.py` | the project's one "no value" glyph |
| `fixed`, `format_number`, `format_decimal` | primitive | `primitives/number_format.py` | rounding and grouping only |
| `to_epoch_ms`, `format_clock_time` | primitive | `primitives/instant.py` | mechanics of an instant |
| `format_percent`, `format_floor`, `plural` | shorthand | `shorthands/number_labels.py` | reusable by any product |
| `format_age` | business | `business/presentation/age_label.py` | wording and thresholds are product choices |

`format_age` now *imports* `to_epoch_ms` from the primitive layer; nothing in a lower layer imports it.

## 6. What belongs in each layer

| Layer | Knows about | Does not know about | Examples |
|---|---|---|---|
| **Conventions** | states and the placeholder | any kind of data | `is_absent`, `is_blank`, `UNKNOWN` |
| **Primitives** | one raw kind | product wording, thresholds, any domain | `to_number`, `format_decimal`, `normalize_text`, `to_epoch_ms` |
| **Shorthands** | combinations of primitives | the product, the domain | `format_floor`, `plural`, `text_includes`, `format_compact`, `dedup_key` |
| **Business** | product copy, policy, the domain | UI frameworks (ideally) | `format_age`, `format_nav`, `nav_state`, `empty_nav`, metric profiles |

## 7. Domain states

A primitive answers "is there a value?". A business function answers "is there a *usable* value?", which only the domain defines. "Empty NAV means not updated today" is a convention contract for that project; implement it once in the business layer (any name that fits: `empty_nav`, `is_stale_nav`). When a thing can be in several distinct states, prefer a discriminated union over a pile of booleans (extension):

```typescript
type NavState =
  | { kind: "missing" }
  | { kind: "stale"; value: number; asOf: string }
  | { kind: "fresh"; value: number; asOf: string };
```

Questions a domain-state helper must answer explicitly (ask the user in a real project): whose "today" (user's or the entity's timezone), weekends and holidays, whether zero is valid, whether missing counts as empty, and what the clock is (inject `now`).

## 8. Promotion and demotion

- **Promote down** when a rule inside a higher layer is not actually domain-specific (a second product would need it unchanged). Move it, keep the call, delete the copy.
- **Demote up** when a helper started generic but is only ever used with domain assumptions baked in.
- Do not promote *because it might be reused*; promote when a second real use appears.

## 9. Folder layout: a directory per layer

Adapt to the project; do not impose it on a repo that already has owners. The reference implementations use:

```
conventions/        presence, placeholder
primitives/         number, number_format, text, instant
shorthands/         number_labels, text_match, dedup_key, notations
business/
  presentation/     age_label            (product copy for display)
  funds/            nav                  (a domain)
  metrics/          metric               (profile table, dispatch, fallback policy)
tests/              one test file per layer, mirroring the folders
```

Rules of thumb: one concern per file (`number_format`, not `format`); the business layer is split per domain or feature and those sub-modules do not import each other; **display-only formatters may live per app if UI toolkits differ, but rules that decide meaning (normalize, dedup, staleness) live in the shared package**; visual micro-ops (CSS mixins, tokens) get their own owner folder.

## 10. Enforcing the layers

Dependency direction and "no mixing" are checkable. Pick the tool the project already runs (details in `audit-and-enforcement.md`):

- Python: `[import-linter]` with a `layers` contract (and an `independence` contract for the business sub-modules). Template: `assets/templates/enforcement/importlinter.bugfree.ini`.
- TypeScript/JavaScript: `[ESLint no-restricted-imports]` per directory. Template: `assets/templates/enforcement/eslint.layers.mjs`. Alternatives: `[dependency-cruiser]`, `[eslint-plugin-boundaries]`.
- Other ecosystems: `[ArchUnit]` (JVM), `[depguard / go-arch-lint]` (Go), or any import-graph checker; check each tool's current docs for syntax.

The directory-per-layer layout is what makes these rules one line each.

## 11. Worked example: NAV

See `examples/02-funds-nav-three-layers.md`. In outline:

```typescript
// TypeScript: primitives/number.ts, primitives/numberFormat.ts, business/funds/nav.ts
export function toNumber(v: unknown): number | null { /* primitive: one raw kind */ }
export function formatDecimal(v: unknown, places: number): string { /* primitive: rounding + grouping */ }
export const NAV_PLACES = 4;                                   // business: knows what a NAV is
export const formatNAV = (v: unknown) => formatDecimal(v, NAV_PLACES);
```
```python
# Python: primitives/number.py, primitives/number_format.py, business/funds/nav.py
def to_number(v: object) -> float | None: ...
def format_decimal(v: object, places: int) -> str: ...
NAV_PLACES = 4
def format_nav(nav: object) -> str: return format_decimal(nav, NAV_PLACES)
```
```go
// Go: package number, package numberformat, package funds (a package per layer concern)
func ToNumber(v any) (float64, bool)
func FormatDecimal(v any, places int) string
const NavPlaces = 4
func FormatNAV(v any) string { return FormatDecimal(v, NavPlaces) }
```

## 12. When the business layer starts to sprawl

If every scenario becomes its own function (`format_rank`, `format_xp`, `format_axis`, ...), the business layer turns into function hell. Collapse scenarios that share an engine into **one engine plus a table of named business scenarios** (`notation-profiles.md`), with the generic renderers in the shorthand layer and only the profile table, dispatch and fallback policy in business. A thin named function over a profile (`format_nav = lambda v: metric.format(v, "fund_nav")`) is a good hybrid.

## 13. Common mistakes

- **A mixed file** (`format.py` with `format_number` and `format_age`). Split by layer (section 5).
- **Upward import:** `format_number` checking `if is_nav`. Move that branch into the business layer.
- **Business logic in a primitive via a flag:** `format_number(v, nav=True)`. Make `format_nav` or a profile.
- **Policy hidden in a "generic" function:** hard-coded wording or thresholds in a shorthand. Move the wording to business and keep the mechanism generic.
- **Skipping the middle:** every business function reimplementing rounding. Add the shorthand or primitive.
- **One giant `utils`:** the layers are the point; keep directories and files named by meaning.
- **Sibling business modules importing each other:** extract the shared rule down a layer.

# Convention contracts

Convention contracts are the project-wide meanings of *states*. They are more fundamental than value contracts, because every formatter and normalizer is built on top of them.

- **Value contract:** what does this operation return for this input? (`formatNumber(NaN)` returns `"—"`.)
- **Convention contract:** what do these *states* mean across the whole system? (Is omitted the same as `null`? Is `""` the same as `null`? Is `0` a value or "nothing"?)

The idea mirrors a point made in API-design literature: your functions and endpoints must agree on conventions, especially across JSON boundaries where "field omitted", "field null" and "field empty string" look similar and mean different things.

## Contents
1. The state vocabulary
2. Omitted vs null vs empty (wire semantics)
3. Where the vocabulary lives (`presence`)
4. Decide at the boundary, once
5. Numbers: missing vs zero vs invalid
6. Booleans, arrays, objects
7. How to run the decision conversation
8. Recording the contract

## 1. The state vocabulary

Name each distinct state so call sites say which one they mean. A typical set (**the names are what fits your business**, not these):

| State | Typical meaning | Example check |
|---|---|---|
| **absent** | no value at all: `null` or `undefined` | `v == null` (the one deliberate loose equality) |
| **empty** | present but has no content: `""`, `[]`, `{}` | length 0 |
| **blank** | absent, or text that is only whitespace | absent or `trim() === ""` |
| **invalid** | present but not usable: `NaN`, `Infinity`, unparseable date | `!Number.isFinite(v)` |
| **zero** | a real value of 0 (almost never "missing") | `v === 0` |
| **stale / expired** | present but too old (domain state; see `layers.md`) | business function |

Rules of thumb:
- A call site must be able to read *which* meaning it needs. `isBlank(name)` vs `isAbsent(name)` is a deliberate difference, not an accident.
- Do not collapse states to be convenient. `null` shown as `0` hides missing data behind a believable number. That is the most expensive collapse (see money).

## 2. Omitted vs null vs empty (wire semantics)

When data crosses a boundary (JSON, a mobile client, another service) three inputs look alike:

| Input | One common convention (PATCH-style updates) |
|---|---|
| field **omitted** | "do not change" |
| field **`null`** | "clear it / unknown" |
| field **`""`** | "set to empty string" |

Other projects collapse them (`""` and `null` both mean "none"). Either can be correct. What is **incorrect** is each endpoint or client choosing privately. Decide once, write it down, and implement it in one place (see section 3).

Checklist when designing or reviewing a boundary:
- Does the server distinguish omitted from `null`? Does the client serializer (some drop `undefined`, some emit `null`)?
- On read: does a missing column come back as `null`, omitted, or `""`?
- On write: can a client intentionally clear a field? How?
- Do query parameters differ (`?q=` vs absent `q`)?
- Does the mobile JSON decoder treat omitted and `null` the same as the web one? (Often not: strongly typed decoders make this explicit.)

## 3. Where the vocabulary lives

One file is the only place allowed to decide what "nothing" means. Everything above it calls these instead of re-deciding. Reference implementations: `assets/reference-implementations/{typescript,python}/**/conventions/presence.*` and `placeholder.*` (the placeholder is a convention too, so it gets its own file).

```ts
// The only file allowed to decide what "nothing" means.
export const isAbsent = (v: unknown): v is null | undefined => v == null;
export const isBlank  = (v: unknown): boolean =>
  isAbsent(v) || (typeof v === "string" && v.trim() === "");
```

Note the deliberate `== null`: Bugfree is not ashamed of the syntax; it appears once.

The same file in other languages (names are examples):

```python
# Python: beware `if not x`, which collapses None, "", 0, False and []
def is_absent(v): return v is None
def is_blank(v): return is_absent(v) or (isinstance(v, str) and v.strip() == "")
```
```go
// Go: zero values cannot say "missing"; use pointers or a wrapper where it matters
func IsBlank(s *string) bool { return s == nil || strings.TrimSpace(*s) == "" }
```
```kotlin
// Kotlin: the stdlib has isNullOrBlank/isNullOrEmpty; wrap them only if your
// project's meaning differs, and then say so in the doc comment
fun isBlank(v: String?): Boolean = v == null || v.isBlank()
```

Add distinct helpers only for distinct meanings the project really uses (`isEmpty`, `isPresent`, `orDefault`). Do not add helpers speculatively.

## 4. Decide at the boundary, once

Normalize messy external input at the edge (request parser, API client, storage reader), then let internal code rely on the normalized shape. Otherwise every internal function re-defends against every possible shape.

- Edge: parse JSON into the canonical shape using the presence helpers (`""` becomes `null` for fields where the contract says so).
- Inside: types express the canonical shape; helpers still stay total (defense in depth for data that bypasses the edge).
- Outputs: serialize through one function so omitted/null is produced consistently.

## 5. Numbers: missing vs zero vs invalid

- `null`/`undefined` (missing), `NaN`/`Infinity` (invalid computation), and `0` (real zero) are three different things.
- Never show missing as `0`. A fund with unknown NAV shown as `0.00` reads as "worthless", not "unknown".
- Typed as `number` does not exclude `NaN`/`Infinity`. Guard with `Number.isFinite`, not `typeof`.
- Lenient parsers exist in every language and disagree with each other: JS `parseFloat("12.5abc")` is `12.5`, `Number("")` is `0`, `Number("0x10")` is `16`; Python `float("1_000")` is `1000.0`, `float("nan")` is NaN, `float("\u0661\u0662")` is `12.0`, and `True` is an `int`. A single `to_number`-style primitive decides all of this once, with one strict grammar. The shipped implementations (`assets/reference-implementations/`) use the same regex in both languages for exactly this reason, and the golden vectors fail if they drift.

## 6. Booleans, arrays, objects

- Boolean-ish inputs (`"true"`, `"1"`, `1`, `"yes"`, absent): one `toBoolean`/parsing helper, and decide what absent means (false? unknown?).
- Empty array vs absent array: usually should be the same for display, different for updates ("clear list" vs "leave unchanged").
- Empty object `{}` vs `null`: decide, especially for settings/preferences payloads.

## 7. How to run the decision conversation

When a convention is not already established, do not guess silently:
1. State the ambiguity in one sentence with a concrete input ("omitted vs `null` for `description`").
2. Offer the two or three realistic conventions and what each costs.
3. Recommend one with a reason, and ask the user to confirm if it is a product decision (money, legal, user-visible semantics).
4. Record the answer in the registry (section 8).

## 8. Recording the contract

Keep a short registry, one entry per convention, next to the helpers: `assets/templates/CONTRACTS.md`. Each entry: the question, the answer, the owning function, a one-line example. Teammates should be able to find the answer without reading source.

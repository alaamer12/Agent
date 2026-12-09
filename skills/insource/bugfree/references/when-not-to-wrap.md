# When to wrap and when not to (the cost boundary)

> **Standing note.** Bracketed items and names below are examples. The right helper name is the one that fits the business, not the one this skill happens to print. A hybrid or unlisted approach is always acceptable.

Taken literally, "never use a primitive" makes code unreadable. Bugfree wraps **rules**, not syntax. But a rule can hide in one line, in a constant, or in arithmetic, so the boundary is subtler than "is it trivial?".

## Contents
1. The two tests
2. What triggers a wrapper (none of these is "a mobile port")
3. Cases that look too small to wrap: constants and arithmetic
4. Do NOT wrap
5. Gray zone
6. Signs of over-engineering
7. If the user wants more or less wrapping

## 1. The two tests

1. **Two-developer test:** if two reasonable developers could implement it differently, it needs one definition.
2. **Stage-crossing test:** will the value (or its *form*) cross a stage boundary: storage, transport, cache, URL, UI, logs, another service? If yes, every stage must agree on the form, so the form needs one owner, even when the operation looks trivial.

## 2. What triggers a wrapper

Any one is enough. None of them requires a second platform.

- The operation **encodes a rule or convention**, even in one line.
- It appears (or plausibly will appear) in **more than one place**: more files, more authors, more months. A single codebase with a single developer drifts too, because the person six months later is a different decision-maker.
- The value **crosses stages** (database, API, cache, UI) and each stage could form it differently.
- It has **edge cases** (null, empty, NaN, locale, overflow, timezone).
- It sits on a **money, identity, permission or user-visible** path.
- A **second consumer** exists or will exist: another app, a service, a batch job, a report, another team. (A mobile client is one example of this; it is the origin story of Bugfree, not its only trigger.)

## 3. Cases that look too small to wrap

### 3.1 Case-folding a constant IS a decision
`kind.toLowerCase()` to build a CSS class from an enum looks harmless. Now consider i18n codes: a locale `"en"` lowercased in one stage, stored as `"EN"` by another, compared by a third. Nothing in the pipeline is wrong in isolation; the *canonical form* of the code was never owned. So even for constants, wrap the case-fold in a named function (call it `lowercase()`, `canonicalLocale()`, `localeCode()`: whichever fits your business) so every stage produces and compares the same form, and so the fold is locale-invariant (Turkish dotless i) in one place.

Choose the specificity that fits: a generic project-wide `lowercase` for "our canonical lowercase", or business-specific helpers (`localeCode`, `currencyCode`, `statusClass`) that call it. Both are fine; what is not fine is each stage calling the language primitive on its own.

### 3.2 Arithmetic: it depends on whether the expression carries a rule

`a + b` can be right inline or wrong inline.

- **Generic arithmetic with no rule** (`i + 1`, adding two validated counters): leave it. A wrapper named `add()` carries no business meaning; it would only be noise. Do not create it.
- **A formula or an expression with a rule** (a unit, a precision, overflow behavior, currency, an ordering that matters): give it a **named** function after the *business meaning*, even if its body is `a + b` and even if it is used once. The name documents intent and is where the edge cases will live.
- **Used once?** Keep it private to its caller if the language allows, so the public surface does not grow. Promote it when a second use appears.

```python
# Python: a one-time formula as a nested private function
def calculate_logarithmic(values):
    def calculate_reversed_value(a, b):      # named for the business step, not for "+"
        return a + b
    return [calculate_reversed_value(v, offset) for v in values]
```
```typescript
// TypeScript: inner function, same idea
function calculateLogarithmic(values: number[], offset: number): number[] {
  const calculateReversedValue = (a: number, b: number) => a + b;
  return values.map(v => calculateReversedValue(v, offset));
}
```
```go
// Go: an unexported function or a local closure
func calculateLogarithmic(values []float64, offset float64) []float64 {
	calculateReversedValue := func(a, b float64) float64 { return a + b }
	out := make([]float64, len(values))
	for i, v := range values { out[i] = calculateReversedValue(v, offset) }
	return out
}
```
```kotlin
// Kotlin: local function (or `private fun` at file/class level)
fun calculateLogarithmic(values: List<Double>, offset: Double): List<Double> {
    fun calculateReversedValue(a: Double, b: Double) = a + b
    return values.map { calculateReversedValue(it, offset) }
}
```
```rust
// Rust: nested fn is private to the enclosing function
fn calculate_logarithmic(values: &[f64], offset: f64) -> Vec<f64> {
    fn calculate_reversed_value(a: f64, b: f64) -> f64 { a + b }
    values.iter().map(|v| calculate_reversed_value(*v, offset)).collect()
}
```

Arithmetic on money, quantities with units, or values near overflow is nearly always a rule: name it (`add_money`, `multiply_nav`, `allocate`).

## 4. Do NOT wrap

| Code | Why not |
|---|---|
| `array.length`, `len(xs)` | no decision; one meaning |
| `if (!flag)` where `flag` is a boolean | no presence ambiguity |
| `i + 1`, loop counters | no rule |
| `lengthOf(x)`, `add(a, b)` | a rename with no convention and no business meaning |
| One-off throwaway script or migration to be deleted | cost exceeds value |
| Test assertions that spell out the expected literal | tests should show the expected text |

A thin wrapper is **not** a pass-through when its name carries a convention (`lowercase` = project-canonical, locale-invariant; `UNKNOWN` = the one placeholder). A pass-through is a rename that adds nothing a reader or a future change needs.

## 5. Gray zone

Ask in order; the first strong "yes" decides:
1. Money, identity, permissions, user-visible text, or a value that crosses stages? Wrap.
2. The same operation in two or more places, or plausibly soon (another file, author, consumer)? Wrap.
3. A neighbor case already has a helper? Wrap for consistency.
4. One line that encodes a convention? Wrap anyway.
5. A formula used once? A **named private** function.
6. Would the wrapper hide intent instead of revealing it? Do not wrap; choose a better name or leave it.
7. Indexing that can hit an empty collection (`xs[0]`, `xs.first`)? That is an empty-case decision; consider `first(xs)` with a defined result.

## 6. Signs of over-engineering

- Helpers with a generic name and no rule (`add`, `lengthOf`).
- Option bags chosen per call site for hypothetical callers (see `notation-profiles.md` for the disciplined alternative).
- Reviewers asking "what does this actually do?" because the name is vague.
- A helper named after its implementation (`trimThenLower`) rather than the business meaning.

## 7. If the user wants more or less wrapping

Explain the boundary once, briefly, and ask which decisions have actually bitten them. Then follow their direction. The project owns its taste; keep helpers meaningful.

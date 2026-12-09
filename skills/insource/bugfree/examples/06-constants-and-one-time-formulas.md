# Example 6: Two cases that look too small to wrap

> Names are examples; choose names that fit your business.

## Case A: lowercasing a *constant*

"It's only an enum, nothing can go wrong." Follow the value through the pipeline:

```typescript
// stage 1: UI builds a CSS class                 className = `lang-${locale.toLowerCase()}`
// stage 2: API client sends the user's locale    { locale: "EN" }          (from a settings screen)
// stage 3: service stores it                     INSERT ... locale = 'EN'   (nobody lowercased)
// stage 4: cache key built from a constant       `feed:${"en"}`
// stage 5: comparison                            row.locale === "en"        -> false
```

Every stage is individually reasonable. The pipeline disagrees because the **canonical form of the code was never owned**, and the constant case-fold in stage 1 is exactly the kind of line a teammate copies.

Own it:

```typescript
// TypeScript: the name fits the business; the form is defined once
/** Project-canonical lowercase: Unicode lowercase, locale-INVARIANT (no Turkish dotless i). */
export const lowercase = (s: string): string => s.toLowerCase();
/** Locale codes are stored, cached and compared in this form: lowercase, "-" separator. */
export const localeCode = (s: string): string => lowercase(s.trim()).replace(/_/g, "-");
```
```python
# Python
def lowercase(s: str) -> str:
    """Project-canonical lowercase (str.lower is locale-invariant in Python)."""
    return s.lower()

def locale_code(s: str) -> str:
    """Stored, cached and compared in this form: lowercase, '-' separator."""
    return lowercase(s.strip()).replace("_", "-")
```
```go
// Go
func Lowercase(s string) string { return strings.ToLower(s) }
func LocaleCode(s string) string { return strings.ReplaceAll(Lowercase(strings.TrimSpace(s)), "_", "-") }
```

Every stage now calls `localeCode(...)` (writes, cache keys, comparisons, CSS class). `lowercase` alone is not a "pass-through": its name carries the project's convention and gives the locale-invariance a single home.

## Case B: `a + b` that is actually a formula

Not every addition is a decision:

- `i + 1` or adding two validated counters: leave it. A wrapper called `add()` has no business meaning.
- A step of a business formula (units, precision, overflow, ordering): **name it after the business step**, even if the body is `a + b` and it is used once.

When it is used once and the language allows it, keep it **private to its caller**:

```python
# Python: nested, private, named for the business step
def calculate_logarithmic(values, offset):
    def calculate_reversed_value(a, b):
        return a + b                      # the rule's home: units/overflow/rounding go here later
    return [calculate_reversed_value(v, offset) for v in values]
```
```typescript
// TypeScript
function calculateLogarithmic(values: number[], offset: number): number[] {
  const calculateReversedValue = (a: number, b: number) => a + b;
  return values.map(v => calculateReversedValue(v, offset));
}
```
```go
// Go: unexported function or local closure
func calculateLogarithmic(values []float64, offset float64) []float64 {
	calculateReversedValue := func(a, b float64) float64 { return a + b }
	out := make([]float64, len(values))
	for i, v := range values { out[i] = calculateReversedValue(v, offset) }
	return out
}
```

When a second function needs the same step, promote it out of the nested scope (and now it is a shared, tested helper). If the arithmetic is money (`add_money`), units, or near overflow, it is a rule from day one: name and own it immediately.

## The rule both cases illustrate

Do not ask "is this trivial?". Ask "does this carry a rule, or does its *form* cross stages?" (`references/when-not-to-wrap.md`).

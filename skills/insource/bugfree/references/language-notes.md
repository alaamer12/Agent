# Language notes and the equivalence table

> **Standing note.** The ideas are language-agnostic; code in this skill appears in several languages on purpose. Tables list examples, not a closed set; a language or API not listed is equally valid. Names are the project's choice.

## Contents
1. Equivalence table: one decision, many spellings
2. Per-language traps
3. Choosing tooling per ecosystem

## 1. Equivalence table: one decision, many spellings

Use this to recognize a leak in any language and to build the guard (`guard-script-spec.md`).

| Decision | JavaScript/TypeScript | Python | Go | Kotlin/Java | Swift | Ruby | C# | Rust |
|---|---|---|---|---|---|---|---|---|
| trim | `trim()` | `strip()` | `strings.TrimSpace` | `trim()` | `trimmingCharacters(in:)` | `strip` | `Trim()` | `trim()` |
| case-fold | `toLowerCase()` | `lower()` / `casefold()` | `strings.ToLower` | `lowercase()` / `toLowerCase()` | `lowercased()` | `downcase` | `ToLowerInvariant()` | `to_lowercase()` |
| Unicode normalize | `normalize()` | `unicodedata.normalize` | `x/text/unicode/norm` | `Normalizer` | `precomposedStringWithCanonicalMapping` | `unicode_normalize` | `Normalize()` | `unicode-normalization` crate |
| parse number | `parseFloat`, `Number()` | `float()`, `int()` | `strconv.ParseFloat` | `toDouble()` | `Double(_:)` | `to_f`, `Float()` | `double.Parse` | `str::parse::<f64>()` |
| fixed decimals | `toFixed`, `Intl.NumberFormat` | `round`, `format()` | `fmt.Sprintf("%.2f")` | `String.format` | `NumberFormatter` | `round`, `format` | `ToString("F2")` | `format!("{:.2}")` |
| clock read | `Date.now()` | `time.time()`, `datetime.now()` | `time.Now()` | `System.currentTimeMillis()` | `Date()` | `Time.now` | `DateTime.Now` | `SystemTime::now()` |
| parse date | `Date.parse` | `fromisoformat`, `strptime` | `time.Parse` | `LocalDate.parse` | `ISO8601DateFormatter` | `Time.parse` | `DateTime.Parse` | `chrono` |
| compare/sort text | `localeCompare`, `.sort()` | `sorted()`, `locale` | `strings.Compare`, `sort` | `compareTo`, `Collator` | `localizedCompare` | `<=>` | `string.Compare` | `cmp`, `sort` |
| presence | `== null`, `??`, `\|\|` | `is None`, `or` | `== nil`, zero value | `?:`, `isNullOrBlank` | `??`, `nil` | `nil?`, `\|\|` | `??`, `string.IsNullOrWhiteSpace` | `Option` |

Capturing these names *programmatically* (instead of from a table like this one) is the guard's Step 1.

## 2. Per-language traps

- **JavaScript/TypeScript:** `NaN`/`Infinity` are `number`; `Number("")` is `0`; `Number("0x10")` is `16`; date-only ISO strings parse as UTC; default `.sort()` is lexicographic; `Intl` objects: build once with a fixed locale; `== null` is the one acceptable loose equality (isolate it).
- **Python:** `if not x` collapses `None`, `""`, `0`, `False`, `[]`; `True` is an `int`; `float("1_000")`, `float("nan")` and `float` on Arabic-Indic digits succeed; `round()` is banker's rounding (`round(2.5)` is `2`) and `round(1.005, 2)` is `1.0`; `datetime.utcnow()` is naive; use `casefold()` for matching and `Decimal` for money.
- **Go:** zero values cannot express "missing" (use pointers/wrappers); `strings.ToLower` is not full Unicode normalization; `time.Now()` scattered is untestable (inject a `Clock`); `strconv.ParseFloat` accepts `inf`/`nan` spellings.
- **Kotlin/Java:** nullable types make absence explicit; `lowercase()` is locale-invariant but legacy `toLowerCase()` is locale-sensitive; `BigDecimal` + `RoundingMode` for money; inject `java.time.Clock`. Kotlin extension functions are not members, so reflection over `String` misses them.
- **Swift:** `Codable` distinguishes a missing key from `null` only if you decode it explicitly, and synthesized encoding omits `nil` (a frequent web/mobile mismatch); `NumberFormatter` is mutable and costly, create once.
- **Ruby:** many calls have no parentheses (`s.strip.downcase`), so the guard's regex must not require `(`; `Float("")` raises while `"".to_f` is `0.0`.
- **C#:** `ToLower()` is culture-sensitive, prefer `ToLowerInvariant()`; `decimal` for money; `TimeProvider` for the clock.
- **Rust:** `Option`/`Result` make absence and failure explicit; no runtime reflection, so capture API names from docs/rustdoc JSON.
- **SQL:** `NULL = NULL` is unknown; `COALESCE(x, '')` collapses states; normalization must match the application's, or live in exactly one place (a stored normalized column).
- **CSS/SCSS:** mixins and tokens for multi-property tricks (line clamp) and values (colors, spacing); never copy-paste blocks.
- **Vue/React/templates:** do not inline formatting in templates; call helpers or a small presentational component; a hook composes helpers, it does not re-decide.

## 3. Choosing tooling per ecosystem

Ask the user which ecosystem and tools they already run; do not assume one. Example options: `[ESLint no-restricted-syntax]`, `[Ruff banned-api + Semgrep]`, `[Pylint with a custom checker]`, `[golangci-lint forbidigo]`, `[a generated Semgrep rule]`, `[a plain guard script from guard-script-spec.md]`. See `audit-and-enforcement.md` for what each can and cannot match.

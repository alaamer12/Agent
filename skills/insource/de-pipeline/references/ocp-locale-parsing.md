# OCP Multi-Locale & Multi-Script Parsing

Hardcoding English keywords (`"week"`, `"negotiable"`), Arabic-Indic digit loops, or currency symbols inside normalizers breaks as soon as a new source arrives in another script, dialect, or regional convention.

Under `de-pipeline`, **the normalization engine is locale-agnostic**, and all language rules live in declarative Open/Closed **Language Packs**.

---

## 1. Universal Normalization Primitives (Tier 1 Base)

Keep exactly **one** codebase owner for script-universal preprocessing:
- **Digit conversion (`ToAsciiDigits`):** Convert *any* Unicode decimal digit (`UnicodeCategory.DecimalDigitNumber`, via runtime `GetDecimalDigitValue` — covering Arabic-Indic `٠-٩`, Extended/Persian `۰-۹`, Devanagari, Thai, Bengali, Fullwidth, etc.) using a zero-allocation fast path for pure ASCII inputs.
- **BiDi & Invisible Control Stripping:** Remove `LRM`/`RLM`/`LRE`/`RLE`/`PDF`/`BOM` marks cleanly before pattern parsing.
- **Unicode Diacritic & Orthographic Folding:** Decompose (`FormKD`), drop `NonSpacingMark`s, map language-neutral compatibility folds (e.g. `ß -> ss`, `ø -> o`, `ł -> l`), and recompose (`FormC`).
- **Culture-Invariant Comparisons:** Never rely on thread-local `ToLower()` (the Turkish-I bug `'I'.ToLower("tr-TR") -> 'ı'`) for canonical keys, enum matching, or currency codes (`en-US` / invariant lowercase only).

---

## 2. The Open/Closed Language Pack Tree

Model languages as immutable packs resolved along a **cycle-safe BCP-47 fallback chain** (e.g., `[de-DE -> de -> en -> root]` or `[es-MX -> es -> en -> root]`), merged via immutable pack registration:

- **`[CharacterReplacements]` & `[StripCharacters]`:** Language-specific orthographic rules (e.g., ligature or diacritic replacements, formatting joiners/separators).
- **`[Vocabularies]`:** Categorized matching lists (`[QualitativeDescriptor]`, `[HourlyMarker]`, `[MonthlyMarker]`, `[RecurringMarker]`, `[ZeroCountMarker]`, `[QualitativeTier]`, `[PlaceholderMarker]`, `[OpenRangeMarker]`, `[BenignUppercaseToken]`).
- **`[CurrencyTokens]`:** Localized names/symbols mapped cleanly to validated 3-letter currency codes (`"$"` -> `USD`, `"€"` -> `EUR`, `"£"` -> `GBP`, `"¥"` -> `JPY`).
- **`[LexicalNumberRules]`:** Longest-match-first lexical rules distinguishing whole-word vs. substring phrases (e.g., singular/dual/plural word forms).
- **`[UnitConversionScales]`:** `(Multiplier, Divisor, RoundingMode)` unit rules avoiding binary/decimal division drift (`amount / 24` via exact divisor rather than approximate float multipliers).
- **`[DisplayLabels]`:** UI/schema display labels keyed by opaque `[display label key]` tokens.

---

## 3. Source Coupling & Testing Rule

1. Production builds ship only actively required built-in packs (e.g., `[root]`, `[en]`, plus the active regional locales).
2. Sources requiring specialized terminology or extra languages contribute their own language packs via their descriptor without touching the shared dictionary or normalizers.
3. Verify zero leakage by keeping **synthetic/foreign stress test packs strictly inside unit test suites**, proving true OCP extensibility.

# Polymorphic Canonical Value Contracts

Multi-source pipelines lose critical signal when they coerce rich heterogeneous values into a single primitive (`float`, `int`). A fixed price (`$50`), a negotiable budget, a bracketed range (`$100–$250`), and an hourly rate (`$25/hr`) are **not the same mathematical object**.

> **Standing note (`polyglot`):** Field and union variants below (`[CanonicalMoney]`, `[CanonicalQuantity]`, `[CanonicalDuration]`) are illustrative templates; adapt variants to your project's domain measurements.

---

## 1. Preserve Shape Explicitly (Tagged Union / Algebraic Record)

Represent unified domain measurements as **discriminated shapes + canonical fields + provenance**, never bare scalars:

### Example A — Money / Pricing (`[CanonicalMoney]`)
- **Shape:** `[Exact | Range | HourlyRange | Qualitative | Unset]`
- **Amounts:** `MinAmount` (nullable), `MaxAmount` (nullable), `RepresentativeMidpoint` (nullable — derived cleanly only when numeric bounds exist)
- **Unit & Billing:** `CurrencyIso` (validated 3-letter code, **null** when `Unset` / no numeric figure), `BillingUnit` (`[Fixed | Hourly | Monthly | Recurring | Unknown]`)
- **Qualitative Label:** preserves raw descriptor when `Qualitative` (e.g., `"Negotiable"`, `"TBD"`)

### Example B — Quantities / Counts (`[CanonicalQuantity]`)
- **Shape:** `[Exact | CoarseRange | QualitativeBand | Unset]`
- Distinguishes exact integer counts (`12`), coarse buckets (`10–20` or `50+` with nullable upper bound), qualitative tiers (`"High"` / `"Few"`), and missing data cleanly.

### Example C — Durations / Intervals (`[CanonicalDuration]`)
- **Shape:** `[ExactDays | RangeDays | RecurringPeriod | Unset]`
- Converts heterogeneous time units (`hours`, `days`, `weeks`, `months`, `years`) deterministically through unit scale rules (e.g., integer/decimal division avoiding float inaccuracy), while keeping recurring schedules explicitly typed instead of forcing synthetic day counts.

---

## 2. Invariants for Every Canonical Type

1. **Nullability reflects ontology:** Never invent `0` or `""` for `Unset` fields; downstream consumers must see `null` bounds and `Shape == Unset`.
2. **Co-traveling unit metadata:** Currency, unit of measure, and billing cadence travel *inside* the canonical record — never normalize `$250` and `250 EUR` to `"250"` and add them together!
3. **Preserve raw context safely:** Retain a sanitized, bounded `RawSnippet` on lineage/debug surfaces while exposing typed numeric values cleanly to queries.
4. **Pure domain equality & serialization:** Canonical types deserialize through validated converters rejecting corrupt wire tokens deterministically at system boundaries.

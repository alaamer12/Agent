# Canonical Field Contract Specification Template

Use this template when specifying a unified canonical field during `modes/design.md` or `modes/normalize.md`.

---

## 1. Field & Ownership
- **Canonical Field Key:** `<field_key>` (branded/validated identifier)
- **Target Canonical Type:** `<e.g., CanonicalMoney | CanonicalQuantity | CanonicalDuration | Custom>`
- **Activated Heterogeneity Axes:** `[list only axes relevant to this field, e.g., Polymorphic Shapes, Multi-Locale Units]`

---

## 2. Polymorphic Shape Matrix

| Observed Variant | Canonical Shape Tag | Populated Attributes | Aggregate Eligibility |
|---|---|---|---|
| `<Example: "250 USD">` | `Exact` | `Min=250, Max=250, Mid=250, Unit=Fixed, Currency=USD` | Eligible |
| `<Example: "100 - 250 EUR">` | `Range` | `Min=100, Max=250, Mid=175, Unit=Fixed, Currency=EUR` | Eligible |
| `<Example: "Negotiable">` | `Qualitative` | `Min=null, Max=null, QualitativeLabel="Negotiable", Currency=null` | Categorical only (excluded from numeric mean) |
| `<Example: "" / "N/A">` | `Unset` | All numeric/unit fields `null` (`Absent`) | Excluded |
| `<Example: "$100 EUR">` | `Unset` | All numeric/unit fields `null` (`Unrecoverable`, failure code stamped) | **Strictly Quarantined** |

---

## 3. Inference & T→T+1 Drift Rules

- **Baseline `T` Expectations:** Declared per source on its descriptor (`ExpectedShape`, `DefaultCurrency`, `PrimaryLocale`).
- **Accepted `T+1` Drift Recoveries (`InferredDrift`):**
  - Example: `Range -> Exact`, `Exact -> CoarseRange`, `Structural selector -> Text inference`.
- **Rejection Conditions (`Unrecoverable`):**
  - Contradictory currencies/units, negative/zero durations where positive required, unrecognized non-benign currency symbols.

---

## 4. Verification Scenarios (Required Before Done)
- [ ] Nominal per-source inputs (`Valid`)
- [ ] Missing/placeholder inputs (`Absent`, zero drift noise emitted)
- [ ] Upstream `T -> T+1` shift (`InferredDrift` value preserved + drift log emitted)
- [ ] Contradictory/corrupt payload (`Unrecoverable`, `Shape == Unset`, excluded from aggregates)
- [ ] Non-ASCII script / foreign language pack / adversarial long string test

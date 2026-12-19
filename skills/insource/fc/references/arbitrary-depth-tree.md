# Arbitrary-Depth Capability Tree & Coverage Algebra

`fc` treats capabilities as an **arbitrary-depth hierarchy** — never hardcode a fixed 2-level or 3-level structure. A small domain may need 2 levels (`[orders.refunds]`), an analytics platform may use 3 or 4 (`[analytics.pricing.hourly.rate]`), and a complex enterprise suite may reach 5+ (`[billing.invoicing.tax.eu.vat_reverse_charge]`).

> **Standing note (`polyglot`):** Node examples, inheritance flags, and enum labels in `[brackets]` are illustrative patterns; pick names matching your domain.

---

## 1. Path Anatomy (Arbitrary Depth)

Represent capability IDs as validated, dot-delimited lowercase canonical paths (`^[a-z0-9_]+(\.[a-z0-9_]+)*$`):
- **Segments grow naturally:** `path.Segments` yields `["a", "b", ...]`, `path.Parent` trims the last segment, and `path.IsDescendantOf(ancestor)` checks segment-prefix equality (never raw prefix string checks without a `.` boundary — `"order"` must not match `"order_fulfillment"`!).
- **Single source of truth for IDs:** Expose typed/branded `CapabilityId` values (preventing typos) plus canonical catalog constants where features are statically known, while allowing dynamic paths registered by plugins/extensions.

```text
Example 2-level:  payments  ->  payments.split_payouts
Example 4-level:  analytics ->  analytics.economics -> analytics.economics.hourly -> analytics.economics.hourly.overtime_rate
Example 5-level:  catalog   ->  catalog.items -> catalog.items.variants -> catalog.items.variants.localization -> catalog.items.variants.localization.rtl
```

---

## 2. Node Declaration & Artifact Binding

Each node in a provider's manifest carries:
- **`Id` (`CapabilityId`)**
- **`Availability`**: e.g., `[Supported]` | `[Partial]` | `[Unsupported]`
- **`Reason` (nullable / mandatory when not `Supported`)**: concise explanation for humans & logs (e.g., `"API v2 omits itemized tax breakdown"`, `"Updated every 48h instead of hourly"`).
- **`ArtifactBindings` (optional, zero or more)**: concrete code/data coordinates such as `[schema/API field coordinate]`, `[EndpointRef(route)]`, `[WidgetId]`, or `[FilterFacetKey]`.

Why bind artifacts? Because **CI gates can mechanically verify that declared schema columns still exist** and automatically detect orphan UI/DB fields with no capability owner.

---

## 3. Inheritance & Rollup Rules

### Top-Down (Evaluation Fallback)
When evaluating capability `a.b.c` for provider `P`:
1. Look for an exact declaration on `a.b.c` in `P.Manifest`.
2. If absent, walk ancestors upward (`a.b`, then `a`):
   - **Rule A (Restrictive Ceiling):** If an ancestor is declared `Unsupported`, descendants inherit `Unsupported` (unless explicitly overridden for a special sub-path — rarely recommended, and if allowed must log why).
   - **Rule B (Explicit Opt-In vs. Closed Default):** Choose *one* project-wide convention for undeclared leaves — `[Fail-Closed on undeclared leaves: default to Unsupported("Not declared by source") — safest against accidental parity claims]` vs `[Inherit nearest declared ancestor: inherit Supported / Partial from parent path]`.

State the chosen convention explicitly in the catalog contract so no developer guesses.

### Cross-Source Aggregation (Coverage Algebra)
Given selected active sources $S = \{s_1, \dots, s_k\}$ ($k \ge 1$) evaluating target path $C$:

- Evaluate per source $s_i \to a_i \in \{\text{Supported}, \text{Partial}, \text{Unsupported}\}$ (after applying any `ff` runtime override).
- Combine across $S$:
  - **`Full`**: every source in $S$ has $a_i = \text{Supported}$ (and $k \ge 1$).
  - **`Unavailable`**: every source in $S$ has $a_i = \text{Unsupported}$ (or $S$ is empty).
  - **`Partial`**: otherwise (mix of `Supported` / `Partial` / `Unsupported`, or all `Partial`).

Also expose two ergonomic sets on the verdict:
- `SupportedOrPartialSources`: which providers can populate the surface.
- `DegradedOrMissingSources` with `(SourceId, Availability, Reason)`: what the UI/API shows in tooltips, warning banners, or query metadata.

---

## 4. Field/Schema Coupling Pattern

Shared renderers (such as dynamic detail cards, export builders, or table column builders) hold `FieldSpec.RequiredCapability`:
- A field only evaluates/renders for `source` if `Evaluator.Evaluate([source], field.RequiredCapability)` is not `Unavailable` **and** runtime value presence permits it.
- That single coupling eliminates parallel `Capabilities.HasX` booleans scattered across DTOs and view-models.

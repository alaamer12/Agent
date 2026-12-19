# Capability Manifest Specification Template

Copy and adapt when designing capabilities (`modes/design.md`) or onboarding a source (`modes/add-source.md`). Depth is arbitrary — add or trim path levels to match the domain.

---

## 1. Provider Identity

- **Source ID:** `<canonical_lowercase_id>`
- **Primary Locale:** `<bcp47_tag>` (e.g., `en-US`, `ar`, `cs-CZ`)
- **Module Location:** `<sources/<id>/...>`
- **Inheritance Policy:** `[Fail-Closed on undeclared leaves]` / `[Inherit nearest ancestor]`

---

## 2. Hierarchical Declarations

*(Examples use illustrative paths; adapt depth to 2, 3, 4, or N levels as needed.)*

| Capability Path | Availability | Artifact Binding(s) | Reason / Caveat (Required unless `Supported`) | Linked `/ff` Flag (Optional) |
|---|---|---|---|---|
| `<area>` | `Supported` / `Partial` / `Unsupported` | `[endpoint: ...]` | — | `none` |
| `<area>.<sub_feature>` | `Partial` | `[table.column]` | `<why partial — e.g. coarse range only>` | `<flag_key>` |
| `<area>.<sub_feature>.<leaf>` | `Unsupported` | `none` | `<why unsupported — e.g. omitted by upstream API>` | `none` |

---

## 3. Degradation Contract Summary

- **When `Partial` across multiple selected sources:** `<exact UX / aggregation behavior — e.g., show badge naming missing sources>`
- **When `Unavailable` for active selection:** `<suppress card with message / return HTTP 404 / omit filter>`

---

## 4. Verification Hooks

- [ ] Registered in single central source registry with zero shared-code provider literals.
- [ ] Parity report includes this provider cleanly without manual Markdown edits.
- [ ] All artifact bindings verified against live schema/API types.

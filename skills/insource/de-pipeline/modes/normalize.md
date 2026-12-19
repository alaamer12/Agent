# Mode: `normalize` — Polymorphic Normalizers & OCP Locale/Unit Packs

Use this mode when building or refactoring raw-to-canonical value normalizers so they survive T→T+1 drift and multiple scripts/locales without hardcoded wordlists.

---

## Workflow

### Step 1 — Enforce Tiered Primitives & Zero-Literal Rules
Before writing any normalizer logic, read [references/ocp-locale-parsing.md](../references/ocp-locale-parsing.md):
- Route Unicode digit conversion (`Arabic-Indic`, `Extended Arabic-Indic`, `Devanagari`, `Thai`, `Fullwidth`, etc.), BiDi control stripping, and generic Unicode diacritic folding through **one shared primitive**.
- Zero inline keyword arrays (`["negotiable", ...]`), unit multipliers (`"week" -> 7`), or locale regexes inside the shared normalizer engine.

### Step 2 — Model the Language & Unit Pack Tree (BCP-47 Fallback)
Register packs in an immutable Open/Closed dictionary service supporting:
- Inheritance chain (`[es-MX -> es -> en -> root]`, cycle-safe `ParentOverride`).
- Categorized domain vocabularies (qualitative markers, zero markers, placeholder markers, billing cadence markers, open-range markers).
- Currency/unit token maps + unit-to-canonical conversion scales (avoiding floating/decimal rounding drift on fractional divisors such as `hours / 24`).
- Lexical numeric rules (exact standalone tokens vs. phrase patterns, sorted longest-match-first deterministically).

### Step 3 — Implement the Inference-First Pipeline (Per Field)
Execute in strict order:
1. **Absence check:** blank/missing or known placeholder → `Shape = Unset`, `Quality = Absent` (do **not** treat as error or zero).
2. **Domain semantic overrides:** explicit zero markers → `Exact(0)`; billing/cadence markers or open-range tokens → explicit unit/coarse shape.
3. **Structural vs. inferred parse:** compare `observedShape` against `expectedShape`:
   - Exact structural match → `Valid`
   - Different valid canonical shape recovered (e.g., source shifted from `Range` at `T` to `Exact` at `T+1`) → `InferredDrift` (keep value usable + emit drift event)
   - Incompatible/contradictory units or unparseable non-blank payload → `Unset` + `Unrecoverable` (isolate field + emit drift event)

### Step 4 — Stress Test Adversarial Inputs
Test every normalizer against:
- Turkish-I / locale-sensitive casing under non-invariant cultures
- Non-ASCII digits, NBSP / thin-space grouping, BiDi marks (`\u200F`, `\u202A`)
- Pathological 100KB strings (bounded regex latency + snippet truncation `<= 120` chars, control chars stripped)
- Contradictory dual currency/unit tokens (`Unrecoverable`, never picking one silently)
- Synthetic foreign language pack tests verifying zero coupling to shipped packs.

---

## Done Checklist (`normalize`)
- [ ] Zero duplicated digit/diacritic loops across the repo.
- [ ] Zero hardcoded locale wordlists or source IDs inside normalizer classes.
- [ ] `T -> T+1` shape shifts produce `InferredDrift` rather than dropping valid records.
- [ ] Contradictory/corrupt payloads isolate as `Unrecoverable` with sanitized lineage snippets.
- [ ] Adversarial culture, BiDi, oversized-input, and concurrency tests pass.

# Adaptive Terminology & OCP Language Lexicon

Capability parity breaks at the UX layer when two providers use **different domain words for the same concept** (e.g., *Merchant* vs. *Vendor*, *Shipment* vs. *Consignment*, *Ticket* vs. *Case*), or when the UI spans multiple languages.

`fc` solves this without conditionals using a **Source Lexicon + Open/Closed Language Tree**.

> **Standing note (`polyglot`):** Term keys and pack structures below are illustrative examples (`[domain concept key]`, `[language pack]`); align exact keys and script rules to the project's domain.

---

## 1. The Single-Source vs. Multi-Source Rule

Define a closed or extensible set of `[domain concept keys]` shared across the product (e.g., `[Seller]`, `[Order]`, `[Quote]`, `[Customer]`, `[Price]`, `[SettledStatus]`).

1. **Single-Source Mode (`selectedSources.Count == 1`):**
   - Resolve the **selected source's own native term form** for `(conceptKey, language, isPlural)`.
   - Users inspecting Provider A see Provider A's exact mental model and nouns.
2. **Multi-Source Comparison Mode (`selectedSources.Count != 1`):**
   - Automatically shift to **neutral canonical term form** declared once in a neutral/shared lexicon.
   - Neither Provider A's nor Provider B's branding leaks onto aggregated charts or cross-provider tables.

---

## 2. Multi-Language Resolution (Fallback + Translations)

Never define separate string properties per language on domain objects (`LabelEn`, `LabelDe`, `LabelEs`...) once more than two languages or customizable locales may appear.

Instead:
- Store translations in a map keyed by normalized BCP-47 language tags (e.g., `es-MX` → `es` → `en` → `root`) mapping to `(singular, plural)` forms.
- Resolve terms through a helper that walks the language fallback chain, then falls back cleanly to `English` / `Root` without throwing or returning empty strings.
- Support optional **custom language packs** contributed directly by a source descriptor and merged via Open/Closed immutable pack composition.

---

## 3. Zero Inline Locale Strings in Evaluators & Renderers

Any label emitted by capability definitions, metric bands, or section headings uses an opaque **`[display label key]`** (e.g., `cap.pricing.tax`, `section.customer`, `band.high`) resolved through the centralized language dictionary service — **never inline literal UI strings** inside capability catalogs or view-models.

### Mechanical Verification Rule
- Every concept key in every registered source lexicon must resolve non-blank singular and plural forms in every required product language.
- Every display label key referenced by capabilities, fields, and bands must resolve to a non-blank string distinct from its raw key in every shipped language pack.
- Shared capability/business files contain **zero hardcoded locale display literals**.

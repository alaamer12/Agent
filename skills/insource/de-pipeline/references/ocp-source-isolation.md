# OCP Source Isolation & Zero-Hardcoding Boundaries

The Open/Closed Principle (OCP) for data engineering pipelines means: **adding or swapping a data source must extend a registry with a new module — never modify shared ingestion, normalization, storage, or aggregation code.**

If you solved multi-locale rules by replacing hardcoded strings with an extensible BCP-47 language pack tree, apply the **exact same discipline to every data source**.

---

## 1. The Modular Boundary Rule

| Belongs Inside Shared Pipeline Core | Belongs Strictly Inside `sources/<provider>/` |
|---|---|
| Generic parser combinators, numeric/Unicode primitives, date/clock helpers | Provider-specific endpoints, HTML/JSON selectors, pagination/auth fetchers |
| Polymorphic canonical data contracts & lineage records | Provider's default currency, expected shapes, ID window, and cadence metadata |
| Stateless normalizer orchestration delegating to injected packs/descriptors | Provider-specific extraction strategies, vocabularies, unit tokens, and custom language packs |
| Generic SQL/columnar storage adapters, bounded drift logger, comparability math | Provider's capability manifest & native terminology lexicon |

---

## 2. How Sources Inject Behavior Without Branches

A source implements a self-describing descriptor/plugin contract (e.g., `[SourceDescriptor]` / `[ProviderProfile]`):
- `Id`: branded immutable `SourceId`
- `ExpectedShapes`: expected canonical shapes per normalized field (used as `T` baseline for `T -> T+1` drift detection)
- `DefaultUnitContext`: default currency/measurement unit when omitted cleanly
- `CadenceProfile`: declared polling/emission cadence & latency characteristics (used by `[Cadence & Frequency Alignment]` if active)
- `LanguagePacks`: optional custom language packs merged immutably into the dictionary service via Open/Closed registration
- `CustomExtractors / Adapters`: isolated parse routines mapping vendor wire DTOs into shared normalizer inputs

Shared code iterates `SourceRegistry.Resolve(sourceId)` — it never imports or branches on concrete source types or string IDs.

---

## 3. Enforcing Isolation Mechanically

Human discipline fades; CI source scans catch drift at build time:
1. Scan all shared directories (`core/`, `ingestion/`, `analytics/`, `shared/`, `api/`) for any registered `SourceId` literal.
2. Scan core normalizers and business policy tables for hardcoded domain strings/wordlists/unit literals that belong in `LanguagePacks` or source descriptors.
3. Verify a minimum file-count floor in CI scans (`scannedFiles >= N`) so path refactors never disable the check silently.
4. Add regression tests onboarding a **purely synthetic test-only source** (e.g. a non-English test pack/source declared solely in unit tests) — proving the engine handles an unseen provider end-to-end with zero production code edits.

---
name: de-pipeline
version: 1.0.0
specialized: none
description: Multi-source Data Engineering unification pipeline architecture under Open/Closed Principle (OCP) isolation. Replaces naive "data cleaning" with polymorphic lossless canonical contracts, T->T+1 inference-first schema drift recovery, single-field fault isolation, bounded drift telemetry, OCP locale/unit dictionaries, and project-driven heterogeneity normalization (cadence mismatches, sparse/absent vs. zero semantics, chart/consumer readiness verdicts, volume vs. rate scaling). Use when ingesting or unifying heterogeneous APIs/feeds/scrapers, preventing aggregate poisoning, surviving upstream format changes, normalizing across languages/units/cadences, or auditing ETL/ingestion pipelines. Triggers include data pipeline, data ingestion, schema drift, canonical data model, data lineage, comparability, توحيد البيانات, توحيد المقامات, خط أنابيب البيانات, تغير الهيكلة, `/de-pipeline`. Not for structural UI feature gating (`fc`) or general micro-decision helpers (`bugfree`).
state: stable
last_updated_at: 2026/12/23
argument-hint: "[design|normalize|aggregate|audit] [pipeline scope]"

---

# DE-Pipeline — Multi-Source Data Engineering & Canonical Unification

Combining multiple external feeds fails quietly when pipelines force mismatched data into naive averages, confuse missing/intermittent data with `0`, let one broken upstream parser crash the entire batch, or hardcode vendor rules inside shared code.

`de-pipeline` designs pipelines that stay **OCP-extensible, drift-tolerant across time (`T → T+1`), and honest to downstream consumers**.

> **Standing note (`polyglot`):** All heterogeneity axes, quality states, canonical shape variants, and architectural options in `[brackets]` or prefixed `Example Option:` are **illustrative patterns — never exhaustive or mandatory**. Activate only the axes the current project actually exhibits, and introduce custom project axes freely.

---

## Pick Your Mode

Infer the active mode from the user's request, then **read that mode file and follow it**:

| Mode | Use when | File |
|---|---|---|
| **design** | Designing end-to-end ingestion contracts, source isolation, lineage, and drift sinks | [modes/design.md](modes/design.md) |
| **normalize** | Building polymorphic normalizers and OCP locale/unit/vocabulary packs | [modes/normalize.md](modes/normalize.md) |
| **aggregate** | Designing poison-proof cross-source rollups, cadence alignment, and consumer readiness | [modes/aggregate.md](modes/aggregate.md) |
| **audit** | Auditing an existing pipeline for hardcoded sources, lossy coercion, drift blindness, or fake charts | [modes/audit.md](modes/audit.md) |

---

## Four Universal Non-Negotiables (Every Pipeline)

1. **OCP source isolation (zero shared-engine hardcoding).** Shared normalization, aggregation, and storage code never names a source ID or embeds source-specific vocabularies, units, regexes, or rules. Each source is a self-contained plugin/descriptor registered once ([references/ocp-source-isolation.md](references/ocp-source-isolation.md)).
2. **Lossless polymorphic canonical contracts.** Never flatten distinct shapes (e.g., exact scalar vs. range vs. qualitative tier) or erase absent/sparse meaning into fake zeros or guessed precision ([references/polymorphic-contracts.md](references/polymorphic-contracts.md)).
3. **T→T+1 schema drift resilience & field-level lineage.** Expect upstream sources to drift over time. Recover structurally valid shifts (`InferredDrift`), isolate unparseable fields individually (`Unrecoverable` → excluded from numeric aggregates without crashing the pipeline), record field lineage, and emit bounded non-blocking drift telemetry ([references/schema-drift-and-lineage.md](references/schema-drift-and-lineage.md)).
4. **Project-driven axis activation (never force irrelevant complexity).** Before coding, diagnose which heterogeneity axes *actually exist* across this project's sources (`[cadence mismatch]`, `[intermittency vs. absence vs. zero]`, `[consumer/chart readiness]`, `[polymorphic shapes]`, `[volume scaling]`, `[multi-script/locale]`, or custom project axes) and implement **only** what earns its keep ([references/heterogeneity-axes.md](references/heterogeneity-axes.md)).

---

## Deep References & Templates

| Resource | Read when | Path |
|---|---|---|
| OCP source isolation & plugin boundaries | Ensuring shared engines stay 100% source-agnostic with CI gates | [references/ocp-source-isolation.md](references/ocp-source-isolation.md) |
| Polymorphic canonical contracts | Modeling `Exact` / `Range` / `Rate` / `Qualitative` / `Unset` unions safely | [references/polymorphic-contracts.md](references/polymorphic-contracts.md) |
| T→T+1 drift recovery & field lineage | Designing inference-first parsing, 4-state quality, and single-field quarantine | [references/schema-drift-and-lineage.md](references/schema-drift-and-lineage.md) |
| Illustrative heterogeneity axes | Evaluating cadence gaps, absence vs. zero, readiness verdicts, and volume scaling | [references/heterogeneity-axes.md](references/heterogeneity-axes.md) |
| Isolated bounded drift telemetry | Designing non-blocking channels, log rotation, retention, and snippet sanitization | [references/drift-telemetry.md](references/drift-telemetry.md) |
| OCP locale & multi-script parsing | Moving digits, diacritics, BiDi, currency tokens, and unit scales into language trees | [references/ocp-locale-parsing.md](references/ocp-locale-parsing.md) |
| Canonical contract spec template | Documenting a unified canonical field contract + lineage rules | [assets/templates/canonical-contract-template.md](assets/templates/canonical-contract-template.md) |
| Consumer readiness spec template | Defining when charts/aggregates are `Renderable`, `Caveated`, or `Suppressed` | [assets/templates/readiness-verdict-template.md](assets/templates/readiness-verdict-template.md) |
| Drift audit report template | Reporting findings from a pipeline audit | [assets/templates/drift-audit-report-template.md](assets/templates/drift-audit-report-template.md) |
| Polyglot walkthrough | Seeing Before/After OCP pipelines in Python, TypeScript, Go, and C# | [examples/de-pipeline-polyglot-walkthrough.md](examples/de-pipeline-polyglot-walkthrough.md) |

---

## Anti-Patterns to Refuse or Fix

- Writing `if (source == "vendor_a")` or vendor wordlists/units inside shared normalizers or aggregators · averaging raw daily values from Source A with every-2-day values from Source B without alignment or caveat · filling cadence gaps or `null` measurements with `0` · converting ranges (`100–200`) solely to midpoints while discarding `min`/`max`/shape · dropping or quarantining an entire batch when one field shifts at `T+1` · emitting drift events into interactive app logs without bounds or rotation · letting `Unrecoverable` sentinel rows enter sums/medians/percentiles.

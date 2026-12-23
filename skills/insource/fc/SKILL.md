---
name: fc
version: 1.0.0
specialized: none
description: Declarative Feature Capability orchestration for multi-source, multi-provider, multi-tenant, or multi-platform systems. Models inherent capabilities as an arbitrary-depth hierarchy tied to real code/schema artifacts, isolates provider manifests under the Open/Closed Principle (OCP), adapts terminology automatically between single-source native terms and multi-source neutral terms, generates parity matrices from live declarations, and drives graceful UI/API degradation (`Full` / `Partial` / `Unavailable`). Use whenever systems differ by provider or tenant, when designing feature/column parity, avoiding provider-name `if` branches in shared code, onboarding a new source, handling partial/missing support cleanly, or authoring adaptive labels. Triggers include feature capability, capability matrix, multi-source parity, graceful degradation, provider differences, قدرات الميزة, تكافؤ المنصات, تدهور لطيف, `/fc`. Not for reversible rollout switches (`ff`) or raw value/schema-drift ingestion (`de-pipeline`).
state: stable
last_updated_at: 2026/12/23
argument-hint: "[design|add-source|degrade|audit] [capability scope]"

---

# FC — Feature Capability Orchestration

Every multi-source or multi-provider system eventually answers two questions differently across its surfaces: **"Can this provider do X (or expose column Y)?"** and **"What do we call it when viewing one provider vs. comparing several?"** When those answers live as scattered `if (provider == "A")` checks, every new provider breaks old views, charts paint fake zeros, and parity docs rot.

`fc` pulls capability truth, adaptive terminology, and degradation verdicts into **one declarative, Open/Closed contract**.

> **Standing note (`polyglot`):** All capability depths, statuses, binding targets, and option examples shown in `[brackets]` or prefixed with `Example Option:` are **illustrative patterns, not closed mandates**. Choose whatever tree depth, granularity, and artifacts fit the project; custom structures and hybrids are always valid.

---

## Pick Your Mode

Infer the active mode from the user's request, then **read that mode file and follow it**:

| Mode | Use when | File |
|---|---|---|
| **design** | Modeling capability trees, manifests, evaluators, and lexicons from scratch | [modes/design.md](modes/design.md) |
| **add-source** | Onboarding a new provider/source/tenant without touching shared code | [modes/add-source.md](modes/add-source.md) |
| **degrade** | Wiring `Full` / `Partial` / `Unavailable` coverage and adaptive labels in API/UI | [modes/degrade.md](modes/degrade.md) |
| **audit** | Hunting hardcoded provider branches, stale parity docs, or misleading blank/zero states | [modes/audit.md](modes/audit.md) |

---

## Universal Non-Negotiables

1. **Inherent capability, never a rollout switch.** `fc` models what a source *structurally supports or lacks*. Operational rollouts, kill switches, and dark launches belong to `ff` (composed cleanly via [references/composition-with-ff.md](references/composition-with-ff.md)).
2. **Arbitrary-depth capability tree.** Model capabilities as dot-delimited hierarchical paths (`a`, `a.b`, `a.b.c`, `a.b.c.d.e...`) matching the project's actual granularity — whether 2 levels, 3 levels (`[Area.Feature.Column]`), or 5+ levels. Never hardcode a fixed depth limit.
3. **OCP provider isolation.** Shared code (`core/`, `ui/`, `analytics/`, `api/`) **never names a provider ID** and contains zero provider-specific branching. Each provider declares its manifest and lexicon inside its own isolated module and registers into a single registry.
4. **Parent-to-child inheritance & honest status.** Child paths inherit parent constraints unless overridden. Missing support is explicit (`[Unsupported + Reason]` or `[Partial + Caveat]`), never silently coerced to `0`, `false`, or empty placeholders that imply valid zero data.
5. **Derived parity, never handwritten tables.** Bind leaf or intermediate capabilities to real project artifacts (`[schema columns]`, `[API fields]`, `[widgets]`, `[filters]`). Generate parity matrices dynamically from live manifests so documentation cannot drift from code.
6. **Adaptive terminology (Native vs. Neutral).** Single-source views resolve the provider's native domain vocabulary (and active locale via BCP-47 fallback); multi-source views shift automatically to neutral canonical terms.
7. **Automated gates back every boundary.** Enforce zero provider-ID literals in shared code and parity/reason/artifact completeness through CI tests or static scans ([references/parity-and-gates.md](references/parity-and-gates.md)).

---

## Deep References & Templates

| Resource | Read when | Path |
|---|---|---|
| Arbitrary-depth tree & coverage algebra | Designing capability paths, inheritance, artifact bindings, or rollup rules | [references/arbitrary-depth-tree.md](references/arbitrary-depth-tree.md) |
| Adaptive terminology & OCP lexicon | Separating single-source native vs. multi-source neutral terms across locales | [references/terminology-and-lexicon.md](references/terminology-and-lexicon.md) |
| Derived parity & mechanical gates | Auto-generating parity reports and writing CI source scans | [references/parity-and-gates.md](references/parity-and-gates.md) |
| Layering `/ff` over `/fc` | Combining structural source limits with runtime feature flags | [references/composition-with-ff.md](references/composition-with-ff.md) |
| Manifest & parity template | Drafting or documenting a provider's capability declarations | [assets/templates/capability-manifest-template.md](assets/templates/capability-manifest-template.md) |
| Lexicon matrix template | Capturing cross-provider native vs. neutral terminology tables | [assets/templates/lexicon-table-template.md](assets/templates/lexicon-table-template.md) |
| Polyglot walkthrough | Seeing Before/After OCP implementations in Python, TypeScript, Go, and C# | [examples/fc-polyglot-walkthrough.md](examples/fc-polyglot-walkthrough.md) |

---

## Anti-Patterns to Refuse or Fix

- Hardcoding a fixed tree shape (e.g., insisting every project use exactly 3 tiers like `feature:micro:column`) · checking `source == "provider_x"` in shared UI/queries/charts · rendering `0` or `"N/A"` without signaling `Unavailable` vs. `Partial` coverage · maintaining Markdown parity tables manually instead of generating them from manifests · forcing one provider's domain jargon onto multi-provider comparisons · bundling runtime release flags into capability manifests · declaring `Unsupported` without a user-visible explanation or reason.

# The analysis tree format (single owner)

Everything about the shape of `<docs>/analysis/` lives here. The tree itself does not restate it, so the skill is the one
place to update when the format changes. Written in language-neutral pseudo-notation: no framework syntax, no chart-library
names, no typed code. Values in sketches are descriptive placeholders (`<count>`, `<localized date>`); only worked examples
hold literal numbers. The rules every file must satisfy are the checks in `checklist.md`, their single owner.

## Contents
- The Abstraction–Concrete rule · Data layers · Front matter · Chart sections · Owner lines · Chart kinds · What an algorithm is here

## The Abstraction–Concrete rule

Anything shared by more than one chart has **one abstract owner** that defines it (with slots, thresholds or a vocabulary).
Chart files are the **concrete** side: they fill the slots, choose from the vocabulary, and record only exceptions. A chart
never redefines what an abstract owner defines, and it **always says which owner it fills, with a link** (see "Owner lines"). Why: a definition stated in five places drifts in five directions, and the
reader cannot tell which copy is true.

| abstract owner | defines (what the file must contain) | concrete (what a chart file supplies) |
|---|---|---|
| `_context.md` | what the project has: one row per discovered topic (pages documentation, design system, themes, locale, registries, helpers, scale, number display) with its finding and basis, and a log of questions asked and answered | nothing (charts read it) |
| `_inputs/` | raw forms, raw → clean rules, the clean entity, **Basis**, expected volume and growth | the clean fields it uses; its view-ready structure |
| `_metrics/` · `_algorithms/` | formulas, default parameters, algorithm-level minimums, each algorithm's origin and validation | which it uses; **chart-level** parameters (cohort, milestones, window) |
| `_states.md` | the state list (ids, scopes, conditions); named thresholds (volume thresholds come from `_context.md`, measured or asked); aggregation and precedence rules; the treatment vocabulary, including how an over-volume view is reduced | per applicable state: scope · treatment · what the viewer sees |
| `_interactions.md` | the alias catalog (behaviour, state, slots) built from interactions the project **actually has** (standard patterns it lacks stay marked "no documented chart yet"); shared rules; the shareable-state parameter registry (URL query parameters on the web; route or deep-link parameters in apps); the redirection format | the slot fills; exceptions; the parameters used |
| `<page>/index.md` | the page's filters (F) | nothing (a chart says only if it ignores one) |
| `_conventions.md` | literacy tiers and their required aids · chart frame · series presentation modes · color **roles** (never colors) · **number display: the project's own decisions per kind of value and context, found or asked, never guessed** · time · windows · state defaults · outlier decisions · scale and volume (representation by volume, measured thresholds) · data-handling defaults · mark vocabulary and drawing rules · system adaptation (themes, locale, viewport, accessibility) | tier; reading aids (tier B); a mode only if it differs; data-driven drawables; `[EXCEPTION]`s |
| `_helpers.md` | for each dynamic helper: inputs, output, invariants, and whether the project already has it (`dynamic-helpers.md`) | the helper names it uses (never a literal list) |
| design system (the project's) | exact drawing: weights, sizes, colors, themes | `[EXCEPTION]` for a visual deviation only |
| chart front matter | the chart's attributes | the source for the derived index table |

**Derived content** (the index's chart table; an alias's "used by") is generated from its sources and never edited by hand.

## Data layers

| layer | owner | what it is |
|---|---|---|
| raw | `_inputs/<entity>` §Raw | what each source delivers, with its quirks; present only if a raw layer exists |
| clean | `_inputs/<entity>` §Clean + cleaning rules | one canonical row: UTC, normalized units, nullable-by-capability |
| view-ready | the chart file §Data | the clean data, aggregated and labelled for this chart |

A chart file describes the **clean** entities and fields it uses (by reference) and its own view-ready structure. It never
mentions raw data. Whether a raw layer exists at all is a finding (see `data-verification.md`): when the system hands the
chart already-processed data, the input file records that data as it arrives and says "no raw layer visible here".

Every input file carries a **Basis** line: `observed` (read from the running system or its code), `probed` (learned by a
read-only test), or `stated` (told by the user, unverified). Unverified facts also appear as open decisions.

## Front matter

```
name:         <chart name, a statement of the question>
page:         <page the chart lives on>
kind:         <e.g. [raw] · [aggregate] · [derived] · [model-curve], or the project's own category>
data-shape:   <e.g. [time series] · [cyclic calendar] · [durations with censoring] · [function over a range] · [categorical comparison] · [distribution], or your own>
interaction:  static | interactive
variations:   none | <list of named variations>
uses:         <inputs / metrics / algorithms / helpers>
```

- `interaction: static` → no Interaction section; no pointer behaviour (a text alternative only).
- `interaction: interactive` → an Interaction section whose slot table is the **only** place the chart names its aliases. The catalog is not a fixed set: aliases come from what the project actually has. Never list aliases the chart does not use; never declare others "unsupported".
- `variations: none` is the default and usually right. A Variations section exists only when the list is non-empty.
- No implementation state, code location or verification date.

## Chart sections, in order

1. **Question & audience**: the question in plain words · who asks · **literacy tier** (A or B) · consolidation check (could it be a series, facet, table row or number elsewhere?)
2. **What the viewer sees**: X means / Y means (quantity, unit, scale, direction, baseline) · frame (title, description, chips, as-of) · number formats · for tier B a **Reading aids** table filling the four slots (plain title, how to read, takeaway, simpler view)
3. **Marks & layers**: **data-driven** drawables by role name: represents · source · drawn when · label. Not listed: the hover guide (part of H) and treatments of data states (section 8). No stroke weights, colors or fills (design system); deviations as `[EXCEPTION] <what> — <why>`
4. **Data it needs**: data shape · grain · default span · freshness · the **clean** entities and fields used (by reference) · the **expected volume** (min, typical, max for rows, series and marks per view) and how the view-ready data is reduced when it grows, by reference to `level-of-detail`; the view-ready structure (pseudo-structure). No raw data, cleaning rules or minimum-volume rules
5. **Calculation**: ordered pseudo-code; link `_metrics` / `_algorithms` and rely on their defaults; outlier decisions when the chart has outliers (detect · represent · participate)
6. **Parameters**: chart-level constants only: value · reason · tunable
7. **More than one series or variable**: the series entity; a presentation mode **only where it differs** from the conventions default (`[EXCEPTION]` with reason); chart-specific rules; which helpers supply colors and layout
8. **States (concrete)**: only states from `_states.md` that apply; each row `state (scope here) · treatment · what the viewer sees`
9. **Variations** *(only if listed)*: when each applies; what changes; what stays
10. **Interaction** *(only if interactive)*: slot table `alias | fills`; `[EXCEPTION]` rows; shareable-state parameters by registry name; a Redirections subsection **only if the chart navigates** (to a page that exists)
11. **Worked example**: real numbers a test can assert
12. **Reading guide**: how to read it; what it does not prove
13. **Open decisions**

## Owner lines (mandatory traceability)

A concrete must always say where its definitions come from. **Every chart section that fills a shared owner begins with an
Owner line**: `**Owner:** [<file> § <section>](<relative path>#<anchor>)` (several owners: `**Owners:** … · …`). Ids and terms are
written exactly as the owner names them. Nothing in the toolchain forces this in docs (unlike an import in code), so it is an
explicit rule, and a check exists for it.

| chart section | Owner line points to |
|---|---|
| 1 Question & audience | the literacy tiers in `_conventions.md` (the tier mention is the link) |
| 2 What the viewer sees | the frame and number-format rules in `_conventions.md`; for tier B also the reading-aid slots |
| 3 Marks & layers | the mark vocabulary and rules in `_conventions.md` |
| 4 Data it needs | each clean entity in `_inputs/` |
| 5 Calculation | each metric and algorithm used (and the outlier rule if the chart has outliers) |
| 7 More than one series | the series modes in `_conventions.md` and each helper used (`_helpers.md#<helper>`) |
| 8 States | `_states.md#states` |
| 10 Interaction | `_interactions.md#catalog` and the page's filters (`index.md#page-filters-f`) |
| any `[EXCEPTION]` | **names and links the owner rule it deviates from**, in the same line |

Owners keep **stable anchors**: every defined item (state, option, parameter, helper, entity) has its own heading, so a link can
point at it. Renaming a heading means updating its references; the link check catches missed ones. Section 9 (Variations),
11–13 fill no owner and need no line. A page's `index.md` links `_interactions.md#catalog` for its filters.

## Chart kinds

Illustrative categories (a project may use its own, or a hybrid): `raw` plotted as stored · `aggregate` grouped or rolled up · `derived` computed by an algorithm · `model-curve` a function
plotted over a range (data only sets its parameters). `raw` and `aggregate` charts may keep sections 5, 6 and 11 short; `derived` and
`model-curve` charts need them all.

## What an algorithm is here

In `_algorithms/`, an algorithm is the **ordered chain of logical steps** that turns inputs into a chart's numbers or shape. It may
be a standard algorithm (an exponentially weighted average, survival estimation), an adapted one, or a **new custom** combination
of steps; none is preferred over another, so the agent is not biased toward textbook methods. What every algorithm must have is
evidence: an **Origin** line (standard, adapted, or custom) and a **Validation** section (what was run, what it showed, what is not
yet validated). Untested custom logic is recorded as *proposed, awaiting review* and appears in the open decisions.

# The analysis tree format (single owner)

Everything about the shape of `<docs>/analysis/` lives here. The tree itself does not restate it, so the skill is the one
place to update when the format changes. Written in language-neutral pseudo-notation: no framework syntax, no chart-library
names, no typed code. Values in sketches are descriptive placeholders (`<count>`, `<localized date>`); only worked examples
hold literal numbers.

## Contents
- The Abstraction–Concrete rule · Data layers · Central files · Front matter · Chart sections · Laws

## The Abstraction–Concrete rule

Anything shared by more than one chart has **one abstract owner** that defines it (with slots, thresholds or a vocabulary).
Chart files are the **concrete** side: they fill the slots, choose from the vocabulary, and record only exceptions. A chart
never redefines what an abstract owner defines, and it **always says which owner it fills, with a link** (see "Owner lines"). Why: a definition stated in five places drifts in five directions, and the
reader cannot tell which copy is true.

| abstract owner | defines | concrete (what a chart file supplies) |
|---|---|---|
| `_context.md` | what the project has: pages docs, design system, themes, locale, registries, helpers | nothing (charts read it) |
| `_inputs/` | raw forms, raw → clean rules, the clean entity, **Basis** | the clean fields it uses; its view-ready structure |
| `_metrics/` · `_algorithms/` | formulas, default parameters, algorithm-level minimums, each algorithm's origin and validation | which it uses; **chart-level** parameters (cohort, milestones, window) |
| `_states.md` | data states, conditions, thresholds, treatment vocabulary | per applicable state: scope · treatment · what the viewer sees |
| `_interactions.md` | aliases, behaviour, slots, shareable-state parameter names (URL query parameters on the web; route or deep-link parameters in apps), redirection format | the slot fills; exceptions; URL parameters used |
| `<page>/index.md` | the page's filters (F) | nothing (a chart says only if it ignores one) |
| `_conventions.md` | literacy tiers, frame, series modes, color roles, formats, windows, mark roles, system adaptation | tier; reading aids (tier B); a mode only if it differs; data-driven drawables; `[EXCEPTION]`s |
| `_helpers.md` | contracts for anything dynamic | the helper names it uses (never a literal list) |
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

Every input file carries a **Basis** line recording how its facts are known (`observed` / `probed` / `stated`) — the format
and meanings are owned by `data-verification.md` §Recording. Unverified facts also appear as open decisions.

## Central files (what each must contain)

Start each from the same-named file in `examples/sample-tree/`, then adapt it to what discovery found.

- **`_context.md`**: one row per discovered topic, with finding and basis; a log of questions asked and answers.
- **`_conventions.md`**: literacy tiers and their required aids · chart frame · series presentation modes · color **roles** (never colors) · **number display: the project's own decisions per kind of value and context (tooltip, axis, table, export), found or asked, never guessed** · time · windows · state defaults · outlier decisions · **scale and volume (representation by volume, with measured thresholds)** · data-handling defaults · mark vocabulary and drawing rules · system adaptation (themes, locale, viewport, accessibility) · the no-literal rule.
- **`_interactions.md`**: the alias catalog (each alias = behaviour + state + slots) built from interactions the project **actually has**; shared rules; shareable-state parameter registry; the redirection format. Standard patterns the project lacks stay marked "no documented chart yet".
- **`_states.md`**: the state list with ids, scopes, conditions; named thresholds (volume thresholds come from `_context.md`, measured or asked); aggregation and precedence rules; the treatment vocabulary (including how an over-volume view is reduced).
- **`_helpers.md`**: for each dynamic helper, its inputs, output and invariants, plus whether the project already has it. See `dynamic-helpers.md`.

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

`raw` / `aggregate` charts may keep 5, 6, 11 short; `derived` and `model-curve` need them all.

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
plotted over a range (data only sets its parameters).

## What an algorithm is here

In `_algorithms/`, an algorithm is the **ordered chain of logical steps** that turns inputs into a chart's numbers or shape. It may
be a standard algorithm (an exponentially weighted average, survival estimation), an adapted one, or a **new custom** combination
of steps; none is preferred over another, so the agent is not biased toward textbook methods. What every algorithm must have is
evidence: an **Origin** line (standard, adapted, or custom) and a **Validation** section (what was run, what it showed, what is not
yet validated). Untested custom logic is recorded as *proposed, awaiting review* and appears in the open decisions.

## Laws

- One owner per fact. A chart states only its deviations.
- Every drawable is named by role and says what it represents; nothing on the plot is unexplained; no visual detail the design system already fixes.
- A baseline or control limit is drawn only with the series it was computed from.
- Raw data and cleaning rules live only in `_inputs/`; states, conditions and thresholds only in `_states.md`; mapping states to treatments is the chart's job.
- Shared interaction behaviour is defined once in `_interactions.md`; redirections only where a chart navigates, only to pages that exist.
- No literal value that depends on data, theme, locale or viewport: use a helper (`_helpers.md`).
- Color roles, not colors; tokens, not values; every role resolves in every theme the system has.
- Every exclusion rule says how its count reaches the viewer.
- Reducing detail never removes access to it.
- A parameter without a reason is a bug; a derived chart has a worked example.
- **Every concrete section carries an Owner line** (a relative link with an anchor), and every `[EXCEPTION]` names and links the owner rule it deviates from. Owners keep stable anchors.
- Derived tables are generated, not maintained by hand.
- Never prescribe a charting library, component or API, and never assume or document what one provides by default: the charting tool is outside this skill's boundary.
- An algorithm records its **origin** (standard, adapted, custom) and its **validation**; a custom or adapted one is tested before it counts as production logic, and shown to the user (via `design-algorithm` when that skill is available).

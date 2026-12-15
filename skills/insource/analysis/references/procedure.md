# Procedure: from a source to an analysis tree

One flow, every time. There are no sub-commands; what changes is the source you are given and whether a tree already exists.

## Contents
- Production, not a copy of the source · Reading the source · Writing each file kind · Updating an existing tree · Checking · Reporting

## Production, not a copy of the source

This tree is the **production specification**. A prototype, mock-up or demo is built to show an idea quickly, not to be accurate:
its values are samples, its formulas are shortcuts, its constants stand in for things a real system must learn or compute, and
some charts are purely decorative. Copying what it does would carry those shortcuts into production.
- Read the source for **intent**: what question each chart answers, which entities and definitions it implies, which controls the user has.
- **Design the production logic**: correct definitions and statistics (for example a pooled rate, not an average of rates; censoring-aware durations; time-zone-correct buckets; maturity of recent data), edge cases, states, the volume strategy, the project's display rules.
- **Never copy placeholders**: a hard-coded series, a decorative or synthetic curve, a typed-in baseline, a fixed axis range, a label or annotation typed by hand.
- **Record each departure** as one line in the chart's open decisions: what the source did, what production logic does instead, and why, so the owner can confirm.
- If the production logic cannot be read off the source, **design it** (a standard algorithm or a custom one), test it, and show it to the user (see `_algorithms` below). Ask for definitions only the owner can give.

## Reading the source

Identify what you were given, then extract the same five things from it: **which charts exist**, **what question each answers**,
**what data each uses**, **how each number is calculated**, **what the viewer can do with it**.

| source | how to read it |
|---|---|
| **a single HTML / prototype file** | find each chart container and its initialization code; read the data arrays, the labels and legends (they state units, thresholds, formulas), the controls (tabs, selects, toggles), the tooltip and legend behaviour, and any text that defines a metric, **as evidence of intent**. Read the code to learn *what is plotted and why*, and ignore library specifics (option names, plugins, defaults): the spec records meaning, never configuration (the tool is outside this skill's boundary). **The numbers inside are often hard-coded samples**: specify the *production* calculation the system needs, and ask whether the sample values reflect real data (`data-verification.md`). Never document sample numbers as facts, and never copy the prototype's placeholder logic. |
| **a codebase** | chart modules, the components that host them, the data access behind them, shared formatters and palettes, configuration and tests; follow each chart from its data source to its view |
| **a running app** | the UI: chart titles, axes, legends, hover and click behaviour, empty states; combine with whatever code or API access exists |
| **screenshots, a spec, a description** | treat as the user's statement: list each chart, restate it back, mark everything unobserved as **stated**, ask about what changes the spec |
| **an existing analysis tree** | read `index.md`, `_context.md` and the shared owners first; extend, do not rewrite |

Inventory the charts first (id, page, one-line question, data shape, interactive or static), then group them by page. Page names
come from pages documentation if the project has any, otherwise from the product's navigation.

## Writing each file kind (shared first)

Before writing, confirm the evidence for each fact. Write owners before the charts that fill them. **What each file must contain is owned by `format.md`** (§Central files, §Chart sections, §Owner lines) — this section adds only the procedure around it:

- `_inputs/`, `_metrics/`, `_algorithms/` → `format.md` §Central files, starting from `assets/templates/`; algorithms additionally carry **Origin** and **Validation** (`format.md` §Laws).
  - Testing an algorithm is procedure, not format: before documenting it as production logic, run worked examples with **computed** numbers, property and edge-case checks (empty, one point, constant, extremes), a comparison against a simple baseline, and, where data exists, a check against real or representative data. Record what ran and what it showed under **Validation**, including what is *not yet* validated.
  - If a skill named `design-algorithm` is available, use it. Otherwise run the tests yourself and **show the algorithm and its results to the user**; until they approve it, mark it *proposed, awaiting review* and keep it as an open decision.
- `_states.md`, `_interactions.md`, `_conventions.md`, `_helpers.md` → `format.md` §Central files; helper contracts per `dynamic-helpers.md` §Writing a contract.
- chart files → `assets/templates/chart.md` + `format.md` §Chart sections:
  1. Fill the sections in order; keep each short by **referencing** owners and start every owner-filling section with its **Owner line**.
  2. Data: the clean entities and fields, the **volume** (min, typical, max) and how view-ready data is reduced. Nothing about raw data.
  3. Update `index.md` and the page's `index.md` in the same pass.
- `index.md` → derived from the charts' front matter (`format.md` §Derived content).

When a new need appears while writing a chart (a state, an alias, a helper, a threshold), put it into the owner first, then reference it.

## Updating an existing tree

Same flow. Read the tree first; keep ids and open-decision numbers; merge, never overwrite hand-written text; change only what
the evidence changed. A closed open decision moves its answer into the owner it concerns, then the chart-level mention goes. A
chart changed in code but not in the tree is a defect, and the reverse; update the chart file, its owners and the index in one pass.
Removing a chart removes its file, its index row and any "used by" entry it alone justified.

## Checking

Run `checklist.md`. When code exists, also compare the tree to the implementation and report, without silently fixing either side:
- charts or interactions in code but not in the tree (and the reverse);
- values in code that contradict a documented number (a threshold, a parameter, a display precision);
- hard-coded colors, ticks, counts, widths or one-mark-per-datum rendering that a helper contract should replace;
- themes or locales the system supports that a chart ignores;
- navigation in code pointing at pages the pages documentation does not have;
- duplicated definitions (the same state, formula or rule stated in two files).

Group findings as **defects** (the tree is wrong), **drift** (code and tree disagree; ask which is right) and **gaps** (not yet documented).

## Reporting

Stop and ask when a blocking question remains (`asking.md`). Otherwise finish, then report: found · assumed (nothing silent) ·
asked and still open · created or changed · open decisions · the next chart you suggest.

# Procedure: details the steps in SKILL.md leave out

One flow, every time: what changes is the source you are given and whether a tree already exists.

## Production, not a copy of the source

This tree is the **production specification**. A prototype, mock-up or demo is built to show an idea quickly, not to be accurate:
its values are samples, its formulas are shortcuts, its constants stand in for things a real system must learn or compute, and
some charts are purely decorative. Copying what it does would carry those shortcuts into production.
- Read the source for **intent**: what question each chart answers, which entities and definitions it implies, which controls the user has.
- **Design the production logic**: correct definitions and statistics (for example a pooled rate, not an average of rates; censoring-aware durations; time-zone-correct buckets; maturity of recent data), edge cases, states, the volume strategy, the project's display rules.
- **Never copy placeholders**: a hard-coded series, a decorative or synthetic curve, a typed-in baseline, a fixed axis range, a label or annotation typed by hand.
- **Record each departure** as one line in the chart's open decisions: what the source did, what production logic does instead, and why, so the owner can confirm.
- If the production logic cannot be read off the source, **design it** (a standard algorithm or a custom one), test it, and show it to the user (below). Ask for definitions only the owner can give.

## Reading the source

Identify what you were given, then extract the same five things from it: **which charts exist**, **what question each answers**,
**what data each uses**, **how each number is calculated**, **what the viewer can do with it**.

| source | how to read it |
|---|---|
| **a single HTML / prototype file** | find each chart container and its initialization code; read the data arrays, the labels and legends (they state units, thresholds, formulas), the controls (tabs, selects, toggles), the tooltip and legend behaviour, and any text that defines a metric, as evidence of intent. Learn *what is plotted and why* and ignore library specifics (option names, plugins, defaults): the spec records meaning, never configuration. Its numbers are usually samples: ask whether they reflect real data (`data-verification.md`). |
| **a codebase** | chart modules, the components that host them, the data access behind them, shared formatters and palettes, configuration and tests; follow each chart from its data source to its view |
| **a running app** | the UI: chart titles, axes, legends, hover and click behaviour, empty states; combine with whatever code or API access exists |
| **screenshots, a spec, a description** | treat as the user's statement: list each chart, restate it back, mark everything unobserved as **stated**, ask about what changes the spec |

Inventory the charts first (id, page, one-line question, data shape, interactive or static), then group them by page.

## Writing each file kind

Confirm the evidence for each fact before writing it. When a new need appears while writing a chart (a state, an alias, a helper,
a threshold), put it into the owner first, then reference it.
- **Inputs, metrics, algorithms:** from `assets/templates/`; each template's prompts say what the file must hold.
- **Central files** (`_states`, `_interactions`, `_conventions`, `_helpers`): content per `format.md`, limited to what the project's charts need. Volume thresholds come from `_context.md`, never a guess; number display from the project, found or asked; interactions only those the project really has; helpers marked found or to build.
- **Charts:** fill the sections in order, keeping each short by referencing owners; compute, never estimate, the numbers in a worked example; update `index.md` and the page's `index.md` in the same pass.
- **`index.md`:** derived from the charts' front matter.

### Testing an algorithm

Test before documenting it as production logic: worked examples with **computed** numbers, property and edge-case checks (empty,
one point, constant, extremes), a comparison against a simple baseline, and, where data exists, a check against real or
representative data. Record what was run and what it showed under **Validation**, including what is *not yet* validated.
If a skill named `design-algorithm` is available, use it for this. Otherwise run the tests yourself and **show the algorithm and
its results to the user**; until they approve it, mark it *proposed, awaiting review* and keep it as an open decision.

## Updating an existing tree

Same flow. Read `index.md`, `_context.md` and the shared owners first; keep ids and open-decision numbers; merge, never overwrite
hand-written text; change only what the evidence changed. A closed open decision moves its answer into the owner it concerns,
then the chart-level mention goes. A chart changed in code but not in the tree is a defect, and the reverse; update the chart
file, its owners and the index in one pass. Removing a chart removes its file, its index row and any "used by" entry it alone justified.

## Checking

Run `checklist.md`. When code exists, also compare the tree to the implementation and report, without silently fixing either side:
- charts or interactions in code but not in the tree (and the reverse);
- values in code that contradict a documented number (a threshold, a parameter, a display precision);
- hard-coded colors, ticks, counts, widths or one-mark-per-datum rendering that a helper contract should replace;
- themes or locales the system supports that a chart ignores;
- navigation in code pointing at pages the pages documentation does not have.

Group findings as **defects** (the tree is wrong), **drift** (code and tree disagree; ask which is right) and **gaps** (not yet documented).

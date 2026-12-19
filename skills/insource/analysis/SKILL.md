---
name: analysis
last_updated_at: 2026/12/17
description: Describe the charts a system needs as an organized `analysis/` documentation tree. For every chart it records the question it answers, the data it needs, how each number is calculated, what the viewer sees (axes, marks, states, interactions) and how it behaves at scale. Give it a source (an HTML or prototype file, a codebase, a running app, screenshots, a spec or a description) and ask, for example, "create docs /analysis about this html file". Use whenever the user wants charts, dashboards, visualizations or analytics flows documented, specified, planned or explained, asks how a chart's numbers are computed or what data it needs, or wants empty, low-data, huge-data or interaction behaviour written down, or mentions `/analysis`, even if they never say "documentation". It discovers the project first, verifies data instead of assuming it, asks about anything the project cannot tell it (number display, volumes, thresholds, definitions), and writes stack-neutral pseudo-code, never chart-library code.
---

# Analysis: describe the charts a system needs

One job: turn a source into an organized `<docs>/analysis/` tree that describes every chart the system needs, precisely enough
for an implementer to build each one and for nothing to be documented twice. It describes; it does not implement, and it does
not try to design the "perfect" visualization. It is a **production specification**, not a transcript of the source, and **the
charting tool or library is outside its boundary**: whatever the project uses is neither chosen, assumed nor documented, and no
spec depends on what a library does by default.

**How it is used:** give the agent a source and ask for the docs: "create docs /analysis about this html file", "document the
charts in this repo", "describe the analysis behind these screenshots". The source can be a file, a codebase, a running app,
screenshots, a spec or a description. There are no sub-commands: the same procedure runs every time, and an existing tree is
updated, not overwritten. Pseudo-code and descriptive placeholders only; the tree is stack-neutral (web, native, desktop,
terminal, notebook, BI, print) and every named tool or category is an *example*, never a mandate.

## Principles (each prevents a specific, common failure)

1. **Discover, never assume.** Look for what the project has (pages documentation in any form, design system, themes, locale,
   helpers, data volumes) and record what you found, and what you did not, in `_context.md`. → `references/discovery.md`
2. **Verify data, never presume its shape.** Raw or processed, present or absent: check the running system, run a small
   read-only learning test, or take the user's word and label it as stated. → `references/data-verification.md`
3. **Ask when it matters, and ask well.** If a fact changes the spec and the project cannot answer it (how many decimals a
   hover shows, expected data volume, a threshold, a definition), ask: short, one decision per question, options and a default.
   Never guess these; never ask what a file can answer. → `references/asking.md`
4. **Abstraction–Concrete.** Anything shared has one abstract owner (definition, slots, vocabulary, thresholds, defaults).
   Chart files are the concrete side: they fill slots, state exceptions, and **link the owner they fill**. They never restate a
   definition. → `references/format.md`
5. **No literals that depend on data, theme, locale, viewport or volume.** A fixed pie palette assumes five slices; one visual
   object per datum assumes small data. Specify a **helper contract** (a function with invariants). → `references/dynamic-helpers.md`
6. **Document only what exists.** No invented interactions, redirections, variations, pages or brand colors. A chart that does not
   navigate has no Redirections subsection; no design system means color **roles**, not invented colors.
7. **Adapt to the system's requirements** (themes, locale and direction, viewport, accessibility), through tokens and helpers.
8. **Scale is part of the spec.** Describe each chart's expected volume and how it stays usable as data grows (aggregate, bin,
   shade by density, downsample) instead of assuming one mark per datum. → `references/discovery.md` (scale), `dynamic-helpers.md`
9. **Production, not prototype.** A prototype's numbers are samples and its formulas shortcuts: use it as evidence of
   *intent* and specify what a correct implementation must do; never copy placeholder logic. → `references/procedure.md`
10. **Algorithms are logic, and logic is tested.** Standard and custom algorithms are equally welcome; whatever produces a
    chart's numbers is tested, with origin and validation recorded, and new algorithms shown to the user (`design-algorithm`
    when available). → `references/procedure.md`, `format.md`

## Procedure

**Step 0 · Discover.** Search the project and the given source for an existing `analysis/` tree (update it), pages documentation
of any kind, design-system tokens, themes, locale/direction, time zone, registries, existing chart helpers, interactions already
present, expected volumes and performance budgets, and how numbers are displayed today. Write the findings, with their basis
(observed / probed / stated / not found), to `_context.md`.

**Step 1 · Verify the data.** For every entity a chart uses, decide the situation (the system already has the data → observe;
not built → learning test; only the user can describe it → stated) and learn fields, types, units, grain, time zone, nullability,
cardinality, range, **volume and growth**, cadence, quality, and whether charts receive raw or already-processed data. If the
source is a prototype, its numbers may be hard-coded samples: confirm what is real. Record a **Basis** line in each input file.

**Step 2 · Ask.** Collect what is still unknown and material, tell the user what you already found, and ask in one short batch (at
most three questions, each with options and a default). Non-blocking gaps become **open decisions** and work continues.

**Step 3 · Write: shared owners first, charts second, index last.**
1. `_context.md`, then `_inputs/`, `_metrics/`, `_algorithms/`
2. `_states.md`, `_interactions.md`, `_conventions.md`, `_helpers.md`, adapted from the same-named files in `examples/sample-tree/` to what discovery found (never carry over example values)
3. chart files from `assets/templates/chart.md`, one per chart
4. `index.md` (derived: chart table, shared files, pending charts, open decisions)

**Step 4 · Self-check** with `references/checklist.md` (it also serves as the audit when code exists). **Step 5 · Report** briefly:
what you found, what you assumed (nothing silent), what you asked and still need, what you created or changed, open decisions.
Details for every step, updating an existing tree, and how to read each kind of source: `references/procedure.md`.

## The output tree

```
<docs>/analysis/
├── index.md          chart map (derived), shared files, pending charts, open decisions
├── _context.md       what discovery found, with its basis
├── _conventions.md   decisions made once: the project's display, scale and adaptation rules
├── _interactions.md  the project's interaction catalog, shareable-state parameters, redirections
├── _states.md        data states, conditions, thresholds, treatment vocabulary
├── _helpers.md       contracts for anything dynamic (color, ticks, labels, layout, formats, level of detail)
├── _inputs/          clean entities + raw → clean rules + Basis
├── _metrics/         named numbers used by 2+ charts
├── _algorithms/      the logic behind numbers (standard or custom), with origin and validation
└── <page>/           index.md (page filters) + one file per chart
```
Pages are named after what the project has (its pages documentation if any, otherwise its own navigation); never invented.

## Resources

| file | read when |
|---|---|
| `references/discovery.md` | Step 0 (what to look for, including scale and number display) |
| `references/data-verification.md` | Step 1, for each input entity |
| `references/asking.md` | before asking the user anything |
| `references/format.md` | writing any file in the tree (owners, anatomy, laws) |
| `references/dynamic-helpers.md` | a chart touches color, ticks, labels, layout, formats, volume, top-N, domains |
| `references/procedure.md` | running the steps, reading a given source, updating a tree |
| `references/checklist.md` | the self-check and the audit |
| `assets/templates/` | starting a chart, input, metric or algorithm file |
| `examples/sample-tree/` | a generalized example of every file kind; copy structure, not values |

## Related documentation the project may have

- **Pages documentation, of any form** (a sitemap, route table, router file, navigation config, a pages tree from any tool): use
  its names and routes. A chart may navigate only to pages found there; a missing target is a needed page (open decision),
  never an invented route.
- **`design-algorithm`**, *only if such a skill is available*: use it to design and test any algorithm that is not standard and
  established. It is optional; without it, follow principle 10.

---
name: analysis
description: Describe the charts a system needs as an organized `analysis/` documentation tree. For every chart it records the question it answers, the data it needs, how each number is calculated, what the viewer sees (axes, marks, states, interactions) and how it behaves at scale. Give it a source (an HTML or prototype file, a codebase, a running app, screenshots, a spec or a description) and ask, for example, "create docs /analysis about this html file". Use whenever the user wants charts, dashboards, visualizations or analytics flows documented, specified, planned or explained, asks how a chart's numbers are computed or what data it needs, or wants empty, low-data, huge-data or interaction behaviour written down, or mentions `/analysis`, even if they never say "documentation". It discovers the project first, verifies data instead of assuming it, asks about anything the project cannot tell it (number display, volumes, thresholds, definitions), and writes stack-neutral pseudo-code, never chart-library code.
specialized: none
state: stable
last_updated_at: 2026/12/23
argument-hint: "[source or scope to document as an analysis tree]"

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
updated, not overwritten.

**Conventions in these files:** pseudo-code and descriptive placeholders only, stack-neutral (web, native, desktop, terminal,
notebook, BI, print). Items in square brackets (`[like this]`) are examples: any equivalent or hybrid is equally valid, and
nothing named here is a mandate.

## Principles (each prevents a specific, common failure)

1. **Discover, never assume** what the project has: look before writing, and record what you found, and what you did not.
2. **Verify data, never presume its shape.** Raw or processed, present or absent: observe the running system, run a small
   read-only learning test, or take the user's word and label it as stated.
3. **Ask when it matters.** What only the project can tell you (display precision, expected volume, thresholds, definitions) is
   asked, never guessed; what a file can answer is never asked.
4. **Abstraction–Concrete.** Anything shared has one abstract owner (definition, slots, vocabulary, thresholds, defaults). Chart
   files are the concrete side: they fill slots, state exceptions, and **link the owner they fill**. They never restate a definition.
5. **No literals that depend on data, theme, locale, viewport or volume.** A fixed pie palette assumes five slices; one visual
   object per datum assumes small data. Specify a **helper contract** (a function with invariants).
6. **Document only what exists.** No invented interactions, redirections, variations, pages or brand colors. No navigation means
   no Redirections subsection; no design system means color **roles**, not invented colors.
7. **Adapt to the system's requirements** (themes, locale and direction, viewport, accessibility), through tokens and helpers.
8. **Scale is part of the spec.** Each chart states its expected volume and how it stays usable as data grows (aggregate, bin,
   shade by density, downsample) instead of assuming one mark per datum.
9. **Production, not prototype.** A prototype is evidence of *intent*, never the logic to copy: its numbers are samples and its
   formulas shortcuts. Specify what a correct, scalable, tested implementation must do.
10. **Algorithms are logic, and logic is tested.** An "algorithm" here is the ordered chain of logical steps behind a chart's
    numbers, standard or custom alike. Each records its origin and validation, and a new one is shown to the user.

## Procedure

**Step 0 · Discover.** Search the project and the given source for an existing `analysis/` tree, pages documentation of any kind,
design-system tokens, themes, locale and direction, time zone, registries, existing chart helpers, interactions already present,
expected volumes and performance budgets, and how numbers are displayed today. Write the findings, with their basis (observed /
probed / stated / not found), to `_context.md`.

**Step 1 · Verify the data.** For every entity a chart uses, decide the situation (the system already has the data → observe; not
built → learning test; only the user can describe it → stated) and learn its shape, volume and growth, and whether charts receive
raw or already-processed data. Record a **Basis** line in each input file.

**Step 2 · Ask** what is still unknown and material, after telling the user what you found. Non-blocking gaps become **open
decisions** and work continues.

**Step 3 · Write: shared owners first, charts second, index last.**
1. `_context.md`, then `_inputs/`, `_metrics/`, `_algorithms/`
2. `_states.md`, `_interactions.md`, `_conventions.md`, `_helpers.md`
3. one file per chart
4. `index.md` (derived)

**Step 4 · Self-check** every rule a file must satisfy. **Step 5 · Report** briefly: what you found, what you assumed (nothing
silent), what you asked and still need, what you created or changed, the open decisions, and the next chart you suggest.

## The output tree

```
<docs>/analysis/
├── index.md          chart map (derived), pending charts, open decisions
├── _context.md       what discovery found, with its basis
├── _conventions.md   decisions made once
├── _interactions.md  the interaction catalog
├── _states.md        data states and thresholds
├── _helpers.md       contracts for anything dynamic
├── _inputs/          clean entities
├── _metrics/         named numbers used by 2+ charts
├── _algorithms/      the logic behind numbers
└── <page>/           index.md (page filters) + one file per chart
```
Pages are named after what the project has (its pages documentation if any, otherwise its own navigation); never invented.

## Resources

| file | read at |
|---|---|
| `references/discovery.md` | Step 0: what to look for, including scale and number display |
| `references/data-verification.md` | Step 1, for each input entity |
| `references/asking.md` | Step 2, and before any question |
| `references/format.md` | Step 3, writing any file: owners, anatomy, Owner lines |
| `references/dynamic-helpers.md` | Step 3, when a chart touches color, ticks, labels, layout, formats, volume, top-N or domains |
| `references/procedure.md` | any step: reading a given source, writing each file kind, updating a tree, testing an algorithm |
| `references/checklist.md` | Step 4: every rule a file must satisfy; also the audit when code exists |
| `assets/templates/` | Step 3: starting a chart, input, metric or algorithm file |
| `examples/sample-tree/` | Step 3: a generalized example of every file kind; adapt the central files from it, never carry over its values |

## Related documentation the project may have

- **Pages documentation, of any form** (a sitemap, route table, router file, navigation config, a pages tree from any tool): use
  its names and routes. A chart may navigate only to pages found there; a missing target is a needed page (open decision),
  never an invented route.
- **`design-algorithm`**, *only if such a skill is available*: use it to design and test any algorithm that is not standard and
  established; it replaces guessed heuristics with knowledge built from tests. Without it, test the algorithm yourself and show
  it to the user (`references/procedure.md`).

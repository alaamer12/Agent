# Discovery: find out what the project has before writing anything

Run this at the start of every analysis. The result is `_context.md`: one row per topic with the finding and its **basis**
(`observed`, `probed`, `stated`, `not found`). Why this comes first: every later decision (which pages a chart may link to,
which colors exist, whether dark mode is a requirement, how many decimals a hover shows, how much data a chart must survive)
depends on facts you would otherwise guess, and guessed facts in a spec become bugs in the build.

**Out of scope:** which tool or library draws the charts. Do not inventory chart libraries, their options or their defaults, and do
not let a spec depend on them; record the project's own needs, definitions and helpers instead.

**Standing note:** every example below is *illustrative*, written `[like this]` where useful. Charts live in web apps, native
mobile and desktop apps, terminals, notebooks, BI tools and printed reports; look for the equivalent in the project's own stack,
and treat an unlisted or hybrid finding as equally valid.

## Contents
- Procedure · Topics 1–10 · Recording · Greenfield projects

## Procedure

1. **Look at what you were given** (if it is a prototype, its structure is evidence of intent and its values are samples: `procedure.md`, "Production, not a copy of the source") (a file, a repository, a running app, screenshots, a description) and at the repository shape: top-level folders, the docs root, the stack's config files. Use search tools for the names below; confirm each hit by *reading* it, because a name match is not a finding.
2. **Check the user's message and attachments** for facts already given (a path, a design system, "dark mode only", "about a million rows").
3. **Record each topic** as found / not found, with the path or reason. "Not found" is a valid, useful finding.
4. **Only then** decide what to ask (`asking.md`): ask about gaps, never about findings.

## Topics

### 1. The source and any existing analysis tree
Look for `analysis/index.md` under the docs root (also `docs/analysis`, `documentation/analysis`). Found → **update, never
overwrite**: read `index.md`, `_context.md`, `_conventions.md` first and merge. Not found → create. If there is no docs root at
all, ask where documentation lives (suggest `docs/`).

### 2. Pages documentation, in any form
Do not assume pages are documented and do not assume what the documentation is called or which tool made it. Look for anything
that describes the product's pages, screens or routes: `[a sitemap]` · `[a route table or router file]` · `[a navigation or menu
configuration]` · `[a pages or screens document, from any tool or written by hand]` · `[a design file's screen list]` ·
`[a README section on pages]` · whatever the user names.
- Found → read it. Use **its page names and routes** for the `page:` field and for any redirection target. A chart may navigate only to a page described there (or to an in-place panel the project really has).
- Not found → say so in `_context.md`. Name pages after the product's own navigation (menu labels, route definitions in code) or ask. **Document no redirection**, and do not invent target routes. If a chart is *meant* to navigate (the user says so, or code shows it), record the destination as a **needed page** under open decisions. Do not create it.

### 3. Design system, brand and color
Search for design tokens, theme files, a design-system or brand folder, palette or color definitions, in whatever form the stack
uses: `[CSS custom properties]` · `[a utility-framework theme config]` · `[native color resources or asset catalogs]` ·
`[a cross-platform theme object]` · `[design-token JSON]` · `[a component-library theme]` · `[a Storybook or Figma export]` ·
`[a brand.md]`.
- Found → record **where**, which token groups exist (categorical, status, sequential, surface, text), and which themes they cover. Docs refer to **token names or roles**, never to copied hex values.
- Not found → **do not invent a brand**: no palette, no hex codes. Write color **roles** only, mark "design system: not found", and open a decision. If the user asks you to propose one, that is a separate, explicit task.
- Found but partial → use what exists and list the gap as an open decision.

### 4. System requirements: themes, locale, viewport, accessibility
Charts must adapt to what the system actually requires. Look for:

| requirement | where it shows up |
|---|---|
| themes (light, dark, high-contrast) | `[a theme provider]` · `[the platform's appearance / color-scheme setting]` · token files with variants · a theme toggle |
| locale, text direction | i18n config, locale files, `[right-to-left layout settings]`, language of the data |
| week start, date formats | locale settings, formatter utilities |
| time zone | how timestamps are stored and displayed; a user or org zone setting |
| currency and units | formatting utilities, conversion tables |
| viewport and touch | `[responsive breakpoints]` · `[size or window classes]` · mobile support statements · the platform's minimum touch-target size · gesture handling |
| accessibility | contrast requirements, keyboard support, reduced-motion handling, color-blind considerations |
| export / print | existing export features |

Record each as found / not found. A requirement the system does not have is **not** invented, but note it if the user says it is planned.

### 5. Scale and performance
Performance has several dimensions, and a spec that ignores them fails the first time real data arrives. Learn which matter here:

| dimension | what to find out |
|---|---|
| **data volume** | rows or events per entity now, typical and maximum, and how fast it grows |
| **cardinality** | how many series, categories or distinct values a chart may face (and how that changes) |
| **marks per view** | how many visual objects a naive rendering would create. One object per datum collapses at large counts (thousands to millions in a small window) |
| **render and redraw cost** | objects or elements per view, how often the view redraws, animation |
| **interaction latency** | hover, brush, filter and legend response while the data is large |
| **update cadence** | static, batch, or live streaming; cost of refreshing in place |
| **compute cost** | what the calculation costs, and where it runs (client, server, pipeline) |
| **payload and memory** | size of the view-ready data sent to the chart; memory on the target device |
| **device class** | the weakest target (low-end mobile, large dashboards on wall displays) |
| **cold start and caching** | time to first chart; freshness vs cost of cached results |

How to learn: read the data (counts, ranges, growth: `data-verification.md`), look for existing performance work in the code
(pagination, aggregation endpoints, downsampling, caching), and **ask for budgets and expected scale** if neither shows it
(`asking.md`). Record in `_context.md`: expected volume range per entity, the weakest device, and any stated latency or payload budget.
In the chart files, document **how each chart stays usable as volume grows**: the representation by volume tier, as a contract
(`dynamic-helpers.md`, `level-of-detail`), for example `[per-datum marks while few]`, `[binning or aggregation]`, `[shading
regions by density rather than creating an object per datum]`, `[downsampling that keeps extremes]`, `[aggregating before the
data reaches the view]`. The thresholds between tiers are **named parameters set from measurements or the user's answer**, never guessed.

### 6. Number and unit display
How values are shown (the numbers in a hover, on an axis, in a table, in an export) is a **project decision**, not a default
to invent. Look for existing formatters, design-system rules, locale settings and what the current UI does. If the project does not
show it, ask. Dimensions to settle, per kind of value (count, ratio or percent, currency, duration, date and time, very large or
very small numbers):
- how many decimals or significant digits, **separately for tooltip, axis, table and export**
- rounding rule; when to switch to compact notation; thousands separators and the decimal mark (locale)
- units and where they go; negative numbers; how null, zero and "too few" are written
Record the answers in `_conventions.md` (number-display table) with their basis, and in `_context.md`'s question log.

### 7. Existing chart helpers and anti-patterns
Search chart modules for palette arrays indexed by position, fixed tick lists, fixed slice counts, per-theme color literals,
hard-coded decimals, one-object-per-datum rendering of large data, formatters, a color utility, a shared chart config. Record what
exists (it becomes `_helpers.md` status `found`) and the **anti-patterns found**, so the spec does not copy them.

### 8. Registries and enumerations
Where the entities that become series live (channels, regions, categories, plans): a registry table, an enum, a config. Record
**where**, not the members: charts must work for any number of members.

### 9. Interactions already present
Search chart code for tooltips, legend behaviour, zoom/pan, click handlers, navigation, brush, drill-down, controls (tabs,
selects, toggles). These define the alias catalog (`_interactions.md`). If nothing but tooltips and legends exist, that is the
catalog; do not add click-through or zoom.

### 10. Existing handling of empty, low, high and error data
Search for empty-state messages, loading and error components, minimum-sample rules, truncation or "show more" behaviour. They
are evidence for `_states.md` conditions and for each chart's concrete treatments. The data itself: `data-verification.md`.

## Recording: `_context.md`

```
| topic | finding | basis |
|---|---|---|
| Documentation root | docs/ | observed |
| Pages documentation | none found; consequence: no redirections documented | observed |
| Design system | tokens at <path>: categorical, status, sequential; light + dark | observed |
| Scale | listings ~<n> per day per channel, growing ~<x>%/month; weakest device: <…> | stated |
| Number display | decided per kind (see _conventions.md); question log below | stated |
| …
```
Plus a **Questions asked and answered** table (question · answer · date) so a later run does not ask again.

## Greenfield projects

If almost nothing exists: say so plainly, ask the few questions that change the spec (`asking.md`), write roles instead of values,
list every gap as an open decision, and proceed. A tree built on honest "not found" rows is more useful than one that pretends
the project is further along.

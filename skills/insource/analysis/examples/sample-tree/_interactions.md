# Interaction catalog (single owner, abstraction)

Aliases name interaction patterns. The catalog belongs to **the project**: it holds the patterns the project's charts
actually use and grows when a chart introduces a new one. Each alias is an **abstraction with slots**: it defines the
behaviour once and says what a chart must supply. A chart's Interaction section is the **concrete** side: it fills the
slots and states exceptions, nothing more. It never restates behaviour and never lists aliases it does not use.

## Catalog

| alias | pattern | behaviour (defined here, never restated) | state | chart fills (slots) |
|---|---|---|---|---|
| **H** | hovering | desktop: pointer move shows a guide at the position and a tooltip; touch: tap pins a bottom sheet with the same content, dragging along the axis scrubs. The guide is **part of H** (a chart does not list it as a mark). The tooltip carries unit, sample size and provisional flag, and **appends the message of any data state** affecting the hovered unit (taken from the chart's States row) | none | tooltip **fields**; **guide form** only if not the plain one (spans panels, snaps to milestones, cell highlight) |
| **S** | selecting | the legend toggles a series; double-click or long-press isolates it; the selected series stays emphasized and the others recede; a "show all" restores | local | which **entities** can be selected (and which cannot be hidden) |
| **T** | timeframing | switch the time window or granularity a chart covers, through tabs or chips | URL | the **options** |
| **M** | measure switching | change which measure a chart plots, or how it is scaled | URL | the **options** (measures, scales) |
| **F** | scope filtering | page-level filters narrowing the data of every chart on the page; defined in the page's `index.md` | URL | nothing, unless the chart ignores a page filter (then say which, with the reason) |
| **V** | variation switching | change the chart's variation | URL | the **variations** (they are listed in the chart's Variations section) |
| **P** | panning | move the visible window along an axis without changing its extent (drag, shift + wheel / horizontal drag) | local | *no documented chart yet* |
| **Z** | zooming | magnify the visible extent of data already loaded (ctrl/⌘ + wheel, drag-select / pinch) | local | *no documented chart yet* |
| **C** | clicking through | activate a mark to open detail: navigate to a page or open an in-place panel | none | *no documented chart yet*; when used: the **redirections** (below) |

P, Z and C stay as standard patterns, **not requirements**. A chart uses one only when the project implements it.

## How a chart's Interaction section reads (concrete)

```
| alias | fills |
|---|---|
| H | tooltip fields: …  · guide: …(only if not the plain one) |
| S | selectable: …  |
| M | options: … |
| F | page filters (<page>/index.md) |
```
plus `[EXCEPTION]` rows for deviations (for example a touch layout) and the URL parameters it uses (by registry name).

## Shared rules

- Hover is never the only way to read a value; the table export always exists.
- Touch: vertical drag always scrolls the page; targets meet the minimum touch-target size recorded in `_context.md`; if a layout cannot reach that, the **layout** adapts (an `[EXCEPTION]` in the chart).
- Keyboard: arrows move between points, Enter activates (C), Esc closes the tooltip or sheet, legend entries are focusable.
- State: the URL holds T, M, F, V; S (and P, Z when used) are local and reset when URL-held state changes.
- A control that changes what is plotted (T, M, F, V) belongs to the page or chart, not to a gesture.

## Shareable-state parameter registry (URL query parameters in this web example)

Parameter names are defined once; a chart lists the names it uses and, where values are chart-specific, nothing else.

| parameter | alias | values | where defined |
|---|---|---|---|
| `channels` | F | list of channel registry ids | every page |
| `zone` | F | IANA zone id | pages where time of day matters |
| `tier` | F | price-tier id | pages that filter by tier |
| `measure` | M | measure ids of the chart (for example `count`, `share`, `volume`, `sale_rate`, `price`, `competition`) | the chart's M slot |
| `scale` | M | `absolute` \| `index` | charts that offer an index |
| `tab` | T | tab ids of the chart | the chart's T slot |
| `view` | V | variation ids of the chart | the chart's Variations section |

## Redirections (only for C that navigates)

A chart that uses **C** and navigates gets a *Redirections* subsection: trigger · destination page · URL pattern ·
parameters carried · how it opens · what the destination shows (its count matches the number clicked) · what happens on
return. A chart that does not navigate has **no** Redirections subsection; an in-place panel is described in the chart's
Interaction fills.

## Derived content

The **used by** list of each alias is not stored here: it is derived from the charts' Interaction sections when needed.

## Adding an alias

Name the pattern; define its behaviour, state, and slots here; then charts fill the slots.

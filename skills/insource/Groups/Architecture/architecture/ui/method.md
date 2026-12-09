# UI Architecture Pillar

## 1. Overview & Philosophy

The **ui** pillar defines the visual and interaction contract for applications that actually have a
visual interface. It covers the behaviors users experience as quality: preserved state when they
navigate, no layout jump while data loads, text that wraps or truncates instead of clipping, empty
slots that take no space, a consistent icon language, and correct directionality in every locale.

The pillar's doctrine:

- **Activate first.** CLI tools, headless daemons, workers, and RPC services skip this pillar
  completely. UI rules exist only where a person actually sees a screen.
- **Zero layout shift is a contract.** Every content container has a sibling skeleton with the same
  footprint (aspect ratio, height, radius); they toggle without unmounting or moving neighbors.
- **State survives navigation.** Scroll position, loaded lists, filters, and search text are kept;
  returning to a view never forces a refetch of identical data.
- **Containers size to content.** No fixed heights on text containers; long unbroken strings break
  gracefully; breakpoints and spacing come from tokens, not magic numbers.
- **Two text modes only.** Wrapping for primary content, capped lines plus ellipsis for metadata
  chips and labels. Mixing them ad hoc is a defect.
- **The sub-text slot is the error surface.** Primary text owns the title; the sub-text slot owns
  metadata and the external/fix error message, and collapses to zero footprint when empty.
- **Directionality is declared once.** Set the root flow direction; use logical start/end
  properties; isolate mixed bidi content so numbers and punctuation do not reorder.
- **Icons are a three-tier system**, and every interactive icon defines normal, hover, and disabled
  states rather than inheriting whatever the platform does.
- **Boundaries held against siblings:** `accessibility` owns user overrides (contrast, fonts,
  density, zoom) and wins over this pillar's defaults; `display` owns what string fills a slot;
  `media` owns image/font/embed delivery; `cross-platform` owns platform divergence.

**Owns:** data fetching/state preservation/invalidation, responsiveness and screen geometry,
skeleton and loading feedback, typography/truncation/slots, icon tiers and states, illustration
conventions, i18n/RTL mechanics, theming/contrast defaults.

**Does NOT own:** accessibility overrides (`accessibility/`), notation and formatting
(`display/`), asset pipelines and brand marks (`media/`), native platform differences
(`cross-platform/`), error payload content (`error/`).

## 2. Directory Structure & Assets

```text
ui/
├── method.md                                                  # This file: doctrine and workflow
├── assets/
│   └── templates/
│       └── ui-contracts-template.md                           # Binding document template
├── references/
│   └── ui-principles-reference.md                             # The eight UI contract dimensions
└── examples/
    └── ui-walkthrough.md                                      # Worked activation, CLS, i18n, snippets
```

## 3. Workflow & Conversational Discovery

When the parent `architecture` skill routes to this pillar:

1. **Activation Gate:** Confirm the application has a visual UI. If it is a CLI, daemon, worker, or
   headless service, stop and record that the pillar does not apply.
2. **Pre-Analysis:** Inventory routes/screens, shared components, design tokens, breakpoints,
   loading states, icon sets, locale and direction support, existing error surfaces, and the
   framework/version in use.
3. **Contextual Interview:** Ask Step 3 of
   [`../references/discovery-interview.md`](../references/discovery-interview.md): target platforms
   and breakpoints, state-preservation expectations, loading feedback, text overflow needs, icon and
   illustration conventions, and the locale/direction matrix.
4. **Live Web Research:** Verify the confirmed framework's current idioms:
   `"<framework> <version> layout server components"`, `"<framework> skeleton loading CLS"`,
   `"<framework> logical properties RTL"`, `"<framework> list virtualization"`.
5. **Author Specification:** Draft `<docs>/architecture/ui-architecture.md` (or the agreed docs
   root) using [`assets/templates/ui-contracts-template.md`](assets/templates/ui-contracts-template.md).
   Include the skeleton pairing table, the breakpoint/token map, the text-mode table, and the
   locale/direction matrix.
6. **Cross-Check:** Confirm the accessibility overrides are not contradicted, the display pillar
   supplies slot content rules, media supplies asset posture, and every loading state has a matching
   skeleton.

## 4. Core Contracts

| Contract | What the document must state | Failure it prevents |
|---|---|---|
| Fetching and invalidation | Cache lifecycle, stale-while-revalidate, mutation/lifecycle invalidation, rollback | Refetch storms; stale screens; lost state |
| State preservation | What survives navigation and where it is stored | Users redoing work on every back press |
| Responsiveness | Breakpoints, fluid sizing, overflow behavior, density units | Clipping, stretched-mobile layouts |
| Skeleton pairing | One skeleton per content element, exact footprint, toggle rule | Layout shift and false "empty" screens |
| Typography and truncation | Wrap vs capped-lines mode per component class | Mid-word clipping; unscannable cards |
| Sub-text slots | Primary/secondary/tertiary slots; error binding; zero-footprint empty state | Cramped cards; error text with nowhere to go |
| Icons | Three tiers, required states, sizes and stroke rules | Inconsistent affordances |
| i18n and direction | Root direction, logical properties, bidi isolation, font fallbacks | Reordered numbers; mirrored-layout bugs |

## 5. Route Map

| File | Read when |
|---|---|
| [`references/ui-principles-reference.md`](references/ui-principles-reference.md) | Designing any contract above or resolving a conflict between them |
| [`assets/templates/ui-contracts-template.md`](assets/templates/ui-contracts-template.md) | Authoring `ui-architecture.md` |
| [`examples/ui-walkthrough.md`](examples/ui-walkthrough.md) | A worked activation, breakpoint, skeleton, and RTL pass would help |

## 6. Cross-Pillar Reconciliation

- **`accessibility/`** — contrast, font, density, zoom, and motion overrides replace this pillar's
  defaults; this pillar defines the baseline those overrides act on.
- **`display/`** — notation level, formatting, and locale display decide what string fills a slot;
  this pillar owns the slot, its width budget, and its overflow behavior.
- **`media/`** — LCP candidates, format pipeline, space reservation, and font delivery belong to
  the media pillar; the UI contract consumes them.
- **`cross-platform/`** — platform widgets and window behavior come through View Barrels; the UI
  contract stays platform-neutral where the shared layer lives.
- **`error/`** — the external message and fix hint bind to the sub-text slot; the UI never invents
  error copy from internal diagnostics.
- **`testing/`** — conformance tests cover skeleton pairing, overflow strings, and bidi samples.

## 7. Evidence Standard

The document is proven by a component inventory mapped to the contracts, the skeleton pairing table,
measured or asserted zero-CLS behavior, worst-case text strings per locale, the direction matrix with
mixed-bidi samples, and the token references used instead of hardcoded dimensions. A UI architecture
that names no skeleton pairing or locale sample is an opinion about layout, not a contract.

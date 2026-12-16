# The Dev Dock — one home for every prototype control

Loaded when scaffolding any prototype project, and whenever tempted to render a control that
manipulates the *prototype* rather than doing the *product's* work.

## The rule

**A prototype is a projection of the product, not a place to add product functionality.** Every
meta-control — the `?filled` data toggle, story inspection tools, cross-app navigation, font and
theme pickers, viewport info, state shortcuts — lives in exactly one component,
`assets/dev-dock/devdock.js`, or in the URL. A page's render template emits **zero** meta-control
UI.

The failure this kills is measured, not hypothetical: in a generated 42-page prototype the
sparse-state toggle link — "↺ clear data", a `<a>` with `href="?"` — was pasted into **8 page
content templates**, inside the header block above each `<h1>`, complete with the full
`inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-slate-100 …` class soup repeated
verbatim 8 times. Eight edits to change the wording; it had already drifted (one copy lost its
suffix). That link is prototype chrome: it should never have existed inside a page at all.

Two corollaries:

- **The dock is mounted, never written.** Copy `devdock.js` into the project (`shared/js/` in
  multi-app, `js/` in single-app) and load it on every page. Do not re-implement its pill,
  panel, or tabs per page or per app.
- **No per-page toolbars.** The older pattern of body-injected chrome (`sy_toolbar` bottom-left,
  apps switcher bottom-right) is retired: those tools are dock tabs now. Their **URL params are
  unchanged** — `sy_*`, `apps_toolbar`, `filled` remain the contracts; only the UI moved.

## The wiring contract

The dock and the project never call each other's internals:

| concern | owner |
|---|---|
| what the controls look like, where the dock sits, keyboard toggle | `devdock.js` |
| what the params mean, parsing, re-render on change | the project's state helper (`_app.js` / `_app_core.js`) |
| the current state itself | **the URL** — single source of truth |

- Dock controls write query params via `history.replaceState` + a dispatched `popstate`, so a
  page using the standard `mountState` contract re-renders with no reload. If a project listens
  only on load, the change lands on next navigation — still correct; never let the dock mutate
  project DOM to fake reactivity (except `--font`/`data-theme`, which it owns, see below).
- Every value the dock shows is read back from `location.search` — after `popstate`/`hashchange`
  the open panel re-renders, so the URL stays authoritative even when the person edits it by hand.
- `?dock=hide` removes only the dock UI, not its URL effects or declaration API. Font, theme,
  page state, and story tools still apply. Removing that param restores the same dock instance.
  Gallery previews load the dock script with `dock=hide`; hiding controls never disables state.
- Render product content into its own root (`.app` in the starter), never replace `document.body`.
  After rendering, dispatch `prototype:render` so the dock refreshes its inventory before story
  isolation moves components inside the product root. The dock stays outside that root.

## Tabs that ship in the template

| tab | writes | notes |
|---|---|---|
| **States** | declared state params, `?filled=1` on/off; shows every current param with per-param clear; copy-URL; reset | page state trees arrive via `DevDock.declare({ states: [{key, label, values}] })` — from `specs.js` or the page module; the dock renders the pickers, a page never does |
| **Stories** | `?story_id=<id>` (+ that story's state params) | inventories components automatically from `[data-story]` on the page, enriched by `declare({ stories: [{id, states}] })` for per-state links; "Full page" clears isolation |
| **Fonts** | `?font=<Family>`, plus `--font` on `<html>` live | ten curated options; RTL documents get the Arabic-capable set (Cairo, Tajawal, IBM Plex Sans Arabic, …); `?fonts=ar` forces it on an LTR page. Names are validated against the curated list before any network fetch. |
| **Story tools** | `sy_bg`, `sy_grid`, `sy_outline`, `sy_inspect` | UI only — the stage mechanism stays in the project's story isolation code |
| **Apps** | navigation to sibling apps | configure `window.DevDockInit = { apps: [{name, url, current}] }` before the script loads |
| **Theme** | `?theme=light|dark`, plus `data-theme` on `<html>` live | pairs with the `[data-theme]` token blocks required by `zero-duplication.md`. Also hosts the **palette browser**: every color custom property that resolves on `<html>`, shown as a live swatch, click copies `var(--name)` — zero swatches found means the project failed the Palette Law and must define its palette before page work continues |
| **Viewport** | reads only | live window size vs the pinned `frames` targets (drift in px), plus the framing law: screens stay frameless, device framing is presentation-layer |
| **Device** | `?device=`, `?orientation=`, `?device_status=`, `?device_theme=` | context-aware device mockup picker (9 phone/tablet presets) + orientation + chrome toggles. Enabled only on device-capable surfaces — `?surface=mobile\|tablet` wins, then `DevDockInit.surface`/`declare({surface})`, then an `/mobile//tablet/` path; everywhere else the same controls render disabled with the declaration hint. Requires `devframe.js` loaded to actually frame — the tab says so when it isn't. Params are written through the normal `Q.write` contract; pan/zoom is mechanics and never enters the URL |
| **Dock** (bottom) | — | shortcuts, persistence notes, extension API |

The font and theme tabs apply their values live because those are CSS-level side effects with no
project mechanism to delegate to; `devdock.js` applies them at boot and on every URL update,
including browser history and reset, even with `dock=hide`. Clearing a choice restores the
project default. Everything else is param-writing only.

## Mounting

Script tag order in every page's thin HTML, after the app's own modules:

```html
<script type="module" src="/js/_app.js"></script>   <!-- or the page module -->
<script src="/shared/js/devdock.js"></script>
```

Plain `<script>` (not module) so it mounts regardless of module timing, last so `body` exists.
`window.DevDockInit` must be set before that tag. In multi-app suites one copy lives under
`shared/` and every app loads it with the same `DevDockInit.apps` list — one dock configuration,
N apps.

**Optional: `devframe.js` + `devframe.css`** — the device-frame layer behind the dock's Device
tab. Copy both into the project next to `devdock.js` and load them (same plain-script rule) on
surfaces declared mobile/tablet; on web/desktop pages simply don't load them — the tab detects
the surface kind itself and disables its controls when framing cannot apply. The frame is
presentation chrome: it reparents the page's DOM into `#app-root` inside the device screen and
restores it when `?device=` leaves the URL. Nodes that must stay outside (the dock host, a
page's own fixed chrome) are never moved — mark any other exception with `data-devframe-skip`.
Its params (`device`, `orientation`, `device_status`, `device_theme`) are chrome state and
belong in the URL like every other dock control.

## Extending without duplicating

The standard channel is **declaring**, not coding UI. `specs.js` (or a page module) hands the
dock its own state trees and story inventory, and the dock renders the controls:

```js
DevDock.declare({
  states:  [{ key: 'status', label: 'Status', values: ['pending', { v: 'failed', l: 'Failed' }] }],
  stories: [{ id: 'funds-table', states: [{ l: 'loading', q: { status: 'loading' } }] }],
  frames:  { mobile: 390, desktop: 1280 },
});
```

Declaring data is safe; the failure mode is a page building its own switcher markup instead.
`registerTab({ id, label, icon, render })` remains for genuinely custom views — a tab whose
controls work by writing query params through `DevDock.params.write(...)`:

That is the entire sanctioned way to add prototype UI. If what you are about to render is a
control *about the prototype* — toggle, switcher, picker, debug ribbon — it is dock content, or
it is nothing (a bare URL param is a perfectly good interface). If it is part of the product's
own surface (a real filter, a real settings control), it belongs in the page — the test is
"would this control exist in the shipped product?"

## The accent is never hardcoded

The dock chrome adapts to the prototype's own brand, resolving in order: explicit
`DevDockInit.accent` → the page's brand token (`--accent`, `--brand`, `--primary`, …) →
`<meta name="theme-color">` → the most vivid color token on `<html>` → neutral slate. A dock
copy-pasted from a template must never ship a foreign brand green — the Palette Law in
`zero-duplication.md` makes the page's tokens the source, and the dock reads them like any
other consumer.

## Persistence split

Dock ergonomics (edge, position, panel size, last tab) persist in `localStorage` — they are
preferences of the person at the machine. Prototype state (data, theme, font, story, tools)
persists in the URL — it is reproducible for anyone who opens the link. Never invert this: a
`filled` choice kept only in localStorage makes shared URLs lie about what they show.
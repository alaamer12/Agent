# The two shared kits — states and feedback

Playfile's only allowed shared code. Plain scripts + stylesheets in `assets/`, copied into
every surface folder, extended — never forked per screen. Two kits are universal (states,
feedback); a third, device-studio, joins on mobile/tablet surfaces.

## Kit 1 — `states.js` / `states.css`: the state registry and surface renderer

### The registry

One global table, declared once in `states.js`, mapping **page name → its states**:

```js
window.PF_STATES = {
  home: {
    states: {
      loading: { label: "Loading" },
      empty:   { label: "Empty" },
      error:   { label: "Error" },
    },
  },
  search: { states: { /* … */ } },
};
```

- **Page name** = the filename without `.html`. The kit derives it from `location.pathname`; a page
  with no registry entry simply has no states — valid, not a defect.
- **State ids** are ASCII slugs (`loading`, `empty`, `error`, `offline`, `denied`…). **Labels** are
  what the gallery chips show — write them for the reviewer.
- This table is the *single source* for both halves of the contract: `?state=<id>` on the screen,
  and the chips `index.html` builds. They cannot disagree because they read the same object.

### What `?state=` does

On load the kit reads `?state=`, looks the id up in the page's registry entry, and draws the
matching surface into the screen's surface host — `[data-pf-host]` if the page marks one
(device screens mark `#app-root`), else `.pf-frame`, else `main`, else `body`:

| Surface kind | Draws | Use for |
|---|---|---|
| `hint` | Centered muted line + optional action | Loading, empty, no-results — wherever arriving content has no stable shape |
| `shimmer` | Skeleton blocks in the exact boxes content will occupy | Decks, grids, lists with known geometry — chrome never shimmers |
| `full` | Full-frame surface (illustration slot + sentence + retry) | Conditions that keep the whole screen out of its normal content |

A registry entry may also carry a `surface` config (`{ kind, text, action }`) so the kit draws
without the screen writing markup; screens needing bespoke states read `PF.state()` inside their
own `render()` instead. Invalid `?state=` values fall to the default render silently — never a
blank, never a warning.

### The rules the kit enforces

- States the request cannot genuinely produce are not declared. `?state=error` exists only where
  this screen can actually fail.
- Copy comes from the product's own strings (its i18n files, its error contract) — the kit is a
  renderer, not a copywriter.
- The kit also owns the seeded `?filled=` helper and the remembered-`?theme=` helper so no screen
  re-implements them (see `url-state.md`).

## Kit 2 — `feedback.js` / `feedback.css`: affordance wiring

Every interactive pattern a review screen needs, declared in markup, wired once:

| Pattern | Markup | Behavior |
|---|---|---|
| Toast | `data-pf="toast:Copied"` on any clickable | Transient bottom pill, auto-dismiss |
| Toast (danger) | `data-pf="toast!:Delete failed"` | Same, danger-styled |
| Sheet | `data-pf-sheet="panel-id"` opens; `#panel-id` is the sheet node | Backdrop + slide-up panel, tap-outside closes |
| Menu | `data-pf-menu="menu-id"` | Anchored dropdown, outside-click closes |
| Confirm | `data-pf-confirm="Delete this item?"` | Modal confirm; `data-pf-onconfirm="…"` callback name |

Rules:

- **Screens declare, the kit wires.** A screen adds the attribute and the node; it never writes
  toast/sheet/menu logic. New pattern needed? Add it to the kit once, then use it everywhere.
- **Honest controls stay honest.** A control that does nothing in the review must be disabled or
  state-forced — the kit gives you `?state=` for the forced version; do not leave dead clicks.
- **Feedback is prototype-grade.** It proves the interaction shape, not the product's real
  implementation — timing, haptics and persistence belong to the real build.

## Kit 3 — `device-studio.js` / `device-studio.css`: the mobile/tablet simulator shell

Only on surfaces whose product is a mobile or tablet app. Where kits 1–2 decorate a screen,
this kit IS the screen's frame: it wraps the page's `#app-root` in the studio chrome — device
dropdown (9 phone/tablet presets), framed/frameless mode, 90° rotation, status-bar toggle,
infinite pan/zoom canvas with hand mode, studio light/dark theme — and moves `#app-root`
inside `#sim-screen`.

Contract:

- **`#app-root` is the only mount point.** The screen file's body holds nothing else; the kit
  relocates it into the device screen. Screens never touch `.sim-*` markup, styles or
  behavior — the shell is vendored DO-NOT-EDIT, like the template's own banners say.
- **Hosts are marked, not guessed.** The kit ensures `data-pf-host` on `#app-root` (state
  surfaces draw inside the app area) and sets `data-pf-frame` on `#sim-screen` (feedback
  overlays cover the whole device screen). Kits 1–2 resolve these attributes before
  `.pf-frame`/`body`.
- **Chrome params are reviewer controls, not screen states.** `?device=<id>` and
  `?orientation=portrait|landscape` pick the frame for this open; everything else (device,
  orientation, framed-ness, studio theme, hidden toolbar) persists in `localStorage`
  (`sim_device_studio_v3`) across screens — the same remembered-identity idea as `?theme=`.
  They are documented in the gallery notes panel, never declared in `PF_STATES`.
- **CDN deps:** lucide (shell icons — call `lucide.createIcons()` after `render()`) and
  panzoom (a built-in JS fallback covers an unreachable CDN). Same disclosed-CDN policy as
  the other kits.
- **Web/desktop surfaces never load it.** The kit is inert on a page without `#app-root`;
  `screen.html` simply doesn't include it.

## What never goes in the kits

- Product logic, data fetching, routing — there is no backend; `?state=` *is* the data layer.
- Screen-specific styling — kits style their own surfaces (`.pf-st-*`, `.pf-fb-*`) and stop there.
- Anything only one screen uses — that stays inline in the screen until a second screen needs it;
  then it graduates into the kit.

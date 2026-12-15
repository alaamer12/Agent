# The two shared kits — states and feedback

Playfile's only allowed shared code. Two plain scripts + two stylesheets in `assets/`, copied into
every surface folder, extended — never forked per screen.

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
matching surface into the screen's frame host (`.pf-frame` if present, else `body`):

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

## What never goes in the kits

- Product logic, data fetching, routing — there is no backend; `?state=` *is* the data layer.
- Screen-specific styling — kits style their own surfaces (`.pf-st-*`, `.pf-fb-*`) and stop there.
- Anything only one screen uses — that stays inline in the screen until a second screen needs it;
  then it graduates into the kit.

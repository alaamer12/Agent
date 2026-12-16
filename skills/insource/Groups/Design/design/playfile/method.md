# playfile — a folder of screens, a live index, shared state & feedback kits

A playfile is a design-review surface, not a product and not a prototype system: a folder — `designs/`
by default — holding **one HTML file per screen**, a shared `assets/` kit, and an `index.html`
gallery that *is* the review dossier. Every meaningful state is reachable by URL alone
(`home.html?state=error`), and the gallery's state chips drive those same URLs inside live iframes.
Double-click any file: it opens, it works, no build step, no server.

```
designs/                        <- the project's design-review folder (use what exists; else ./designs/)
  index.html                    <- THE dossier: screen cards, live iframe previews, state chips, notes
  home.html                     <- one file per screen
  search.html
  settings.html
  assets/
    states.js                   <- state registry + surface renderer  (?state= contract lives here)
    states.css
    feedback.js                 <- affordance kit: toasts, sheets, menus, confirms — wired once
    feedback.css
    device-studio.js/.css       <- mobile/tablet surfaces only: simulator shell around #app-root
    <project images / fonts>
  admin/                        <- optional second surface: own index.html + screens + assets/
    index.html
    overview.html
```

`/design prototype` is the same idea grown into a system (dock, spec-driven state trees, story
catalogs, JS modules, dedup guards). **playfile is the review surface you build before any of that
machinery is worth it** — files, two shared kits, and a gallery that makes every state one click
away. The boundary rule both keep: every meaningful state is reachable by URL alone.

## The seven laws

1. **The index is the dossier.** `index.html` carries everything a review needs and more: a header
   (product name, what the surface is, link to the governing spec), one card per screen — surface
   tag/route, title, one-line intent, an Open button — each with a **live scaled iframe preview**
   and a **state strip** of chips built from the shared state registry, plus a notes panel for
   decisions, open questions and provenance when the project iterates waves. No `README.md` is
   required; if the project keeps decision docs, the notes panel links them. Anatomy and template:
   [`assets/index.html`](assets/index.html), [`references/gallery-index.md`](references/gallery-index.md).
2. **One file = one screen, project-shaped.** The skeleton matches the product's real
   viewport shape. Mobile/tablet surfaces start from `assets/screen-device.html`: the
   device-studio kit wraps `#app-root` in a real simulator chrome — device frames for
   phones and tablets, portrait/landscape, pan/zoom canvas, status bar — so every mobile
   screen is reviewed inside an actual device, not a styled div. Web/desktop surfaces
   start from `assets/screen.html` and render plain (its `.pf-frame` remains for a quick
   centered-column mock). Inline `<style>` for the screen's own rules and role-named
   tokens; shared behavior arrives through `assets/` links — never copied into the file.
   No build step, no server, no shared JS *module system* — the kits are plain scripts.
3. **The URL is the state — through the registry.** `assets/states.js` holds one table mapping
   each page to its states (`{ id: { label, surface } }`). `?state=<id>` forces the surface on a
   cold open; the index reads the same table to render chips, so the strip and the URL can never
   disagree. The full contract — param naming, invalid→default, click path = cold path, seeded
   `?filled`, remembered theme — is [`references/url-state.md`](references/url-state.md).
4. **States are kit-drawn surfaces.** Loading, empty, error and hint states render from
   `states.css`/`states.js` (skeleton shimmer, centered hint line, full-screen surface) — screens
   *declare* states in the registry, the kit *draws* them. Chrome never shimmers; a skeleton
   occupies the box the arriving content will occupy. A state the request cannot genuinely produce
   does not exist — faking one teaches the reviewer a lie.
5. **The kit owns behavior once.** `feedback.js` wires every affordance through data attributes
   (toast, bottom sheet, dropdown menu, confirm). A screen never re-implements a toast; when the
   kit lacks a pattern, extend the kit — never paste a second copy into a screen.
6. **Navigation is real, host-aware.** Screens link each other with plain `<a href>` — the
   product's navigation *is* the review path, and any file opens alone. Inside the gallery iframe
   a screen may `postMessage` a navigation event that `index.html` routes to the sibling file;
   outside the iframe the same link just works. The message is progressive enhancement, never
   required — `file://` iframes are opaque and direct opens must not depend on the parent.
7. **Design data is illustrative and says so.** Plausible real-shaped content in the product's own
   language and direction (an Arabic product stays `dir="rtl"`), never lorem ipsum; the index
   header banner records that numbers are design data. `?filled=<seed>` paints the crowded
   realistic case from a seed — the same link draws the same data forever.

## Where everything lives

| File | Purpose | Read when |
|---|---|---|
| [`references/url-state.md`](references/url-state.md) | The URL-state contract: param naming, `?state=`/`?filled`/`?theme`, click-path rule, acceptance check | Before writing any screen's params or the registry |
| [`references/gallery-index.md`](references/gallery-index.md) | `index.html` anatomy: header, screen cards, live previews, state strips, notes panel, the message router | Before writing or updating the gallery |
| [`references/shared-kits.md`](references/shared-kits.md) | The two kits' contracts: the state registry shape, surface kinds, feedback data-attributes | Before wiring `?state=` or any affordance |
| [`assets/index.html`](assets/index.html) | Gallery template: cards grid, iframe previews, state-strip builder, notes panel | Starting a surface |
| [`assets/screen.html`](assets/screen.html) | Screen skeleton: token block, optional device frame, kit links, one `render()` path | Starting a web/desktop screen |
| [`assets/screen-device.html`](assets/screen-device.html) | Device-screen skeleton: `#app-root` mount point, kit links, `render()` contract, chrome params | Starting any mobile/tablet screen |
| [`assets/device-studio.js`](assets/device-studio.js) / [`assets/device-studio.css`](assets/device-studio.css) | Device kit (mobile/tablet surfaces only): mounts the simulator chrome — device frames, pan/zoom, rotation, status bar — around `#app-root`; owns `?device=`/`?orientation=` | Copy into `assets/` when the surface is a mobile/tablet app |
| [`assets/states.js`](assets/states.js) / [`assets/states.css`](assets/states.css) | State kit: registry reader, surface renderer, shimmer/hint/full-screen styles | Copy into `assets/`, then declare states per page |
| [`assets/feedback.js`](assets/feedback.js) / [`assets/feedback.css`](assets/feedback.css) | Feedback kit: toast, sheet, menu, confirm via data attributes | Copy into `assets/` when a screen has affordances |

## Authoring order

1. **Pick the folder.** `designs/` at the project root (or the project's existing design folder).
   A second surface — an admin console, a marketing site — gets its own subfolder with its own
   `index.html` and `assets/`; surfaces never share a kit they don't share a design language with.
2. **Tokens first.** Role-named custom properties (`--brand / --surface / --ink / --line` plus the
   project's state colors) in each screen's inline block — or lifted into `assets/` when every
   screen shares them. State color is truth: success/warning/danger keep the same hue across
   themes and brand variants.
3. **Copy the kits, declare the registry.** `assets/states.*` + `assets/feedback.*` into the
   folder — plus `assets/device-studio.*` when the surface is a mobile/tablet app; fill
   `window.PF_STATES` (or the project's chosen global) with each page's states —
   this table is what the gallery's chips are built from.
4. **Write screens.** One file per screen, skeleton by surface shape
   (`screen-device.html` for mobile/tablet, `screen.html` for web/desktop), real
   `<a href>` navigation, `render(params)` as the single path for cold URL and click alike.
   Device screens style and script only inside `#app-root` — the `.sim-*` chrome is
   kit-owned and never edited per screen.
5. **Build the index.** Cards for every screen, notes panel for decisions/questions/provenance.
6. **Verify by URL.** Open `index.html`; click every state chip; then open each documented
   `?state=`/`?filled=` combination cold in a fresh tab. A chip that renders nothing is a defect —
   fix the registry or the screen, never ship the mismatch.

## Boundary with `/design prototype`

Use playfile while designs are *proposals under review*: a folder of files, two shared kits, a live
gallery — cheap to write, cheap to throw away. Move to `/design prototype` when the artifact needs
to *behave like the app at scale*: deep per-component state trees, story catalogs, a shared dock,
component builders, many routes kept honestly in sync — the moment the gallery's notes panel starts
reading like a spec document and reviewers ask for states that compose, the files want the system.
A playfile surface that graduates is rebuilt, not patched; its decisions carry over and get
recorded there. The two modes never contradict: `prototype` owns the machinery, playfile owns its
absence — down to the last shared script.

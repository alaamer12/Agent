# The gallery index — `index.html` is the dossier

One `index.html` per surface folder turns a pile of HTML files into a review: it shows every screen
live, exposes every documented state as a chip, and carries the decisions a reviewer needs. This
replaced the old per-wave `README.md` dossier — the gallery does that job *and* lets the reviewer
see the screens without opening them one by one.

Start from [`../assets/index.html`](../assets/index.html) — it is a working template, not a sketch.

## Anatomy, in order

| Section | Required | What it holds |
|---|---|---|
| Header | yes | Product badge (what this surface is — "mobile screens", "admin console"), title, one-paragraph subtitle stating what was built and against which spec, optional link to the governing design doc. |
| Status banner | yes | "**Design proposal for review.** All numbers, titles and stats are illustrative design data." The honesty the screens themselves claim. |
| Screens grid | yes | One card per screen file (below). |
| State strips | per card | Chips built from the shared state registry — one chip per declared state, plus a "Screen" chip for the default. Each chip retargets the card's iframe *and* its Open link to `screen.html?state=<id>`. |
| Notes panel | yes | 2–4 spec-blocks: decisions (dated, reversals kept and marked), open questions, provenance rules when waves iterate, token/identity tables when the wave introduces them. |
| Message router | yes | The ~20-line script that routes `postMessage` navigation events from inside preview iframes to the sibling screen file. Progressive enhancement only — never required for the files to work. |

## The screen card

```
┌─────────────────────────┐
│  [live iframe preview]  │  <- scaled to fit, pointer-events: none (it is a picture, not a toy)
├─────────────────────────┤
│ TAB 1 • /tabs/home      │  <- surface tag: route, tab position, or "sub-screen"
│ Screen title            │
│ One-line intent…        │  <- what the reviewer should notice, not a spec restatement
│ [ Open Screen ]         │  <- href carries the currently selected state
│ States — each is a URL  │
│ ( Screen )( loading )…  │  <- chips from the registry; .active marks the shown state
└─────────────────────────┘
```

Rules that keep the gallery honest:

- **The strip is generated, not handwritten.** Chips come from the same state table
  `assets/states.js` exposes (`window.PF_STATES` or the project's chosen global). A state declared
  in the registry but missing from the strip — or a chip with no working `?state=` behind it — is a
  defect. Never hand-write chip lists; they drift from the registry the moment a state is added.
- **Preview is a picture.** `pointer-events: none` on the iframe — the card is for looking; the
  Open button and the chips are for touching. (If a surface wants clickable previews, that is a
  deliberate choice, not the default.)
- **Launch link carries the state.** When a chip is selected, the Open button's `href` updates to
  the same `?state=` URL — what the reviewer previewed is what opens full-size.
- **Iframe scaling is presentation.** Fixed-height preview wrapper + `transform: scale()` so a
  440px device frame fits the card; the screen file itself never knows it is being previewed.
- **Screens stay chrome-free.** No "this is a prototype" banners inside screen files beyond the
  one-line design-data footnote — the index header owns the honesty statement.

## The notes panel

The gallery's equivalent of the old README's Decisions/Open-questions sections. Keep it short —
spec-blocks of 3–6 bullets each:

- **Decisions** — dated, one line each, reversals marked `REVERSED [date] → see #N`. The trail is
  the value; undated decisions get re-litigated every wave.
- **Open questions** — phrased so an answer is a decision, not a discussion.
- **Provenance** — only when the project iterates: which screens this wave owns, where unchanged
  screens still live, the copy-on-change rule.
- **Identity/tokens** — only when this surface introduces them: the token table and the
  "state colors never change" rule.

## The message router (why it exists)

A screen's bottom tab bar is real `<a href="other.html">` navigation. Inside an iframe that would
swap only the frame's content — wrong. So screens *may* `postMessage({ type: 'NAVIGATE', page: 'x' })`
on tab taps; `index.html` listens and retargets the originating iframe to `x.html`. Direct opens
(file://, new tab) never send the message — the plain href navigates normally. Both paths honest,
neither required for the other to work.

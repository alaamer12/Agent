# Viewport Sizing & Frameless Layout

> **What this owns:** the target dimensions per viewport, the frameless rules and the native affordances that replace device decoration, and how file count relates to viewport count. The URL-state contract is a different concern — see [`query-param-states.md`](query-param-states.md).

## Viewport definitions

| Viewport | Meaning | Layout width target | Notes |
|---|---|---|---|
| `desktop` (default) | The default webview frame inside any browser | Fluid, design for ~1280–1440px, with a sensible max-content-width (`max-width: 1200–1280px; margin: auto;` is typical) | No simulated browser chrome — it's a normal page. Should still be reasonably responsive down to ~768px unless the user only cares about one fixed width. |
| `tablet` | iPad-class viewport | ~768–834px wide, treat as portrait unless specified | Sits between mobile and desktop patterns — often a 2-column version of the mobile layout, or a narrower version of desktop. |
| `mobile` | Phone-class viewport | ~390–430px wide (iPhone-class), full-bleed | Design the layout itself for a single-column phone screen — sticky header, sticky bottom nav/tab bar, thumb-reachable primary actions near the bottom. |

Set the meta viewport tag on every file:
```html
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
```

## Frameless rules (critical)

"Frameless" means: no depiction of the device the page runs on. This includes avoiding:
- Rounded-rectangle phone bezels, camera notches drawn as UI, home-indicator bars unless they're a genuinely functional safe-area spacer.
- Fake browser toolbars/tabs/URL bars for desktop mockups.
- Drop shadows or perspective transforms that make the whole `<body>` look like it's "sitting" inside a device photo.

What frameless does NOT mean: skip realistic native affordances. Mobile and tablet mockups should still include, when relevant to the screen:
- `env(safe-area-inset-top)` / `env(safe-area-inset-bottom)` padding on sticky headers/footers.
- A sticky bottom tab bar or nav for app-like mobile mockups, sized ~56–64px tall plus safe-area inset.
- Touch-sized tap targets (44px+ minimum height for buttons/rows).
- `overscroll-behavior-y: none` on `html`/`body` to prevent rubber-band scroll bleed feeling like a webpage instead of an app, if the mockup is meant to feel like a native app screen.

For desktop, "frameless" mostly just means: don't wrap the page in anything. Build the actual page content edge-to-edge as it would appear in a real browser tab.

## Single-file vs multi-file responsive

- Single file, one viewport (most common default): fixed target width via the `.app`/container max-width, no need for extensive media queries.
- Single responsive file covering multiple viewports (only when explicitly requested): use responsive prefixes (Tailwind `md:`/`lg:`) or plain `@media` breakpoints in the CSS layers, designing the mobile layout as the base and progressively enhancing upward — this is more code than separate files but is what "one responsive file" means.
- Multiple files, one per viewport (default when multiple viewports are wanted but not explicitly "one responsive file"): each file is independently laid out for its target width, sharing the same visual language (colors, type, components) but not sharing markup structure. This is almost always less total code and less risk of layout bugs than forcing one DOM to reflow across all three breakpoints, which is why it's the default multi-viewport approach for this mode.

## Embedding a screen at a smaller size

These dimensions describe the screen's *own* viewport, and they hold when a screen is embedded somewhere else — a gallery preview of a mobile file must still lay out at 412×850, never at the size of the box showing it. The scaling mechanics for that case belong to [`gallery-index.md`](gallery-index.md) §2.

## Where the phone frame lives (the two tempting wrong answers)

When asked to present mobile screens, the instinct offers two options — wrap the page in a CSS
phone bezel, or ship it beside the web app and tell the person to "resize the browser window."
**Both are wrong, and the mode has a third:**

- The **screen itself stays frameless**, as the law above says: a bezel in the page DOM poisons
  every screenshot, gallery preview, and `parity` diff of that screen, and adds markup no real
  product has.
- The **frame belongs to the presentation layer**: the gallery embeds mobile surfaces in
  device-width iframes (a bezel there is a *property of the gallery*, and the embedded file
  never knows), and the Dev Dock's Viewport tab shows live width against the pinned `frames`
  targets so anyone can check they are actually looking at 390px.
- **The sanctioned in-page option is the dock's Device tab + `devframe.js`.** On surfaces
  declared mobile/tablet (`?surface=`, `DevDockInit.surface`, or an `/mobile//tablet/` path),
  the reviewer can frame the live page in a real device mockup — 9 presets, orientation,
  status bar, pan/zoom canvas — by writing `?device=<id>` through the dock. It stays
  presentation-layer by construction: the frame is dock-driven chrome that reparents DOM
  without rewriting it, lives only while the param is in the URL, and never ships — the
  page's own markup and screenshots stay frameless. Hand-rolled bezels in page templates
  remain forbidden; this is the one frame the mode blesses, and only as opt-in review chrome.
- **"Resize your window" is never an instruction to the person.** Every surface has a URL that
  reproduces it at its pinned viewport; if width matters for review, the artifact is a preview
  at that width, not a homework assignment.

Forgetting responsiveness is a verification failure, not a layout-style one: the mandatory
checklist in [`workflow.md`](workflow.md) requires each route screenshotted at the narrowest
and widest pinned width — including the empty/error states, where CTAs and action rows break
first.

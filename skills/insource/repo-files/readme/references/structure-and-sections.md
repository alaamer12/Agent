# Structure chosen from the project

There is no universal README shape: the sections that earn their place come from what this project is and
who it is written for. The menu and the reader-need priorities below are a selection aid, not a template to
fill.

## The header block (the proven professional shape)

Top-tier project READMEs converge on one opening structure — use it unless the project genuinely calls for
something else:

1. **Centered logo/icon** (`<img>` or `<picture>` with alt text, ~64–96px).
2. **Project name as `h1`** (often with a one-line tagline or positioning sentence under it).
3. **Badge row** — real shields.io badges only: license, stars, platform support, version, CI, docs/community.
4. **Language/region links** when localized READMEs exist (`English · 简体中文 · …`).
5. **Section nav row** — `·`-separated anchor links to the README's own major sections.
6. **Hero visual** — screenshot, screen recording, or demo GIF/video near the top when the project has a UI.

Everything above the first `##` section is the header block; keep it tight — it orients, it does not explain.
Calibrated examples of this shape in the wild: `exemplar-readmes.md`; sanitized structural copies in
`../examples/` (placeholders only — shape and register, never content).

Potential sections (a menu, never mandatory): title/intro, motivation,
features, screenshots/demo, architecture overview, stack, prerequisites,
configuration *pointers*, dev workflow *pointers*, testing, deployment,
limitations, roadmap, contributing, license, acknowledgments.

**Never in the README:** installation procedures, download methods, usage
examples, command references, API reference, or config tutorials — `INSTALL.md`
and `USAGE.md` own those absolutely (standards:
`../../conventions/references/docs/usage-and-install.md`). The README links to
them; it does not duplicate them.

- **Prioritize reader needs**: library → motivation + features + a link to
  install/usage near the top; end-user app → purpose, capabilities, visuals,
  access; CLI → what it does + link to `USAGE.md`; research → problem,
  approach, assumptions, limitations over product sections.
- **No section for the template's sake.** No content-free section → omit it
  unless the user asked. Never create placeholder claims, empty feature
  lists, invented roadmaps, or fictional badges to look complete.

## Who it is written for

- **The primary audience** — end users, evaluating developers, integrators,
  contributors, operators, researchers, buyers. Several may exist; establish
  the sensible primary one and organize secondary information around it.
  Different project types get different structures — no universal shape.

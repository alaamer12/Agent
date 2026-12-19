---
name: avatar
version: 2.0.0
state: stable
last_updated_at: 2026/12/19
author: Amr
specialized: none
lint-accept:
  battery-method: "approaches/ is the verified-approach catalog; each approach carries its method card as README.md inside its own folder by design, selected through data.csv rather than a module entrypoint."
description: 'Creates avatars without defaulting to one style. An avatar is a stand-in for an absent entity, so the skill first reads the request on four axes - medium, source of truth (reference image, name, seed, brief, photo), determinism, and parts-ness (one fixed picture vs a swappable system) - then picks an approach from a living catalog (data.csv). Full lifecycle: brief, approach choice, build, parts contract (boundary, anchor, independence, style, overlap, combination-tested - any medium), a universal debugging taxonomy, delivery, and mandatory catalog write-back so every new approach and built resource is recorded. Fifteen verified approaches today spanning vector rigs, procedural geometry, 3D voxels, low-poly Lambert lighting, Swiss guilloche, Voronoi stained glass, Risograph halftone prints, topographic/star maps, Arabic Kufi/Hanko wax seals, hardware dot-matrices, mesh auras, editorial monoline portraits, pixel sprites, parametric Bezier faces, and multilingual badges. Use for a profile picture, character portrait, avatar family, swappable/mix-and-match parts, monogram/identicon/dicebear-style defaults, an avatar from a reference image, or how to build any of it.'
when_to_use: The user asks for an avatar, profile picture, character or portrait to be created, varied, modularized, debugged or systematized - including "make me an avatar", "recreate this character", "give me 4 haircuts that swap", "default avatars for our users", "why does my part swap break the face".
argument-hint: "[who/what it represents] + [source: reference image / name / brief] + [fixed vs swappable, sizes, count]"
---

# /avatar - the open world of making a stand-in for someone

Creating avatars is not one technique. It is a design space with infinite possibilities - vector rigs,
monograms, hash identicons, parameterized generators, emoji composites, photo derivatives, generated
rasters, one hand-drawn picture - and the skilled move is **choosing the way that fits the request**, not
reaching for the way you know. This skill keeps every way it has ever proven or built in a queryable
catalog, runs the same lifecycle regardless of approach, and requires every run to leave the catalog
bigger than it found it.

**The four axes that pick an approach** (full treatment in [`00`](references/00-lifecycle-and-parts.md)):
medium (vector ↔ raster ↔ live-typographic), source of truth (image ↔ string ↔ seed ↔ brief ↔ photo), determinism
(fixed↔procedural), parts-ness (single↔swappable-system). "An avatar" answers none of them - ask or assume
explicitly. "The same guy with 4 haircuts" answers all four, and that is a rig job.

## Lifecycle (every approach, same spine)

```
- [ ] 1 Brief    who/what, where it appears (sizes/frames), one vs family, source material
- [ ] 2 Choose   query data.csv (catalog.py list/search); read the approach card;
                 no fitting verified row -> prove an unverified one or invent, then ADD
- [ ] 3 Build    per the approach card; first complete artifact early, iterate on artifacts
- [ ] 4 Parts    only if swappable: the parts contract - boundary, anchor, independence,
                 style, overlap-not-abutting, combination-tested (any medium)
- [ ] 5 Verify   render? matches source? swap isolates? edge inputs? universal failure
                 taxonomy in references/00; make the verifier catch every bug class found
- [ ] 6 Deliver  artifact set + honest report + WRITE BACK: catalog.py add/stamp, and every
                 built resource into the approach's own CSV
```

## The catalog - the skill's memory

- **`data.csv`** - the global, unbiased registry of ways to create avatars. One row per approach:
  mechanism, inputs/outputs, parts model, tooling, `status` (verified / unverified / degraded / dead),
  `last_proven`, and a pointer to its resource registry. Never delete a row; flip its status - the
  graveyard is knowledge.
- **`approaches/<id>/`** - encapsulated per-approach folders: method card (README), method references,
  scripts, assets, examples, and a **resource CSV** registering what was actually built (for the rig:
  `wagba-avatars.csv` - 10 slots, 25 parts, the default combo, 4 known-bad fixtures, each with file path
  and verification date).
- **`log.csv`** - append-only ledger; every add/stamp/set auto-logs, method lessons go in as `NOTE`.
- **`scripts/catalog.py`** - the interface: `list / get / search / stats / stale / stamp / set / add /
  resources / log / export`; no arguments runs its self-test. Query it; do not skim the CSVs.

Governance rules and the two-layer design: [`01`](references/01-catalog-discipline.md).

## The built approaches today (15 verified)

Each verified approach lives self-contained inside `approaches/<id>/` with its own `README.md`,
`references/`, generator/verifier scripts, `selftest.py`, known-bad fixtures, visually inspected proof
sheets, and resource CSV:

**Characters & Portraits**
1. **`modular-svg-rig`** — explodable SVG character rig with reference render-and-compare, 10 slots, 25 parts (`approaches/modular-svg-rig/README.md`).
2. **`parametric-face-svg`** — continuous Bezier portrait studio with 8 `[0..1]` trait sliders, discrete hair/glasses/collar, and smooth morphing (`approaches/parametric-face-svg/README.md`).
3. **`monoline-portrait-svg`** — *New Yorker* / *Notion* C1 Catmull-Rom continuous ink portraits over off-register pastel watercolor wash (`approaches/monoline-portrait-svg/README.md`).
4. **`pixel-sprite-compositor`** — 16×16 indexed-palette pixel-art rig across 8 slots, 23 parts, 5 ramps, exporting PNG, SVG, and 2-frame blink GIF (`approaches/pixel-sprite-compositor/README.md`).

**3D Sculptures & Printmaking**
5. **`isometric-voxel-svg`** — true 3D isometric voxel characters/bots with Painter's Algorithm sorting, hidden-face culling, and 3-face lighting (`approaches/isometric-voxel-svg/README.md`).
6. **`lowpoly-faceted-svg`** — 3D symmetric triangulated sculptures (fox, owl, guardian, wolf, gem-crest, falcon) with NumPy Lambert + rim lighting (`approaches/lowpoly-faceted-svg/README.md`).
7. **`risograph-print-raster`** — authentic 3-plate Risograph halftone prints with drum misregistration and true Multiply overprinting on cotton paper (`approaches/risograph-print-raster/README.md`).

**Modern SaaS, Hardware & Procedural Art**
8. **`mesh-aura-raster`** — Stripe/Linear-grade smooth multi-pole softmax mesh auras, frosted glass orbs, eclipse halos, and prism ribbons (`approaches/mesh-aura-raster/README.md`).
9. **`geometric-bauhaus-svg`** — zero-font SHA-256 geometric/Bauhaus compositions across 5 grammars (`beam`, `bauhaus`, `marble-rings`, `pixel-mosaic`, `sunset-band`) (`approaches/geometric-bauhaus-svg/README.md`).
10. **`halftone-matrix-svg`** — Nothing OS / Teenage Engineering 13×13 hardware dot-matrix avatars with optional pure-CSS pulse animation (`approaches/halftone-matrix-svg/README.md`).
11. **`topo-celestial-svg`** — Swiss Marching-Squares topographic contour maps and Prim-MST astrolabe star constellations (`approaches/topo-celestial-svg/README.md`).

**Heritage, Fine Engraving & Typography**
12. **`guilloche-seal-svg`** — Swiss banknote / luxury watchmaking rational-period hypotrochoid rosettes inside a 24-tick bezel (`approaches/guilloche-seal-svg/README.md`).
13. **`voronoi-stained-glass-svg`** — symmetric Lloyd-relaxed Voronoi stained-glass and Moroccan Zellige geometric emblems (`approaches/voronoi-stained-glass-svg/README.md`).
14. **`khatm-stamp-svg`** — Arabic Kufi, Japanese Hanko, and Royal Wax Seal stamps with HarfBuzz-baked pure `<path>` calligraphy (`approaches/khatm-stamp-svg/README.md`).
15. **`typographic-badge-svg`** — multilingual (Latin, RTL Arabic, CJK, geometric fallback crest) WCAG AA badges with HarfBuzz `<path>` baking (`approaches/typographic-badge-svg/README.md`).

## Non-negotiables

- **No default style.** The axes decide; the catalog supplies candidates; inventing a new way is a
  first-class outcome - and gets recorded the same session.
- **Every run writes back.** New way → `add`; re-proven → `stamp`; built resources → the approach CSV;
  lesson → `log NOTE`. A run that leaves the catalog unchanged taught the skill nothing.
- **`verified` means proven *in this environment by a real artifact*** - seeded rows stay `unverified`
  until a build proves them; say so when you use one.
- **Swaps must isolate.** A parts system where changing one unit moves another is broken regardless of
  what the sheet looks like; fix the unit, not the threshold.
- **Test at the smallest real size** and on the edge inputs (long names, non-latin, empty sets) before
  calling any avatar done.
- **Dependencies live in a project-local `.venv`** - never the global interpreter.

## Resources

| File | Owns | Read when |
|---|---|---|
| [`references/00-lifecycle-and-parts.md`](references/00-lifecycle-and-parts.md) | The avatar essence, the four axes, the lifecycle in depth, the medium-neutral parts contract, the debugging taxonomy | Every run, before choosing |
| [`references/01-catalog-discipline.md`](references/01-catalog-discipline.md) | The two-layer catalog, status rules, write-back duties, query commands | Before the first write-back, and when extending |
| [`data.csv`](data.csv) | The global catalog of ways | Step 2 |
| [`log.csv`](log.csv) | The growth ledger | Reading history; appending via catalog.py |
| [`scripts/catalog.py`](scripts/catalog.py) | The catalog interface | Step 2 and step 6 |
| [`approaches/modular-svg-rig/README.md`](approaches/modular-svg-rig/README.md) | The verified rig method end to end | When the axes pick a rig |
| [`approaches/modular-svg-rig/wagba-avatars.csv`](approaches/modular-svg-rig/wagba-avatars.csv) | Everything the rig approach has built, with paths and dates | Before building any rig resource |
| [`approaches/geometric-bauhaus-svg/README.md`](approaches/geometric-bauhaus-svg/README.md) | Deterministic 5-grammar Bauhaus/geometric generator | When axes pick procedural geometric defaults |
| [`approaches/pixel-sprite-compositor/README.md`](approaches/pixel-sprite-compositor/README.md) | 16x16 indexed-palette pixel sprite rig + blink GIF | When axes pick retro pixel-art sprites |
| [`approaches/parametric-face-svg/README.md`](approaches/parametric-face-svg/README.md) | Continuous Bezier portrait studio + morphing | When axes pick parametric slider portraits |
| [`approaches/typographic-badge-svg/README.md`](approaches/typographic-badge-svg/README.md) | Multilingual HarfBuzz-baked WCAG AA monogram badges | When axes pick typographic name badges |

# Approach: parametric face SVG

Continuous mathematical Bezier portrait engine (`data.csv` id: `parametric-face-svg`, status: verified).
Everything built under this approach is registered in [`parametric-avatars.csv`](parametric-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Instead of authoring discrete fixed SVG part files, `parametric-face-svg` computes portrait geometry
from normalized numeric trait sliders (`[0.0..1.0]` for head roundness, jaw taper, eye spacing/openness,
brow tilt, nose length, smile curve, hair volume) plus discrete tokens (`hair_style`, `glasses`, `collar`,
`palette`). Every feature derives from one shared anatomical equation set so characters can be
**continuously interpolated** without seams or broken proportions.

## When this approach fits

Pick `parametric-face-svg` when you want a **smooth character-creator studio** (drag sliders, morph
between archetypes, generate cohesive human editorial portraits from profile traits or seeds) without
hand-drawing dozens of fixed SVG parts. Skip it when matching an exact reference drawing pixel-for-pixel
(`modular-svg-rig`) or when retro pixel art is needed (`pixel-sprite-compositor`).

## Scope

**Includes:** 8 continuous trait sliders, 3 discrete feature families, 6 curated palettes, 6 named
archetype presets, continuous multi-step interpolation (`--interpolate`), interactive live slider
studio (`--studio studio.html`), resolved standalone hex fills (works in every SVG viewer), and
automated anatomical-invariant verification.

**Excludes:** Reference-image raster matching, photorealism, and multi-angle 3D projection.

## Setup

Pure Python 3 standard library for synthesis, interpolation, verification, and selftest.
Optional PNG contact sheets (`verify_parametric.py --sheet`) use `weasyprint` + `pypdfium2` in `.venv`.

## Workflow

```
- [ ] 1 Schema: inspect assets/schema.json (bounds, anatomical invariants, palettes)
- [ ] 2 Synthesize: scripts/synthesize.py --preset founder | --seed ... | --param smile_curve=0.9
- [ ] 3 Morph/Studio: --interpolate A B --steps 5 or --studio studio.html
- [ ] 4 Verify: scripts/verify_parametric.py --out verify --sheet (bounds + extremes + invariants)
- [ ] 5 Deliver: SVGs + studio.html + register presets/palettes in parametric-avatars.csv
```

## Rules that prevent the usual failures

- **Resolve palette variables to concrete hex fills in standalone SVG exports** — many non-browser SVG
  rasterizers ignore CSS `var(--...)` inside `<img src="data:image/svg+xml,...">`.
- **Never hardcode feature coordinates independently** — compute every landmark from `compute_geometry()`.
- **Paint collars (`turtleneck`, `crew`, `vneck`) in a layer OVER `neck`** so neck shapes never poke through sweaters.
- **Verify hypercube corners (`all-min 0.0` and `all-max 1.0`)** to guarantee no clipping at slider extremes.

## Resources

| File | Read when |
|---|---|
| [references/parametric-anatomy.md](references/parametric-anatomy.md) | Editing trait equations or adding hair/glasses modes |
| [references/verification.md](references/verification.md) | Reading anatomical invariant failures |
| [parametric-avatars.csv](parametric-avatars.csv) | Checking registered presets, palettes, and fixtures |
| `assets/schema.json`, `assets/presets/` | Trait bounds, invariants, and 6 archetype presets |
| `examples/broken-presets/` | Known-bad fixtures caught by `scripts/selftest.py` |
| `scripts/` | `synthesize.py`, `verify_parametric.py`, `selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify_parametric.py --sheet` passed and were
visually verified (18 checks: 6 presets, 2 hypercube extremes, 5 edge seeds, 5 morph steps; 4/4 broken presets caught) on 2026-12-19.

# Approach: geometric Bauhaus SVG

Procedural geometric avatar generator (`data.csv` id: `geometric-bauhaus-svg`, status: verified).
Everything built under this approach is registered in [`bauhaus-avatars.csv`](bauhaus-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Generate crisp, zero-font, deterministic geometric portraits and modernist compositions (`beam`,
`bauhaus`, `marble-rings`, `pixel-mosaic`, `sunset-band`) directly from any UTF-8 seed string via
a SHA-256 bit-stream, paired with WCAG-checked 5-color palettes and swappable frame masks.

## When this approach fits

Pick `geometric-bauhaus-svg` when you need **unlimited zero-collision default avatars** for user IDs,
emails, or workspaces with **zero external API dependencies**, **zero font drift**, and warmer
modern-product aesthetics than raw binary GitHub identicons. Skip it when users need facial likeness
(use `modular-svg-rig` or `parametric-face-svg`) or explicit name initials (`typographic-badge-svg`).

## Scope

**Includes:** Deterministic SHA-256 SVG generation across 5 geometric grammars, 6 accessible palettes,
4 frame masks (`circle`, `squircle`, `rounded`, `square`), batch HTML gallery export, and automated
contrast/determinism/edge-input verification.

**Excludes:** Reference-image likeness matching, facial feature swapping, and raster photorealism.

## Setup

Pure Python 3 standard library for generation, verification, and selftest (`python scripts/selftest.py`).
Optional visual contact sheet (`verify.py --sheet`) uses `weasyprint` + `pypdfium2` inside a project `.venv`.

## Workflow

```
- [ ] 1 Brief: target surfaces (24px..128px), frame shape, brand palette
- [ ] 2 Palette: select or add a >=4-color palette in assets/palettes.json (max pair contrast >= 3.0)
- [ ] 3 Generate: scripts/generate.py --seed ... --style ... --palette ... --frame ...
- [ ] 4 Verify: scripts/verify.py --out verify --sheet (determinism, WCAG contrast, edge seeds)
- [ ] 5 Deliver: SVGs + gallery.html + register new palettes/presets in bauhaus-avatars.csv
```

## Rules that prevent the usual failures

- **Never use Python's built-in `hash()`** (salted per process); always derive bits from SHA-256.
- **Select foreground ink dynamically** by WCAG luminance contrast against the chosen face/backdrop color.
- **Transform face features inside the same `<g>` as the face slab** so eyes/mouth never drift off the face.
- **Clip every layer inside the declared frame `<clipPath>`** and emit zero `<text>` or `<script>` tags.

## Resources

| File | Read when |
|---|---|
| [references/geometric-grammars.md](references/geometric-grammars.md) | Adding a new style grammar or palette |
| [references/verification.md](references/verification.md) | Reading verify.py errors and edge-input rules |
| [bauhaus-avatars.csv](bauhaus-avatars.csv) | Checking registered styles, palettes, and fixtures |
| `assets/palettes.json`, `assets/presets.json` | Curated accessible palettes and grammar metadata |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |
| `scripts/` | `generate.py`, `verify.py`, `selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified
(35/35 edge-seed x style combinations, 4/4 known-bad fixtures caught) on 2026-12-19.

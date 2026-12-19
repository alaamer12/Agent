# Approach: topo celestial SVG

Verified avatar approach (`data.csv` id: `topo-celestial-svg`, status: verified).
All built resources are registered in [`atlas-avatars.csv`](atlas-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Dual Swiss topographic contour map (exact Marching Squares) and personal astrolabe star constellation (Poisson-spaced Prim MST) SVG avatar generator.

## When this approach fits

Pick `topo-celestial-svg` for developer tools, geospatial/AI research platforms, and refined minimalist technical identities.

## Setup & Usage

```bash
python scripts/generate.py --mode celestial --seed 'amrou@snduk.io' --palette star-chart-gold -o stars.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Prim's MST guarantees planar tree constellations with zero spaghetti crossings; Marching Squares on 34x34 grid bounds contour size < 32 KB.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [atlas-avatars.csv](atlas-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

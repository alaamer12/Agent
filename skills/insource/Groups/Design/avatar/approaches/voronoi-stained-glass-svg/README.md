# Approach: voronoi stained glass SVG

Verified avatar approach (`data.csv` id: `voronoi-stained-glass-svg`, status: verified).
All built resources are registered in [`vitrail-avatars.csv`](vitrail-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Symmetric Lloyd-relaxed Voronoi stained-glass rosettes and Moroccan Zellige geometric emblems clipped cleanly to circular, octagonal, or squircle architectural frames.

## When this approach fits

Pick `voronoi-stained-glass-svg` for artistic, cultural, architectural, or jewel-toned workspace identities that stay bold and distinctive down to 24px.

## Setup & Usage

```bash
python scripts/generate.py --symmetry 8 --frame octagon --palette moroccan-zellige -o zellige.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Outer mirror ring eliminates infinite Voronoi rays; Lloyd relaxation prevents sliver facets; dynamic clip radius (146u for squircle, 113u for circle/octagon) eliminates corner gaps.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [vitrail-avatars.csv](vitrail-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

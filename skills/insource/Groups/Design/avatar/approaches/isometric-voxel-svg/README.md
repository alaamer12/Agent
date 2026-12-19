# Approach: isometric voxel SVG

Verified avatar approach (`data.csv` id: `isometric-voxel-svg`, status: verified).
All built resources are registered in [`voxel-avatars.csv`](voxel-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

True 3D isometric voxel character/bot sculptures rendered into pure SVG using exact Painter's Algorithm depth sorting, hidden-face culling, and 3-face directional lighting.

## When this approach fits

Pick `isometric-voxel-svg` for gaming/dev communities, Monument-Valley-style architectural mascots, and playful 3D avatars with swappable 3D headgear.

## Setup & Usage

```bash
python scripts/generate.py --archetype astro-bot --crown antenna --palette cobalt-astro -o bot.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Exact Painter's Algorithm key (x+y, z, x) eliminates occlusion bugs; per-column top_z anchoring guarantees 1 connected 3D component across all archetype x crown pairs.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [voxel-avatars.csv](voxel-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

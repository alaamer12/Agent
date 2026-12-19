# Approach: low-poly faceted SVG

Verified avatar approach (`data.csv` id: `lowpoly-faceted-svg`, status: verified).
All built resources are registered in [`lowpoly-avatars.csv`](lowpoly-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

True 3D symmetric triangulated vector sculptures (fox, owl, guardian, wolf, gem-crest, falcon) shaded with real NumPy Lambert diffuse + rim specular lighting.

## When this approach fits

Pick `lowpoly-faceted-svg` for bold team mascots, gaming/AI agent crests, and high-craft geometric 3D portraits under 6 KB.

## Setup & Usage

```bash
python scripts/generate.py --model fox --palette amber-fox -o fox.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Every triangle enforces area >= 5.0 (no degenerate slivers) and outward +Z normal orientation; Lambert + rim formula creates crisp 3D depth with zero gradients per facet.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [lowpoly-avatars.csv](lowpoly-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

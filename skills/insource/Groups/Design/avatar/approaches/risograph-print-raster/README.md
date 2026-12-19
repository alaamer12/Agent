# Approach: risograph print raster

Verified avatar approach (`data.csv` id: `risograph-print-raster`, status: verified).
All built resources are registered in [`riso-avatars.csv`](riso-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Authentic 3-plate indie Risograph print avatars with rotated halftone dot screens, deterministic physical drum misregistration, and true Multiply ink overprinting on cotton paper.

## When this approach fits

Pick `risograph-print-raster` for creative studios, indie magazines, community blogs, and warm tactile avatars that feel genuinely printed rather than sterile digital vector.

## Setup & Usage

```bash
python scripts/generate.py --motif sun-face --palette riso-tokyo --size 256 -o riso.png
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

True multiplicative ink compositing (canvas *= 1 - cov*(1 - ink)) generates authentic physical third-color overprint zones wherever shifted plates intersect.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [riso-avatars.csv](riso-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

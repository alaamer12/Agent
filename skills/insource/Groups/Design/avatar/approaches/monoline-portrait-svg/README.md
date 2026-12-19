# Approach: monoline portrait SVG

Verified avatar approach (`data.csv` id: `monoline-portrait-svg`, status: verified).
All built resources are registered in [`monoline-avatars.csv`](monoline-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Editorial New Yorker / Notion continuous single-stroke ink portraits using C1 Catmull-Rom-to-Cubic-Bezier splines backed by off-register pastel watercolor washes.

## When this approach fits

Pick `monoline-portrait-svg` for editorial apps, knowledge bases, newsletters, and calm human profiles needing warm hand-inked personality at any scale.

## Setup & Usage

```bash
python scripts/generate.py --hair wavy --expression warm-smile --glasses round --palette editorial-terracotta -o portrait.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Catmull-Rom tension=0.5 guarantees smooth C1 ink strokes without polygonal kinks; WCAG ink/paper contrast >= 7.0:1 and stroke width >= 4.0 guarantee 32px legibility.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [monoline-avatars.csv](monoline-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

# Approach: khatm stamp SVG

Verified avatar approach (`data.csv` id: `khatm-stamp-svg`, status: verified).
All built resources are registered in [`khatm-avatars.csv`](khatm-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Heritage Arabic Kufi, Japanese Hanko, and Royal Wax Seal SVG stamps with organic melted/carved borders and HarfBuzz-baked pure `<path>` calligraphy.

## When this approach fits

Pick `khatm-stamp-svg` for Arabic & multilingual luxury brands, authors, legal/fintech signatures, and heritage identity seals that require zero font drift.

## Setup & Usage

```bash
python scripts/generate.py --text 'محمد' --shape wax-circle --palette royal-wax-crimson -o khatm.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Low-frequency harmonic perimeter synthesis gives organic hand-stamped wax contours without noisy vertices; HarfBuzz Arabic shaping preserves authentic connected Kufi forms with zero <text> tags.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [khatm-avatars.csv](khatm-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

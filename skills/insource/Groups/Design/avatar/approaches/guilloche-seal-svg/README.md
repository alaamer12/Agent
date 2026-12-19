# Approach: guilloche seal SVG

Verified avatar approach (`data.csv` id: `guilloche-seal-svg`, status: verified).
All built resources are registered in [`guilloche-avatars.csv`](guilloche-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Swiss banknote and luxury watchmaking guilloche rosette avatars generated from exact rational-period hypotrochoid curves inside an engraved watch bezel.

## When this approach fits

Pick `guilloche-seal-svg` for fintech platforms, financial funds, security tokens, and luxury member badges where precision craft signals trust.

## Setup & Usage

```bash
python scripts/generate.py --seed 'amrou@snduk.io' --palette swiss-emerald-gold -o seal.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Restricting (p, q) to coprime curated pairs prevents non-terminating spirograph bloat and guarantees < 18 KB SVG size with WCAG AA >= 4.5:1 line contrast.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [guilloche-avatars.csv](guilloche-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

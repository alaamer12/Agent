# Approach: halftone matrix SVG

Verified avatar approach (`data.csv` id: `halftone-matrix-svg`, status: verified).
All built resources are registered in [`matrix-avatars.csv`](matrix-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Swiss hardware precision dot-matrix SVG avatars (Nothing OS / Teenage Engineering aesthetic) across 4 modes (glyph-bot, wave-field, radar-orbit, audio-bars) with optional pure-CSS pulse animation.

## When this approach fits

Pick `halftone-matrix-svg` for hardware/AI products, developer tools, audio/synth communities, and ultra-modern minimal high-contrast UIs.

## Setup & Usage

```bash
python scripts/generate.py --mode glyph-bot --palette nothing-red --animate -o bot.svg
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Hard 13x13 grid caps dot count <= 169 and guarantees clean dot separation down to 32px; WCAG dot/bg contrast >= 6.0:1 enforced across all palettes.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [matrix-avatars.csv](matrix-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

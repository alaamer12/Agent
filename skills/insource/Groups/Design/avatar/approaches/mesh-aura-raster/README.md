# Approach: mesh aura raster

Verified avatar approach (`data.csv` id: `mesh-aura-raster`, status: verified).
All built resources are registered in [`mesh-avatars.csv`](mesh-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Deterministic Stripe/Linear/Apple-grade smooth mesh aura & frosted-orb raster avatars generated via NumPy softmax radial fields, domain warping, and calibrated film grain.

## When this approach fits

Pick `mesh-aura-raster` for luxury SaaS user/workspace profiles, fintech/AI dashboards, and modern dark/light UIs wanting atmospheric organic depth without external APIs.

## Setup & Usage

```bash
python scripts/generate.py --seed 'amrou@snduk.io' --style frosted-orb --palette aurora-teal --frame squircle -o aura.png
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

## Algorithm & Invariants

Softmax radial interpolation over 4 angularly separated poles avoids linear RGB grey-out; SDF alpha masks yield crisp anti-aliased edges; grain sigma is bounded <= 0.03.

## Resources

| File | Read when |
|---|---|
| [references/algorithm.md](references/algorithm.md) | Inspecting mathematical bounds, invariants, and failure guards |
| [mesh-avatars.csv](mesh-avatars.csv) | Checking registered presets, palettes, sheets, and known-bad fixtures |
| `examples/walkthrough.md` | Worked CLI example and verification summary |
| `examples/sample-sheet.png` | Visually verified proof sheet |
| `examples/broken-configs/` | Known-bad fixtures caught by `scripts/selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify.py --sheet` executed and visually verified on 2026-12-19.

# Approach: pixel sprite compositor

Discrete indexed-palette pixel-art avatar rig (`data.csv` id: `pixel-sprite-compositor`, status: verified).
Everything built under this approach is registered in [`pixel-avatars.csv`](pixel-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach choice.

Compose crisp 16x16 pixel-art portraits from ASCII-mapped JSON parts (`backdrop`, `torso`, `neck`,
`head`, `hair`, `eyes`, `mouth`, `accessory`) using indexed palette tokens (skin/hair/outfit ramps).
Exports nearest-neighbor upscaled PNG, crisp-edge pixel-rect SVG, and 2-frame idle-blink animated GIF.

## When this approach fits

Pick `pixel-sprite-compositor` for retro/gaming profiles, developer/community badges, crisp 16px-64px
small-size avatars, or animated idle-blink avatars where swappable parts + instant palette re-skinning
matter. Skip it when smooth Bezier curves (`modular-svg-rig`, `parametric-face-svg`) or typography
(`typographic-badge-svg`) are requested.

## Scope

**Includes:** 16x16 grid rig (`rig.json` + JSON pixel blueprints), 8 swappable slots (23 parts),
5 indexed color palettes, PNG/SVG/animated-GIF export, interactive HTML canvas picker, and automated
grid-isolation + 4-connectivity + palette-purity verification.

**Excludes:** Sub-pixel anti-aliasing, bilinear upscaling, photoreal portraits, and multi-bone animation.

## Setup

Python 3 with `pillow`, `numpy`, and `scipy` in a project-local `.venv`. No Chromium or browser needed.

## Workflow

```
- [ ] 1 Rig: adapt assets/sprite-rig/rig.json (grid size, layer stack, pixel envelopes, color ramps)
- [ ] 2 Parts: author 16x16 ASCII-token parts using only declared palette tokens ('.' = transparent)
- [ ] 3 Compose: scripts/compose.py assets/sprite-rig --pick ... --format png|svg|gif --scale 16
- [ ] 4 Verify: scripts/verify_sprites.py assets/sprite-rig --combos 8 --out verify
- [ ] 5 Deliver: sprite rig + sheets + picker.html + register built parts in pixel-avatars.csv
```

## Rules that prevent the usual failures

- **Never hardcode RGB values inside parts** — use single-char ramp tokens (`s/S/h`, `k/K`, `c/C`, `e/w`).
- **Always upscale with `NEAREST` at integer multiples** — bilinear resizing creates blurry off-palette halos.
- **Overlap across adjacent grid rows** — `neck` overlaps `head` (`y=10`) and `torso` (`y=12..13`) so
  4-connectivity stays 1 piece across every combination.
- **Test isolation on the native 16x16 grid** — swapping any slot must change zero pixels outside its envelope.

## Resources

| File | Read when |
|---|---|
| [references/pixel-grid-rig.md](references/pixel-grid-rig.md) | Authoring new 16x16 parts or palettes |
| [references/verification.md](references/verification.md) | Interpreting isolation/connectivity/sharpness failures |
| [pixel-avatars.csv](pixel-avatars.csv) | Inspecting registered slots, parts, palettes, and fixtures |
| `assets/sprite-rig/` | Working 8-slot, 23-part, 5-palette sprite rig |
| `examples/broken-parts/` | Known-bad fixtures proven by `scripts/selftest.py` |
| `scripts/` | `compose.py`, `verify_sprites.py`, `selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify_sprites.py` passed and were visually
inspected (23 parts across 8 slots, 8 multi-palette combos, 4/4 known-bad parts caught) on 2026-12-19.

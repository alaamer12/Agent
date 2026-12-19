# Approach: typographic badge SVG

Multilingual, WCAG-verified typographic emblem generator (`data.csv` id: `typographic-badge-svg`, status: verified).
Everything built under this approach is registered in [`badge-avatars.csv`](badge-avatars.csv);
the parent skill ([`../../SKILL.md`](../../SKILL.md)) owns lifecycle and approach selection.

Converts any display name (Latin, Arabic RTL, CJK, accented/hyphenated names, emoji/punctuation/empty
fallbacks) into a crisp geometric emblem badge (`circle`, `squircle`, `hex`, `shield`) with swappable
frame-matched micro-pattern backdrops (`solid`, `diagonal-split`, `radial-glow`, `ring-seal`, `dot-grid`),
deterministic WCAG AA (>= 4.5:1) color palettes, and **HarfBuzz + fontTools vector `<path>` outline baking**
so badges render identically on every machine without font fallback drift.

## When this approach fits

Pick `typographic-badge-svg` for user profile fallbacks, enterprise/B2B workspaces, multilingual Arabic +
Latin apps, and small UI surfaces (24px-48px) where name recognition matters and cross-OS font
consistency is required. Skip it when character faces (`modular-svg-rig`, `parametric-face-svg`,
`pixel-sprite-compositor`) or purely abstract shapes (`geometric-bauhaus-svg`) are wanted.

## Scope

**Includes:** Unicode NFC grapheme extractor for Latin/Arabic/CJK/fallback, 8 WCAG AA palettes, 4 emblem
frames, 5 frame-matched patterns, pure `<path>` outline baking (default) OR `--live-text` mode,
batch HTML gallery, and multi-size 24px/48px/96px/128px legibility verification.

**Excludes:** Illustrated human portraits, raster photo cropping, and animated SVGs.

## Setup

Pure Python 3 standard library for `--live-text` mode; `fontTools` + system `libharfbuzz` (in `.venv`)
for baked pure-`<path>` vector outlines. Optional PNG sheets use `weasyprint` + `pypdfium2`.

## Workflow

```
- [ ] 1 Brief: target scripts (Latin/Arabic/CJK), smallest UI size (24px+), frame/palette
- [ ] 2 Palette: select or add a WCAG AA (>=4.5:1) palette in assets/palettes.json
- [ ] 3 Generate: scripts/badge.py --name "محمد فتحي" --frame squircle --pattern ring-seal -o out.svg
- [ ] 4 Verify: scripts/verify_badges.py --out verify --sheet (11 edge cases + WCAG AA + 24px proof)
- [ ] 5 Deliver: SVGs + badges.html + register new palettes/frames in badge-avatars.csv
```

## Rules that prevent the usual failures

- **Never assume ASCII `.split()` for initials** — Arabic two-word initials stay space-separated so
  HarfBuzz doesn't mis-ligate unrelated letters; CJK keeps 1-2 ideographs; empty/emoji names emit a
  crisp geometric diamond crest fallback so no avatar is ever blank.
- **Adapt decorative seals (`ring-seal`) to the active frame contour** (circle/squircle/hex/shield).
- **Bake glyphs to `<path>` for shipped SVGs** and verify WCAG AA contrast against BOTH `bg` and `bg2`.

## Resources

| File | Read when |
|---|---|
| [references/grapheme-and-shaping.md](references/grapheme-and-shaping.md) | Extending script rules or HarfBuzz font mapping |
| [references/verification.md](references/verification.md) | Understanding WCAG AA, edge-case, and baked-path checks |
| [badge-avatars.csv](badge-avatars.csv) | Checking registered palettes, frames, patterns, and fixtures |
| `assets/palettes.json`, `assets/frames.json` | 8 WCAG AA palettes + 4 frames + 5 patterns |
| `examples/broken-badges/` | Known-bad fixtures proven by `scripts/selftest.py` |
| `scripts/` | `badge.py`, `verify_badges.py`, `selftest.py` |

**Verification status:** `scripts/selftest.py` and `scripts/verify_badges.py --sheet` passed and were
visually verified (11/11 multilingual & edge-case badges, WCAG AA >= 4.5:1, 4/4 known-bad fixtures caught) on 2026-12-19.

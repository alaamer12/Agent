#!/usr/bin/env python3
"""Nothing OS / Teenage Engineering Swiss Precision Dot-Matrix Avatar Generator.

  python scripts/generate.py --mode glyph-bot --palette nothing-red -o bot.svg
  python scripts/generate.py --mode wave-field --seed "amrou@snduk.io" --animate -o wave.svg

Algorithm:
  - Fixed 13x13 circular dot-matrix grid inside a precision hardware bezel (strictly <= 169 dots -> < 10KB SVG!)
  - Supports 4 signature visual modes:
      1. `glyph-bot`    — iconic friendly Nothing-style dot-matrix droid face with deterministic eyes/mouth
      2. `wave-field`   — symmetric 2D harmonic standing-wave interference modulating dot diameter smoothly
      3. `radar-orbit`  — concentric orbital rings & cardinal signal blips
      4. `audio-bars`   — symmetric vertical synthesizer EQ spectrum with peak-hold accent dots
  - Optional `--animate` injects lightweight pure-CSS radial pulse keyframes (zero JS!)
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
MODES = ("glyph-bot", "wave-field", "radar-orbit", "audio-bars")
GRID_N = 13


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def compute_matrix(seed, mode):
    """Return 13x13 matrix of (radius_norm [0..1], is_accent bool)."""
    h = hashlib.sha256(f"halftone-matrix-svg:v1|{mode}|{seed}".encode("utf-8")).digest()
    N = GRID_N
    mid = (N - 1) / 2.0
    mat = [[(0.0, False) for _ in range(N)] for _ in range(N)]

    if mode == "glyph-bot":
        # Rounded square LED face mask + deterministic eyes & mouth + corner accent LED
        eye_style = h[0] % 3
        mouth_style = h[1] % 3
        for r in range(N):
            for c in range(N):
                dx, dy = abs(c - mid), abs(r - mid)
                if max(dx, dy) <= 5.0 and (dx + dy) <= 8.5:
                    mat[r][c] = (0.28, False)  # subtle dim chassis dots
        # Outer LED frame border
        for r in range(1, N - 1):
            for c in range(1, N - 1):
                if r in (1, N - 2) or c in (1, N - 2):
                    if not (r in (1, N - 2) and c in (1, N - 2)):
                        mat[r][c] = (0.72, False)
        # Eyes
        if eye_style == 0:  # crisp 2x2 eyes
            for er in (4, 5):
                for ec in (3, 4, 8, 9):
                    mat[er][ec] = (1.0, False)
        elif eye_style == 1:  # happy chevron eyes
            for (er, ec) in [(5, 3), (4, 4), (5, 5), (5, 7), (4, 8), (5, 9)]:
                mat[er][ec] = (1.0, False)
        else:  # glowing visor bar
            for ec in range(3, 10):
                mat[4][ec] = (0.95, ec in (4, 8))
                mat[5][ec] = (0.95, ec in (4, 8))
        # Mouth
        if mouth_style == 0:  # smile
            for (mr, mc) in [(8, 4), (9, 5), (9, 6), (9, 7), (8, 8)]:
                mat[mr][mc] = (0.95, True)
        elif mouth_style == 1:  # calm bar
            for mc in (4, 5, 6, 7, 8):
                mat[8][mc] = (0.90, True)
        else:  # cheerful wide
            for (mr, mc) in [(8, 3), (9, 4), (9, 5), (9, 6), (9, 7), (9, 8), (8, 9)]:
                mat[mr][mc] = (0.92, True)
        # Signature red/orange status LED in top-right
        mat[2][10] = (1.0, True)

    elif mode == "wave-field":
        k1 = 0.55 + (h[0] / 255.0) * 0.45
        k2 = 0.45 + (h[1] / 255.0) * 0.40
        ph = (h[2] / 255.0) * math.pi
        for r in range(N):
            for c in range(N):
                dx, dy = c - mid, r - mid
                rad = math.hypot(dx, dy)
                if rad > 6.1:
                    continue
                val = 0.5 + 0.30 * math.cos(rad * k1 * 1.6 + ph) + 0.20 * math.cos(dx * k2) * math.cos(dy * k2)
                val = max(0.18, min(1.0, val))
                mat[r][c] = (val, val > 0.84)

    elif mode == "radar-orbit":
        a0 = (h[0] / 255.0) * 2 * math.pi
        for r in range(N):
            for c in range(N):
                dx, dy = c - mid, r - mid
                rad = math.hypot(dx, dy)
                if rad > 6.1:
                    continue
                if abs(rad - 5.2) < 0.55 or abs(rad - 2.8) < 0.55:
                    mat[r][c] = (0.88, False)
                elif rad < 1.1:
                    mat[r][c] = (1.0, True)
                else:
                    mat[r][c] = (0.24, False)
        # 2 bright orbital satellite blips
        for k, orb_r in enumerate((2.8, 5.2)):
            ang = a0 + k * 2.1
            bc, br = int(round(mid + orb_r * math.cos(ang))), int(round(mid + orb_r * math.sin(ang)))
            if 0 <= br < N and 0 <= bc < N:
                mat[br][bc] = (1.0, True)

    elif mode == "audio-bars":
        # Symmetric 13-col equalizer bars with accent peak-hold dots
        heights = []
        for c in range(7):
            ht = 2 + (h[c] % 4)
            heights.append(ht)
        heights = heights + list(reversed(heights[:-1]))
        for c in range(N):
            ht = heights[c]
            for r in range(N):
                dist = abs(r - mid)
                if dist <= ht:
                    is_peak = (abs(dist - ht) < 0.6)
                    mat[r][c] = (0.98 if is_peak else 0.78, is_peak)
                elif abs(c - mid) <= 5.5 and abs(r - mid) <= 5.5:
                    mat[r][c] = (0.20, False)
    else:
        raise ValueError(f"unknown mode {mode!r}")
    return mat


def generate_svg(seed="amrou@snduk.io", mode=None, palette_name=None, animate=False, size=240, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"halftone-matrix-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    mode = mode or MODES[h[0] % len(MODES)]
    palette_name = palette_name or pnames[h[1] % len(pnames)]
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")

    pal = palettes[palette_name]
    mat = compute_matrix(seed or "", mode)
    pitch = 15.2
    origin = 120.0 - ((GRID_N - 1) / 2.0) * pitch
    max_r = 6.2

    dots = []
    for r in range(GRID_N):
        for c in range(GRID_N):
            rn, is_acc = mat[r][c]
            if rn <= 0.01:
                continue
            cx, cy = origin + c * pitch, origin + r * pitch
            rad = max(1.6, rn * max_r)
            if is_acc:
                col, cls = pal["accent"], ' class="acc"'
            elif rn < 0.35:
                col, cls = pal["grid"], ""
            else:
                col, cls = pal["dot"], ""
            dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{col}"{cls}/>')

    anim_style = (
        "<style>@keyframes hmPulse{0%,100%{opacity:1}50%{opacity:.45}}.acc{animation:hmPulse 2.2s ease-in-out infinite}</style>"
        if animate else ""
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="halftone-matrix-svg" data-mode="{mode}" data-dots="{len(dots)}" data-palette="{palette_name}">\n'
        f'  {anim_style}\n'
        f'  <rect x="4" y="4" width="232" height="232" rx="54" fill="{pal["bg"]}"/>\n'
        f'  <rect x="10" y="10" width="220" height="220" rx="48" fill="none" stroke="{pal["grid"]}" stroke-width="2.0"/>\n'
        f'  ' + "\n  ".join(dots) + '\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate Swiss dot-matrix halftone SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--mode", choices=MODES, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--animate", action="store_true")
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.mode, args.palette, args.animate, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

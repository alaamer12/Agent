#!/usr/bin/env python3
"""Dual Swiss Topographic Contour (Marching Squares) & Personal Star Constellation SVG Generator.

  python scripts/generate.py --mode topo --seed "amrou@snduk.io" --palette carto-parchment -o topo.svg
  python scripts/generate.py --mode celestial --seed "محمد فتحي" --palette star-chart-gold -o stars.svg

Algorithm:
  - Mode `topo`: Evaluates a smooth multi-peak Gaussian elevation field on a 36x36 grid, runs exact
    Marching Squares edge-interpolation to extract crisp contour segments across 6 elevation bands,
    with bold index contours + summit peak marker.
  - Mode `celestial`: Places 7..10 magnitude-weighted stars with minimum spacing guard (no clumping!),
    connects them via Prim's Minimum Spanning Tree (guaranteed aesthetic constellation graph without ugly crossing spaghetti!),
    and frames them inside precision astrolabe coordinate rings.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
MODES = ("topo", "celestial")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


# Marching Squares segment lookup table (edges: 0=top, 1=right, 2=bottom, 3=left)
MS_TABLE = {
    0: [], 15: [],
    1: [(3, 2)], 14: [(3, 2)],
    2: [(2, 1)], 13: [(2, 1)],
    3: [(3, 1)], 12: [(3, 1)],
    4: [(0, 1)], 11: [(0, 1)],
    5: [(3, 0), (2, 1)], 10: [(3, 2), (0, 1)],
    6: [(0, 2)], 9: [(0, 2)],
    7: [(3, 0)], 8: [(3, 0)],
}


def marching_squares_paths(Z, level, x0=0.0, y0=0.0, span=240.0):
    """Extract interpolated contour line segments at elevation `level`."""
    H, W = Z.shape
    dx, dy = span / (W - 1), span / (H - 1)
    segs = []
    for r in range(H - 1):
        for c in range(W - 1):
            v0, v1, v2, v3 = Z[r, c], Z[r, c + 1], Z[r + 1, c + 1], Z[r + 1, c]
            idx = ((1 if v3 >= level else 0) |
                   (2 if v2 >= level else 0) |
                   (4 if v1 >= level else 0) |
                   (8 if v0 >= level else 0))
            pairs = MS_TABLE[idx]
            if not pairs:
                continue

            def edge_pt(e):
                if e == 0:
                    t = (level - v0) / (v1 - v0 + 1e-12)
                    return (x0 + (c + t) * dx, y0 + r * dy)
                if e == 1:
                    t = (level - v1) / (v2 - v1 + 1e-12)
                    return (x0 + (c + 1) * dx, y0 + (r + t) * dy)
                if e == 2:
                    t = (level - v3) / (v2 - v3 + 1e-12)
                    return (x0 + (c + t) * dx, y0 + (r + 1) * dy)
                t = (level - v0) / (v3 - v0 + 1e-12)
                return (x0 + c * dx, y0 + (r + t) * dy)

            for ea, eb in pairs:
                pa, pb = edge_pt(ea), edge_pt(eb)
                segs.append(f"M{pa[0]:.1f},{pa[1]:.1f}L{pb[0]:.1f},{pb[1]:.1f}")
    return "".join(segs)


def render_topo(h, pal):
    N = 34
    lin = np.linspace(-1.0, 1.0, N)
    X, Y = np.meshgrid(lin, lin)
    Z = np.zeros_like(X)
    peaks = []
    for k in range(3):
        px = -0.45 + (h[4 + k * 3] / 255.0) * 0.90
        py = -0.45 + (h[5 + k * 3] / 255.0) * 0.90
        amp = 0.65 + (h[6 + k * 3] / 255.0) * 0.55
        sig = 0.34 + 0.08 * k
        Z += amp * np.exp(-((X - px) ** 2 + (Y - py) ** 2) / (2.0 * sig * sig))
        peaks.append((px, py, amp))
    Z = (Z - Z.min()) / (Z.max() - Z.min() + 1e-9)

    elems = []
    # Subtle coordinate grid crosshairs
    elems.append(f'<line x1="120" y1="16" x2="120" y2="224" stroke="{pal["line"]}" stroke-width="0.9" opacity="0.22"/>')
    elems.append(f'<line x1="16" y1="120" x2="224" y2="120" stroke="{pal["line"]}" stroke-width="0.9" opacity="0.22"/>')

    levels = [0.18, 0.32, 0.46, 0.60, 0.74, 0.88]
    for li, lv in enumerate(levels):
        d = marching_squares_paths(Z, lv, 0.0, 0.0, 240.0)
        if not d: continue
        is_major = (li % 2 == 1)
        col = pal["major"] if is_major else pal["line"]
        sw = 3.0 if is_major else 1.9
        op = 0.92 if is_major else 0.68
        elems.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" opacity="{op}"/>')

    # Highest summit peak triangle + elevation ring
    ry, rx = np.unravel_index(np.argmax(Z), Z.shape)
    sx, sy = rx * (240.0 / (N - 1)), ry * (240.0 / (N - 1))
    elems.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="11" fill="none" stroke="{pal["accent"]}" stroke-width="2.2" opacity="0.85"/>')
    elems.append(f'<polygon points="{sx:.1f},{sy-6.5:.1f} {sx+6.0:.1f},{sy+4.5:.1f} {sx-6.0:.1f},{sy+4.5:.1f}" fill="{pal["accent"]}"/>')
    return elems


def render_celestial(h, pal):
    elems = []
    # Astrolabe orbital rings + subtle degree ticks
    for r, op in ((98, 0.45), (68, 0.30), (38, 0.22)):
        elems.append(f'<circle cx="120" cy="120" r="{r}" fill="none" stroke="{pal["line"]}" stroke-width="1.5" opacity="{op}" stroke-dasharray="4 4"/>')
    for i in range(12):
        a = i * math.pi / 6.0
        elems.append(f'<line x1="{120+98*math.cos(a):.1f}" y1="{120+98*math.sin(a):.1f}" x2="{120+106*math.cos(a):.1f}" y2="{120+106*math.sin(a):.1f}" stroke="{pal["line"]}" stroke-width="1.8" opacity="0.55"/>')

    # Generate 8 well-spaced stars inside r <= 84 (Poisson-like min distance >= 28u -> zero clumping!)
    stars = []
    seed_int = int.from_bytes(h[4:12], "big")
    rng = np.random.default_rng(seed_int)
    for _ in range(180):
        if len(stars) >= 8:
            break
        ang = float(rng.uniform(0, 2 * math.pi))
        rad = float(math.sqrt(rng.uniform(0.04, 1.0)) * 82.0)
        sx, sy = 120.0 + rad * math.cos(ang), 120.0 + rad * math.sin(ang)
        if all(math.hypot(sx - ox, sy - oy) >= 28.0 for ox, oy, _ in stars):
            mag = float(rng.uniform(3.2, 6.4))
            stars.append((sx, sy, mag))

    # Prim's Minimum Spanning Tree connects stars cleanly with ZERO crossing spaghetti!
    n = len(stars)
    in_tree = {0}
    edges = []
    while len(in_tree) < n:
        best = None
        for u in in_tree:
            for v in range(n):
                if v in in_tree: continue
                d = math.hypot(stars[u][0] - stars[v][0], stars[u][1] - stars[v][1])
                if best is None or d < best[0]:
                    best = (d, u, v)
        if best is None: break
        _, u, v = best
        in_tree.add(v)
        edges.append((u, v))

    for u, v in edges:
        elems.append(f'<line x1="{stars[u][0]:.1f}" y1="{stars[u][1]:.1f}" x2="{stars[v][0]:.1f}" y2="{stars[v][1]:.1f}" stroke="{pal["line"]}" stroke-width="2.2" opacity="0.82"/>')

    # Draw bright stars (largest 2 get 4-point sparkle flare!)
    stars_sorted = sorted(range(n), key=lambda i: stars[i][2], reverse=True)
    for rank, idx in enumerate(stars_sorted):
        sx, sy, mag = stars[idx]
        if rank < 2:
            col = pal["accent"] if rank == 0 else pal["major"]
            arm = mag * 2.3
            elems.append(
                f'<path d="M {sx:.1f} {sy-arm:.1f} Q {sx:.1f} {sy:.1f} {sx+arm:.1f} {sy:.1f} '
                f'Q {sx:.1f} {sy:.1f} {sx:.1f} {sy+arm:.1f} Q {sx:.1f} {sy:.1f} {sx-arm:.1f} {sy:.1f} '
                f'Q {sx:.1f} {sy:.1f} {sx:.1f} {sy-arm:.1f} Z" fill="{col}"/>'
            )
            elems.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{mag*0.65:.1f}" fill="#FFFFFF"/>')
        else:
            elems.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{mag:.1f}" fill="{pal["major"]}"/>')
    return elems


def generate_svg(seed="amrou@snduk.io", mode=None, palette_name=None, size=240, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"topo-celestial-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    mode = mode or MODES[h[0] % len(MODES)]
    palette_name = palette_name or pnames[h[1] % len(pnames)]
    if mode not in MODES: raise ValueError(f"unknown mode {mode!r}")
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")

    pal = palettes[palette_name]
    body = render_topo(h, pal) if mode == "topo" else render_celestial(h, pal)
    clip_id = "tc-" + hashlib.sha256(f"{seed}|{mode}|{palette_name}".encode()).hexdigest()[:8]
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="topo-celestial-svg" data-mode="{mode}" data-palette="{palette_name}">\n'
        f'  <defs>\n'
        f'    <clipPath id="{clip_id}"><circle cx="120" cy="120" r="115"/></clipPath>\n'
        f'    <radialGradient id="{clip_id}-bg" cx="45%" cy="40%" r="65%">\n'
        f'      <stop offset="0%" stop-color="{pal["bg2"]}"/><stop offset="100%" stop-color="{pal["bg"]}"/>\n'
        f'    </radialGradient>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <rect width="240" height="240" fill="url(#{clip_id}-bg)"/>\n'
        f'    ' + "\n    ".join(body) + '\n'
        f'    <circle cx="120" cy="120" r="113.5" fill="none" stroke="{pal["major"]}" stroke-width="2.6" opacity="0.45"/>\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate Swiss topographic or celestial star-map SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--mode", choices=MODES, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.mode, args.palette, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

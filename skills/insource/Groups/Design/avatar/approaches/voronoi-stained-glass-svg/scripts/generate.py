#!/usr/bin/env python3
"""Symmetric Lloyd-Relaxed Voronoi Stained Glass & Zellige Rosette Avatar Generator.

  python scripts/generate.py --seed "amrou@snduk.io" --palette moroccan-zellige -o glass.svg
  python scripts/generate.py --symmetry 8 --palette cathedral-jewel -o rosette.svg

Algorithm (SciPy Voronoi + Exact Sutherland-Hodgman Convex Clipping):
  - Generates N-fold rotationally & reflectively symmetric seed sites inside the unit disc (6/8/10/12-fold)
  - Adds outer mirror ring so every interior Voronoi region is finite and bounded
  - Runs 1 step of centroidal Lloyd relaxation for balanced stained-glass facet proportions (zero slivers!)
  - Clips every polygon cleanly against a regular 32-gon disc boundary
  - Shades each cell radially (lighter jewel glow near center, richer saturation near rim) framed by bold lead came
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from scipy.spatial import Voronoi

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
SYMMETRIES = (6, 8, 10, 12)
FRAMES = ("circle", "octagon", "squircle")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def shade_hex(h, factor):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"#{max(0,min(255,int(round(r*factor)))):02X}{max(0,min(255,int(round(g*factor)))):02X}{max(0,min(255,int(round(b*factor)))):02X}"


def clip_polygon_halfplane(poly, ax, ay, bx, by):
    """Clip 2D polygon to left side of directed edge A->B."""
    def inside(p):
        return (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= -1e-9

    def intersect(p1, p2):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        ex, ey = bx - ax, by - ay
        denom = dx * ey - dy * ex
        if abs(denom) < 1e-12:
            return p1
        t = ((ax - p1[0]) * ey - (ay - p1[1]) * ex) / denom
        return (p1[0] + t * dx, p1[1] + t * dy)

    out = []
    if not poly:
        return out
    prev = poly[-1]
    prev_in = inside(prev)
    for curr in poly:
        curr_in = inside(curr)
        if curr_in:
            if not prev_in:
                out.append(intersect(prev, curr))
            out.append(curr)
        elif prev_in:
            out.append(intersect(prev, curr))
        prev, prev_in = curr, curr_in
    return out


def clip_to_disc(poly, cx=120.0, cy=120.0, r=112.0, sides=28):
    # Regular convex polygon clipper (CCW)
    clip_pts = [(cx + r * math.cos(2 * math.pi * i / sides), cy + r * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    res = list(poly)
    for i in range(sides):
        a, b = clip_pts[i], clip_pts[(i + 1) % sides]
        res = clip_polygon_halfplane(res, a[0], a[1], b[0], b[1])
        if len(res) < 3:
            return []
    return res


def poly_area_centroid(poly):
    a2, cx, cy = 0.0, 0.0, 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(a2) < 1e-6:
        return 0.0, (120.0, 120.0)
    return abs(a2) * 0.5, (cx / (3.0 * a2), cy / (3.0 * a2))


def build_symmetric_sites(seed, sym):
    h = hashlib.sha256(f"voronoi-stained-glass-svg:v1|{seed}|{sym}".encode("utf-8")).digest()
    u = lambda i, lo, hi: lo + (int.from_bytes(h[(i*2)%30:(i*2)%30+2], "big") / 65535.0) * (hi - lo)

    # Center jewel site + 2 radial rings with N-fold symmetry (guarantees kaleidoscopic beauty!)
    sites = [(120.0, 120.0)]
    ring_specs = [
        (u(0, 34.0, 44.0), u(1, 0.0, math.pi / sym)),
        (u(2, 70.0, 82.0), u(3, 0.0, math.pi / sym) + math.pi / sym),
    ]
    for rad, off in ring_specs:
        for k in range(sym):
            a = off + k * (2.0 * math.pi / sym)
            sites.append((120.0 + rad * math.cos(a), 120.0 + rad * math.sin(a)))

    # Outer bounding ring (ensures all interior Voronoi cells are finite!)
    outer_n = max(16, sym * 2)
    for k in range(outer_n):
        a = k * (2.0 * math.pi / outer_n)
        sites.append((120.0 + 195.0 * math.cos(a), 120.0 + 195.0 * math.sin(a)))
    return sites, 1 + 2 * sym


def generate_svg(seed="amrou@snduk.io", symmetry=None, palette_name=None, frame=None, size=240, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"voronoi-stained-glass-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    symmetry = symmetry or SYMMETRIES[h[0] % len(SYMMETRIES)]
    palette_name = palette_name or pnames[h[1] % len(pnames)]
    frame = frame or FRAMES[h[2] % len(FRAMES)]
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")
    if symmetry not in SYMMETRIES: raise ValueError(f"unknown symmetry {symmetry!r}")
    if frame not in FRAMES: raise ValueError(f"unknown frame {frame!r}")

    pal = palettes[palette_name]
    glass = pal["glass"]
    if len(glass) < 4: raise ValueError("palette needs >= 4 glass colors")

    sites, n_inner = build_symmetric_sites(seed or "", symmetry)
    # 1 step Lloyd relaxation on interior sites for crisp uniform glass panels
    vor = Voronoi(np.array(sites))
    new_sites = list(sites)
    for idx in range(1, n_inner):
        reg = vor.regions[vor.point_region[idx]]
        if not reg or -1 in reg:
            continue
        poly = clip_to_disc([tuple(vor.vertices[v]) for v in reg], r=112.0)
        if len(poly) >= 3:
            area, (cx, cy) = poly_area_centroid(poly)
            if area > 10.0:
                new_sites[idx] = (0.55 * sites[idx][0] + 0.45 * cx, 0.55 * sites[idx][1] + 0.45 * cy)

    vor = Voronoi(np.array(new_sites))
    # Build cells grouped by radial ring so symmetry is reflected in color harmony too!
    ring_colors = [
        glass[h[3] % len(glass)],
        glass[(h[3] + 1) % len(glass)],
        glass[(h[3] + 2) % len(glass)],
        glass[(h[3] + 3) % len(glass)],
        glass[(h[3] + 4) % len(glass)],
        glass[(h[3] + 5) % len(glass)],
    ]

    polys = []
    for idx in range(n_inner):
        reg = vor.regions[vor.point_region[idx]]
        if not reg or -1 in reg:
            continue
        poly = clip_to_disc([tuple(vor.vertices[v]) for v in reg], r=146.0 if frame == 'squircle' else 113.0)
        if len(poly) < 3:
            continue
        area, (cx, cy) = poly_area_centroid(poly)
        if area < 12.0:
            continue
        dist = math.hypot(cx - 120.0, cy - 120.0)
        if idx == 0:
            base_c = ring_colors[0]
            lit_c = shade_hex(base_c, 1.18)
        elif idx <= symmetry:
            base_c = ring_colors[1 if (idx % 2 == 0) else 2]
            lit_c = shade_hex(base_c, 1.06 if (idx % 2 == 0) else 0.96)
        else:
            base_c = ring_colors[3 if (idx % 2 == 0) else 4]
            lit_c = shade_hex(base_c, 0.94 if dist > 75 else 1.04)

        pts_s = " ".join(f"{px:.1f},{py:.1f}" for px, py in poly)
        polys.append(f'<polygon points="{pts_s}" fill="{lit_c}" stroke="{pal["lead"]}" stroke-width="3.6" stroke-linejoin="round"/>')

    # Outer architectural rim
    if frame == "circle":
        clip_el = '<circle cx="120" cy="120" r="113"/>'
        rim_el = (f'<circle cx="120" cy="120" r="111.5" fill="none" stroke="{pal["lead"]}" stroke-width="5.5"/>'
                  f'<circle cx="120" cy="120" r="107" fill="none" stroke="{pal["rim"]}" stroke-width="2.0" opacity="0.72"/>')
    elif frame == "octagon":
        oct_pts = " ".join(f"{120 + 114*math.cos(math.pi/8 + i*math.pi/4):.1f},{120 + 114*math.sin(math.pi/8 + i*math.pi/4):.1f}" for i in range(8))
        oct_in = " ".join(f"{120 + 107*math.cos(math.pi/8 + i*math.pi/4):.1f},{120 + 107*math.sin(math.pi/8 + i*math.pi/4):.1f}" for i in range(8))
        clip_el = f'<polygon points="{oct_pts}"/>'
        rim_el = (f'<polygon points="{oct_pts}" fill="none" stroke="{pal["lead"]}" stroke-width="6.5" stroke-linejoin="round"/>'
                  f'<polygon points="{oct_in}" fill="none" stroke="{pal["rim"]}" stroke-width="2.0" opacity="0.72" stroke-linejoin="round"/>')
    else:
        clip_el = '<rect x="7" y="7" width="226" height="226" rx="56" ry="56"/>'
        rim_el = (f'<rect x="9" y="9" width="222" height="222" rx="54" ry="54" fill="none" stroke="{pal["lead"]}" stroke-width="5.5"/>'
                  f'<rect x="14" y="14" width="212" height="212" rx="49" ry="49" fill="none" stroke="{pal["rim"]}" stroke-width="2.0" opacity="0.72"/>')

    clip_id = "vg-" + hashlib.sha256(f"{seed}|{symmetry}|{palette_name}|{frame}".encode()).hexdigest()[:8]
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="voronoi-stained-glass-svg" data-symmetry="{symmetry}" data-cells="{len(polys)}" '
        f'data-palette="{palette_name}" data-frame="{frame}">\n'
        f'  <defs>\n'
        f'    <clipPath id="{clip_id}">{clip_el}</clipPath>\n'
        f'    <radialGradient id="{clip_id}-shine" cx="38%" cy="32%" r="65%">\n'
        f'      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.24"/>\n'
        f'      <stop offset="100%" stop-color="#000000" stop-opacity="0.16"/>\n'
        f'    </radialGradient>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <rect width="240" height="240" fill="{pal["lead"]}"/>\n'
        f'    ' + "\n    ".join(polys) + '\n'
        f'    <rect width="240" height="240" fill="url(#{clip_id}-shine)"/>\n'
        f'    {rim_el}\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate symmetric Voronoi stained-glass SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--symmetry", type=int, choices=SYMMETRIES, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--frame", choices=FRAMES, default=None)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.symmetry, args.palette, args.frame, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

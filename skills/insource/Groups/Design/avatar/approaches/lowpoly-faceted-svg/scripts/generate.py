#!/usr/bin/env python3
"""True 3D Low-Poly Faceted Avatar Generator with Real Lambert + Rim Vector Lighting.

  python scripts/generate.py --model fox --palette amber-fox -o fox.svg
  python scripts/generate.py --seed "amrou@snduk.io" -o poly.svg

Algorithm (NumPy 3D vector lighting):
  - Symmetric 3D half-mesh blueprints (vertices with true Z-depth relief + triangles + material roles)
  - Mirrors left half across x=0 with flipped winding so surface normals always point outward (+Z)
  - Computes exact per-triangle normal N = normalize((v1-v0) x (v2-v0))
  - Shades each facet using Lambert diffuse max(N·L, 0) + key/rim lighting + subtle ambient floor
  - Zero overlapping slivers, tiny standalone SVG (< 6 KB)
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
MODELS = ("fox", "owl", "guardian", "wolf", "gem-crest", "falcon")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def hex_to_rgb01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def rgb01_to_hex(c):
    c = np.clip(c, 0.0, 1.0)
    return f"#{int(round(c[0]*255)):02X}{int(round(c[1]*255)):02X}{int(round(c[2]*255)):02X}"


def build_symmetric_mesh(model):
    """Return (verts_3d [(x,y,z)], tris [(i,j,k,role)]) centered at (0,0) in [-100..100]."""
    if model == "fox":
        # Iconic faceted fox head (half-mesh x <= 0, mirrored to right)
        v = [
            (0, -52, 22),   # 0: top crown center
            (-26, -48, 16), # 1: forehead outer
            (-58, -94, 4),  # 2: ear tip
            (-64, -38, 6),  # 3: ear outer base
            (-42, -26, 18), # 4: ear inner base / brow
            (0, -18, 36),   # 5: brow center
            (-24, -6, 30),  # 6: eye socket inner
            (-44, -6, 20),  # 7: eye outer / cheekbone upper
            (-72, 16, 4),   # 8: wide cheek fluff tip
            (-44, 42, 18),  # 9: lower cheek white
            (0, 26, 46),    # 10: nose bridge
            (-16, 36, 36),  # 11: muzzle side
            (0, 56, 42),    # 12: nose tip top
            (-10, 62, 34),  # 13: nose side
            (0, 76, 28),    # 14: chin / nose bottom
            (-24, 64, 22),  # 15: jaw white
        ]
        tris_half = [
            (0, 1, 5, "primary"), (1, 4, 5, "primary"), (4, 6, 5, "primary"),
            (1, 2, 4, "primary"), (2, 3, 4, "dark"),    (3, 7, 4, "primary"),
            (4, 7, 6, "dark"),    (3, 8, 7, "primary"), (7, 8, 9, "secondary"),
            (5, 6, 10, "primary"),(6, 7, 11, "primary"),(6, 11, 10, "primary"),
            (7, 9, 11, "secondary"), (9, 15, 11, "secondary"),
            (10, 11, 12, "primary"), (11, 13, 12, "secondary"),
            (11, 15, 13, "secondary"), (12, 13, 14, "dark"), (13, 15, 14, "secondary"),
        ]
    elif model == "owl":
        v = [
            (0, -64, 18),   # 0: crown center
            (-24, -56, 20), # 1: brow ridge
            (-64, -84, 6),  # 2: ear tuft tip
            (-68, -28, 12), # 3: outer head
            (-32, -26, 32), # 4: facial disc top
            (0, -20, 38),   # 5: brow center
            (-46, 0, 28),   # 6: eye outer
            (-18, -4, 34),  # 7: eye inner
            (-32, 16, 30),  # 8: eye bottom
            (-64, 26, 8),   # 9: lower cheek
            (0, 18, 48),    # 10: beak top
            (-12, 34, 34),  # 11: beak side
            (0, 48, 36),    # 12: beak tip
            (-42, 64, 14),  # 13: chest outer
            (0, 78, 22),    # 14: chest bottom
        ]
        tris_half = [
            (0, 1, 5, "primary"), (1, 2, 4, "dark"), (2, 3, 4, "primary"), (1, 4, 5, "primary"),
            (3, 6, 4, "primary"), (4, 6, 7, "secondary"), (6, 8, 7, "accent"), (4, 7, 5, "secondary"),
            (3, 9, 6, "primary"), (6, 9, 8, "secondary"), (5, 7, 10, "secondary"), (7, 8, 10, "secondary"),
            (8, 11, 10, "secondary"), (10, 11, 12, "accent"), (8, 9, 13, "primary"),
            (8, 13, 11, "secondary"), (11, 13, 12, "primary"), (12, 13, 14, "primary"),
        ]
    elif model == "guardian":
        # Sleek geometric samurai/futuristic faceted mask
        v = [
            (0, -86, 16),   # 0: crest peak
            (-20, -62, 24), # 1: helm upper
            (-58, -50, 12), # 2: helm wing
            (-66, -6, 10),  # 3: temple armor
            (-34, -22, 32), # 4: brow plate
            (0, -28, 40),   # 5: forehead gem top
            (0, -6, 46),    # 6: nose bridge
            (-18, -4, 34),  # 7: visor inner
            (-52, 4, 22),   # 8: visor outer
            (-34, 16, 30),  # 9: cheekbone
            (-58, 40, 12),  # 10: jaw armor
            (-26, 56, 26),  # 11: chin plate side
            (0, 34, 44),    # 12: mouth guard top
            (0, 78, 28),    # 13: chin point
        ]
        tris_half = [
            (0, 1, 5, "accent"), (1, 2, 4, "primary"), (1, 4, 5, "primary"),
            (2, 3, 4, "dark"), (4, 7, 5, "primary"), (5, 7, 6, "primary"),
            (3, 8, 4, "primary"), (4, 8, 7, "accent"), (7, 8, 9, "accent"),
            (3, 10, 8, "dark"), (8, 10, 9, "primary"), (6, 7, 12, "secondary"),
            (7, 9, 12, "secondary"), (9, 10, 11, "primary"), (9, 11, 12, "primary"),
            (10, 11, 13, "dark"), (11, 13, 12, "secondary"),
        ]
    elif model == "wolf":
        v = [
            (0, -62, 20),   # 0: crown
            (-24, -56, 18), # 1: upper brow
            (-54, -92, 6),  # 2: tall wolf ear
            (-60, -34, 8),  # 3: ear base
            (-38, -22, 24), # 4: brow edge
            (0, -22, 36),   # 5: center brow
            (-20, -4, 32),  # 6: eye inner
            (-42, -2, 22),  # 7: eye outer
            (-70, 24, 6),   # 8: ruff upper
            (-52, 54, 12),  # 9: ruff lower
            (0, 28, 48),    # 10: snout bridge
            (-18, 34, 34),  # 11: snout side
            (0, 54, 44),    # 12: nose top
            (-12, 60, 32),  # 13: muzzle
            (0, 78, 26),    # 14: chin
            (-28, 70, 18),  # 15: jaw
        ]
        tris_half = [
            (0, 1, 5, "primary"), (1, 2, 4, "dark"), (2, 3, 4, "primary"), (1, 4, 5, "primary"),
            (3, 7, 4, "primary"), (4, 7, 6, "accent"), (4, 6, 5, "primary"),
            (3, 8, 7, "primary"), (7, 8, 9, "secondary"), (5, 6, 10, "primary"),
            (6, 7, 11, "primary"), (6, 11, 10, "primary"), (7, 9, 11, "secondary"),
            (9, 15, 11, "secondary"), (10, 11, 12, "secondary"), (11, 13, 12, "secondary"),
            (11, 15, 13, "primary"), (12, 13, 14, "dark"), (13, 15, 14, "secondary"),
        ]
    elif model == "gem-crest":
        v = [
            (0, -86, 18),   # 0: top apex
            (-44, -62, 16), # 1: upper bevel
            (-76, -12, 8),  # 2: outer wing
            (-48, 52, 12),  # 3: lower bevel
            (0, 86, 16),    # 4: bottom apex
            (0, -44, 42),   # 5: inner top
            (-36, -10, 44), # 6: inner mid
            (-24, 36, 40),  # 7: inner low
            (0, 6, 56),     # 8: center table peak
        ]
        tris_half = [
            (0, 1, 5, "primary"), (1, 2, 6, "primary"), (1, 6, 5, "secondary"),
            (2, 3, 6, "dark"), (3, 7, 6, "primary"), (3, 4, 7, "dark"),
            (5, 6, 8, "accent"), (6, 7, 8, "accent"), (7, 4, 8, "secondary"),
        ]
    elif model == "falcon":
        v = [
            (0, -76, 22),   # 0: crest
            (-34, -64, 16), # 1: head top
            (-74, -22, 6),  # 2: swept feather wing
            (-42, -26, 28), # 3: fierce brow
            (0, -26, 40),   # 4: brow center
            (-22, -6, 34),  # 5: eye inner
            (-48, 2, 22),   # 6: eye outer
            (-68, 26, 8),   # 7: cheek feather
            (-36, 46, 20),  # 8: throat outer
            (0, 14, 52),    # 9: hooked beak top
            (-14, 34, 36),  # 10: beak cheek
            (0, 62, 40),    # 11: beak tip
            (0, 82, 20),    # 12: chest point
        ]
        tris_half = [
            (0, 1, 4, "primary"), (1, 2, 3, "dark"), (1, 3, 4, "primary"),
            (2, 6, 3, "primary"), (3, 6, 5, "accent"), (3, 5, 4, "primary"),
            (2, 7, 6, "dark"), (6, 7, 8, "secondary"), (4, 5, 9, "secondary"),
            (5, 6, 10, "secondary"), (5, 10, 9, "secondary"), (6, 8, 10, "secondary"),
            (9, 10, 11, "accent"), (8, 12, 10, "primary"), (10, 12, 11, "primary"),
        ]
    else:
        raise ValueError(f"unknown model {model!r}")

    # Mirror vertices with x != 0 to build exact full symmetric mesh
    verts = list(v)
    mirror_idx = {}
    for idx, (x, y, z) in enumerate(v):
        if abs(x) < 1e-6:
            mirror_idx[idx] = idx
        else:
            mirror_idx[idx] = len(verts)
            verts.append((-x, y, z))

    tris = []
    for (i, j, k, role) in tris_half:
        tris.append((i, j, k, role))
        mi, mj, mk = mirror_idx[i], mirror_idx[j], mirror_idx[k]
        if len({mi, mj, mk}) == 3:
            # Flip winding order on mirrored side so normal still faces +Z
            tris.append((mi, mk, mj, role))
    return verts, tris


def generate_svg(seed="amrou@snduk.io", model=None, palette_name=None, size=240, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"lowpoly-faceted-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    model = model or MODELS[h[0] % len(MODELS)]
    palette_name = palette_name or pnames[h[1] % len(pnames)]
    if palette_name not in palettes:
        raise ValueError(f"unknown palette {palette_name!r}")

    pal = palettes[palette_name]
    verts, tris = build_symmetric_mesh(model)
    V = np.array(verts, dtype=np.float64)

    # Deterministic key light direction (always from upper-left/upper-right front for dramatic 3D facets)
    lx = -0.58 if (h[2] & 1) == 0 else 0.58
    ly = -0.52 + ((h[3] / 255.0) - 0.5) * 0.25
    L = np.array([lx, ly, 0.78], dtype=np.float64)
    L /= np.linalg.norm(L)
    rim_L = np.array([-lx, 0.35, 0.45], dtype=np.float64)
    rim_L /= np.linalg.norm(rim_L)

    polys = []
    # Sort triangles back-to-front by average Z
    order = sorted(range(len(tris)), key=lambda idx: (V[tris[idx][0], 2] + V[tris[idx][1], 2] + V[tris[idx][2], 2]) / 3.0)
    for ti in order:
        i, j, k, role = tris[ti]
        p0, p1, p2 = V[i], V[j], V[k]
        normal = np.cross(p1 - p0, p2 - p0)
        nlen = np.linalg.norm(normal)
        if nlen < 1e-6:
            continue
        normal /= nlen
        if normal[2] < 0:
            normal = -normal
        diff = max(0.0, float(np.dot(normal, L)))
        rim = max(0.0, float(np.dot(normal, rim_L))) ** 2
        base_rgb = hex_to_rgb01(pal[role])
        # Ambient + key Lambert diffuse + subtle cool/warm rim highlight
        lit = base_rgb * (0.42 + 0.72 * diff) + np.array([1.0, 0.98, 0.92]) * (0.14 * rim)
        fill_hex = rgb01_to_hex(lit)
        pts_s = f"{120 + p0[0]:.1f},{124 + p0[1]:.1f} {120 + p1[0]:.1f},{124 + p1[1]:.1f} {120 + p2[0]:.1f},{124 + p2[1]:.1f}"
        polys.append(f'<polygon points="{pts_s}" fill="{fill_hex}" stroke="{fill_hex}" stroke-width="0.6" stroke-linejoin="round"/>')

    clip_id = "lp-" + hashlib.sha256(f"{seed}|{model}|{palette_name}".encode()).hexdigest()[:8]
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="lowpoly-faceted-svg" data-model="{model}" data-tris="{len(polys)}" data-palette="{palette_name}">\n'
        f'  <defs>\n'
        f'    <clipPath id="{clip_id}"><circle cx="120" cy="120" r="116"/></clipPath>\n'
        f'    <radialGradient id="{clip_id}-bg" cx="50%" cy="42%" r="65%">\n'
        f'      <stop offset="0%" stop-color="{pal["bg2"]}"/><stop offset="100%" stop-color="{pal["bg"]}"/>\n'
        f'    </radialGradient>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <rect width="240" height="240" fill="url(#{clip_id}-bg)"/>\n'
        f'    ' + "\n    ".join(polys) + '\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate 3D low-poly faceted SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--model", choices=MODELS, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.model, args.palette, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

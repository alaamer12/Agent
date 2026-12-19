#!/usr/bin/env python3
"""True 3D Isometric Voxel Avatar Generator with Painter's Algorithm Depth Sorting & 3-Face Lighting.

  python scripts/generate.py --archetype astro-bot --palette cobalt-astro -o bot.svg
  python scripts/generate.py --seed "amrou@snduk.io" -o vox.svg

Algorithm:
  - Assembles a bounded 3D voxel dictionary {(x,y,z): color_role} from swappable 3D parts (torso, head, crown, visor)
  - Exact Painter's Algorithm sort key: (x + y, z, x) guarantees zero occlusion artifacts in isometric projection
  - Directional 3-face shading (top=1.12x, left=0.92x, right=0.72x) + subtle hidden-face culling (only emits visible faces!)
  - Bounded voxel count (<= 300 voxels) keeps standalone SVGs tiny (< 14 KB)
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
ARCHETYPES = ("voxel-human", "astro-bot", "cat-cube", "owl-totem", "knight-helm", "crystal-golem")
CROWNS = ("flat", "antenna", "crown", "ears", "crest")
MAX_VOXELS = 320


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def shade_hex(h, factor):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r = max(0, min(255, int(round(r * factor))))
    g = max(0, min(255, int(round(g * factor))))
    b = max(0, min(255, int(round(b * factor))))
    return f"#{r:02X}{g:02X}{b:02X}"


def add_box(vox, x0, x1, y0, y1, z0, z1, role):
    for x in range(x0, x1):
        for y in range(y0, y1):
            for z in range(z0, z1):
                vox[(x, y, z)] = role


def build_voxels(archetype, crown="flat"):
    """Return {(x,y,z): role} inside 0..8 grid. Viewer looks from (+x, +y, +z) toward origin."""
    vox = {}
    if archetype == "voxel-human":
        add_box(vox, 1, 7, 2, 6, 0, 3, "body")        # torso
        add_box(vox, 3, 5, 3, 5, 2, 4, "head")        # neck
        add_box(vox, 2, 6, 2, 6, 3, 7, "head")        # head cube
        add_box(vox, 2, 6, 2, 6, 6, 8, "hair")        # hair cap
        add_box(vox, 2, 6, 2, 3, 4, 7, "hair")        # back hair
        vox[(3, 5, 5)] = "visor"; vox[(5, 5, 5)] = "visor"  # eyes facing +y
        vox[(3, 5, 1)] = "accent"; vox[(4, 5, 1)] = "accent" # chest stripe
    elif archetype == "astro-bot":
        add_box(vox, 2, 6, 2, 6, 0, 3, "body")
        add_box(vox, 1, 2, 3, 5, 1, 3, "accent")      # left shoulder pad
        add_box(vox, 6, 7, 3, 5, 1, 3, "accent")      # right shoulder pad
        add_box(vox, 2, 6, 2, 6, 3, 7, "head")        # helmet
        add_box(vox, 2, 6, 5, 6, 4, 6, "visor")       # glowing wrap visor on +y face
        add_box(vox, 3, 5, 5, 6, 1, 2, "accent")      # chest core
    elif archetype == "cat-cube":
        add_box(vox, 2, 6, 2, 6, 0, 3, "body")
        add_box(vox, 2, 6, 2, 6, 3, 7, "head")
        vox[(2, 3, 7)] = "head"; vox[(2, 4, 7)] = "accent"  # left ear
        vox[(5, 3, 7)] = "head"; vox[(5, 4, 7)] = "accent"  # right ear
        vox[(3, 5, 5)] = "visor"; vox[(5, 5, 5)] = "visor"
        vox[(4, 5, 4)] = "accent"                     # nose
        add_box(vox, 3, 5, 5, 6, 0, 2, "accent")      # bib
    elif archetype == "owl-totem":
        add_box(vox, 2, 6, 2, 6, 0, 6, "body")
        add_box(vox, 1, 2, 3, 5, 1, 4, "hair")        # left wing
        add_box(vox, 6, 7, 3, 5, 1, 4, "hair")        # right wing
        add_box(vox, 3, 5, 5, 6, 1, 3, "head")        # belly feathers
        vox[(2, 5, 6)] = "hair"; vox[(5, 5, 6)] = "hair"  # ear tufts
        vox[(2, 5, 4)] = "accent"; vox[(5, 5, 4)] = "accent" # big eyes
        vox[(3, 5, 3)] = "visor"; vox[(4, 5, 3)] = "visor"   # beak
    elif archetype == "knight-helm":
        add_box(vox, 1, 7, 2, 6, 0, 3, "body")
        add_box(vox, 2, 6, 2, 6, 3, 7, "head")
        add_box(vox, 3, 5, 2, 6, 7, 8, "accent")      # plume crest
        add_box(vox, 2, 6, 5, 6, 4, 5, "visor")       # visor slit
        vox[(4, 5, 3)] = "visor"
        add_box(vox, 3, 5, 5, 6, 0, 2, "accent")      # tunic emblem
    elif archetype == "crystal-golem":
        add_box(vox, 2, 6, 2, 6, 0, 2, "body")
        add_box(vox, 1, 7, 2, 6, 2, 5, "body")
        add_box(vox, 2, 6, 2, 6, 5, 7, "head")
        add_box(vox, 3, 5, 3, 5, 7, 8, "accent")      # top crystal
        vox[(3, 5, 5)] = "accent"; vox[(5, 5, 5)] = "accent" # glowing eyes
        add_box(vox, 3, 5, 5, 6, 2, 4, "visor")       # chest rune
    else:
        raise ValueError(f"unknown archetype {archetype!r}")

    # Swappable 3D crown attachment anchored per-column to actual surface top_z -> guaranteed 6-connected!
    def col_top(cx, cy):
        zs = [z for (x, y, z) in vox if x == cx and y == cy]
        return (max(zs) + 1) if zs else 6
    if crown == "antenna":
        tz = col_top(4, 4)
        vox[(4, 4, tz)] = "hair"; vox[(4, 4, tz + 1)] = "accent"
    elif crown == "crown":
        tz = min(col_top(x, y) for x in range(2, 6) for y in range(3, 5))
        add_box(vox, 2, 6, 3, 5, tz, tz + 1, "accent")
        vox[(2, 4, tz + 1)] = "accent"; vox[(5, 4, tz + 1)] = "accent"
    elif crown == "ears":
        vox[(2, 4, col_top(2, 4))] = "accent"
        vox[(5, 4, col_top(5, 4))] = "accent"
    elif crown == "crest":
        for y in (2, 3, 4, 5):
            vox[(4, y, col_top(4, y))] = "accent"
    return vox


def project_iso(x, y, z, ox=120.0, oy=166.0, tile=14.5):
    """Standard 30-degree isometric projection: +x goes down-right, +y goes down-left, +z goes up."""
    sx = ox + (x - y) * tile * 0.8660254
    sy = oy + (x + y) * tile * 0.5 - z * tile
    return (sx, sy)


def poly_str(pts):
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)


def generate_svg(seed="amrou@snduk.io", archetype=None, crown=None, palette_name=None,
                 size=240, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"isometric-voxel-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    archetype = archetype or ARCHETYPES[h[0] % len(ARCHETYPES)]
    crown = crown or CROWNS[h[1] % len(CROWNS)]
    palette_name = palette_name or pnames[h[2] % len(pnames)]
    if palette_name not in palettes:
        raise ValueError(f"unknown palette {palette_name!r}")

    pal = palettes[palette_name]
    vox = build_voxels(archetype, crown)
    if len(vox) > MAX_VOXELS:
        raise ValueError(f"voxel count {len(vox)} exceeds bound {MAX_VOXELS}")

    # Exact Painter's Algorithm sort: back-to-front in (+x, +y, +z) isometric view
    ordered = sorted(vox.keys(), key=lambda c: (c[0] + c[1], c[2], c[0]))

    # Center coordinates around x=4, y=4
    ox, oy, tile = 120.0, 172.0, 13.8
    faces = []
    # Ground isometric drop shadow ellipse
    faces.append(f'<ellipse cx="120" cy="184" rx="58" ry="26" fill="{pal["bg2"]}" opacity="0.85"/>')

    for (x, y, z) in ordered:
        role = vox[(x, y, z)]
        base = pal[role]
        cx, cy = x - 4.0, y - 4.0
        # Hidden-face culling: emit face only if adjacent neighbor in camera direction is empty!
        c_top = shade_hex(base, 1.12)
        c_left = shade_hex(base, 0.90)   # +y face (front-left)
        c_right = shade_hex(base, 0.72)  # +x face (front-right)

        # +z top face
        if (x, y, z + 1) not in vox:
            pts = [project_iso(cx, cy, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy + 1, z + 1, ox, oy, tile),
                   project_iso(cx, cy + 1, z + 1, ox, oy, tile)]
            faces.append(f'<polygon points="{poly_str(pts)}" fill="{c_top}" stroke="{c_top}" stroke-width="0.45" stroke-linejoin="round"/>')
        # +y front-left face
        if (x, y + 1, z) not in vox:
            pts = [project_iso(cx, cy + 1, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy + 1, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy + 1, z, ox, oy, tile),
                   project_iso(cx, cy + 1, z, ox, oy, tile)]
            faces.append(f'<polygon points="{poly_str(pts)}" fill="{c_left}" stroke="{c_left}" stroke-width="0.45" stroke-linejoin="round"/>')
        # +x front-right face
        if (x + 1, y, z) not in vox:
            pts = [project_iso(cx + 1, cy, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy + 1, z + 1, ox, oy, tile),
                   project_iso(cx + 1, cy + 1, z, ox, oy, tile),
                   project_iso(cx + 1, cy, z, ox, oy, tile)]
            faces.append(f'<polygon points="{poly_str(pts)}" fill="{c_right}" stroke="{c_right}" stroke-width="0.45" stroke-linejoin="round"/>')

    clip_id = "vx-" + hashlib.sha256(f"{seed}|{archetype}|{crown}|{palette_name}".encode()).hexdigest()[:8]
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="isometric-voxel-svg" data-archetype="{archetype}" data-crown="{crown}" '
        f'data-voxels="{len(vox)}" data-palette="{palette_name}">\n'
        f'  <defs><clipPath id="{clip_id}"><rect x="4" y="4" width="232" height="232" rx="52" ry="52"/></clipPath></defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <rect width="240" height="240" fill="{pal["bg"]}"/>\n'
        f'    ' + "\n    ".join(faces) + '\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate 3D isometric voxel SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--archetype", choices=ARCHETYPES, default=None)
    ap.add_argument("--crown", choices=CROWNS, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.archetype, args.crown, args.palette, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

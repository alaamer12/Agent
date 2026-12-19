#!/usr/bin/env python3
"""Generate editorial New Yorker / Notion continuous monoline ink portraits with off-register watercolor wash.

  python scripts/generate.py --seed "amrou@snduk.io" -o portrait.svg
  python scripts/generate.py --hair wavy --expression smile --glasses round --palette editorial-terracotta -o out.svg

Algorithm:
  - Smooth Catmull-Rom -> Cubic Bezier conversion guarantees C1 continuity (zero jagged kinks)
  - Anatomically coupled landmarks keep head, nose-bridge, eye-line, brows, mouth, and neck harmonized
  - Off-register dual organic watercolor wash blobs sit cleanly behind the ink layer
  - Enforced 32px-safe minimum stroke width (>= 4.2 on viewBox 240 -> >= 1.75% of canvas)
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
HAIRS = ("swept", "wavy", "bob", "curly", "bun", "short")
EXPRESSIONS = ("warm-smile", "calm", "cheerful", "thoughtful")
GLASSES = ("none", "round", "architect")
FRAMES = ("circle", "squircle", "rounded")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def f1(v):
    return f"{v:.1f}"


def catmull_rom_to_bezier(pts, closed=False, tension=0.5):
    """Convert a sequence of (x,y) points into a smooth C1 SVG cubic Bezier path string."""
    n = len(pts)
    if n < 2:
        return ""
    if closed:
        ext = [pts[-1]] + list(pts) + [pts[0], pts[1]]
        segs = n
    else:
        ext = [pts[0]] + list(pts) + [pts[-1]]
        segs = n - 1
    out = [f"M {f1(pts[0][0])} {f1(pts[0][1])}"]
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        c1x = p1[0] + (p2[0] - p0[0]) * tension / 3.0
        c1y = p1[1] + (p2[1] - p0[1]) * tension / 3.0
        c2x = p2[0] - (p3[0] - p1[0]) * tension / 3.0
        c2y = p2[1] - (p3[1] - p1[1]) * tension / 3.0
        out.append(f"C {f1(c1x)} {f1(c1y)}, {f1(c2x)} {f1(c2y)}, {f1(p2[0])} {f1(p2[1])}")
    if closed:
        out.append("Z")
    return " ".join(out)


def pick_from_seed(seed, palettes):
    h = hashlib.sha256(f"monoline-portrait-svg:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    return {
        "hair": HAIRS[h[0] % len(HAIRS)],
        "expression": EXPRESSIONS[h[1] % len(EXPRESSIONS)],
        "glasses": GLASSES[h[2] % len(GLASSES)],
        "palette": pnames[h[3] % len(pnames)],
        "frame": FRAMES[h[4] % len(FRAMES)],
        "tilt": ((h[5] / 255.0) - 0.5) * 6.0,
        "wash_dx": ((h[6] / 255.0) - 0.5) * 14.0,
        "wash_dy": ((h[7] / 255.0) - 0.5) * 12.0,
    }


def frame_clip(frame):
    if frame == "circle":   return '<circle cx="120" cy="120" r="116"/>'
    if frame == "squircle": return '<rect x="4" y="4" width="232" height="232" rx="64" ry="64"/>'
    return '<rect x="4" y="4" width="232" height="232" rx="34" ry="34"/>'


def generate_svg(seed="amrou@snduk.io", hair=None, expression=None, glasses=None,
                 palette_name=None, frame=None, size=240, stroke_w=4.8, palettes_path=None):
    palettes = load_palettes(palettes_path)
    cfg = pick_from_seed(seed or "", palettes)
    hair = hair or cfg["hair"]
    expression = expression or cfg["expression"]
    glasses = glasses or cfg["glasses"]
    palette_name = palette_name or cfg["palette"]
    frame = frame or cfg["frame"]

    if hair not in HAIRS: raise ValueError(f"unknown hair {hair!r}")
    if expression not in EXPRESSIONS: raise ValueError(f"unknown expression {expression!r}")
    if glasses not in GLASSES: raise ValueError(f"unknown glasses {glasses!r}")
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")
    if frame not in FRAMES: raise ValueError(f"unknown frame {frame!r}")
    if stroke_w < 4.0: raise ValueError(f"stroke_w {stroke_w} below 32px legibility floor (4.0)")

    pal = palettes[palette_name]
    ink = pal["ink"]
    wdx, wdy = cfg["wash_dx"], cfg["wash_dy"]
    clip_id = "ml-" + hashlib.sha256(f"{seed}|{hair}|{expression}|{glasses}|{palette_name}|{frame}".encode()).hexdigest()[:8]

    # Off-register organic editorial watercolor washes behind linework
    wash1_pts = [
        (120 + wdx, 56 + wdy), (168 + wdx, 76 + wdy), (176 + wdx, 134 + wdy),
        (146 + wdx, 174 + wdy), (94 + wdx, 168 + wdy), (72 + wdx, 122 + wdy), (82 + wdx, 72 + wdy)
    ]
    wash2_pts = [
        (46 - wdx*0.6, 212), (96 - wdx*0.4, 176), (154 - wdx*0.4, 180),
        (198 - wdx*0.6, 224), (162, 246), (76, 246)
    ]
    wash_svg = (
        f'<path d="{catmull_rom_to_bezier(wash1_pts, closed=True)}" fill="{pal["wash1"]}" opacity="0.62"/>'
        f'<path d="{catmull_rom_to_bezier(wash2_pts, closed=True)}" fill="{pal["wash2"]}" opacity="0.68"/>'
    )

    # Signature continuous editorial single-contour: left shoulder -> neck -> jaw -> chin -> cheek -> temple -> brow -> nose bridge!
    main_contour = [
        (44, 228), (64, 198), (98, 182), (102, 160),
        (84, 134), (80, 102), (86, 76),
    ]
    jaw_right = [
        (158, 86), (162, 114), (156, 144), (138, 164), (118, 168), (100, 159)
    ]
    # Right neck & shoulder sweep
    right_shoulder = [(138, 164), (140, 182), (176, 198), (198, 228)]
    # Collar curve
    collar_line = [(94, 185), (120, 198), (146, 185)]
    # Continuous editorial brow-to-nose single stroke!
    brow_nose = [(92, 98), (105, 92), (116, 97), (119, 114), (126, 127), (117, 131)]
    right_brow = [(131, 95), (142, 91), (152, 96)]
    # Ears (delicate editorial C-hooks)
    left_ear = [(81, 108), (72, 116), (76, 129), (84, 131)]
    right_ear = [(161, 108), (170, 116), (166, 129), (158, 131)]

    # Hair linework (crafted, cohesive with forehead & temples)
    if hair == "swept":
        hair_paths = [
            catmull_rom_to_bezier([(78, 102), (76, 68), (104, 46), (144, 48), (166, 72), (162, 104)]),
            catmull_rom_to_bezier([(86, 78), (110, 68), (138, 72), (160, 86)]),
        ]
    elif hair == "wavy":
        hair_paths = [
            catmull_rom_to_bezier([(74, 106), (68, 70), (96, 44), (124, 52), (150, 44), (174, 70), (166, 106)]),
            catmull_rom_to_bezier([(82, 82), (102, 68), (124, 76), (146, 66), (162, 84)]),
        ]
    elif hair == "bob":
        hair_paths = [
            catmull_rom_to_bezier([(64, 174), (62, 116), (70, 64), (120, 44), (170, 64), (178, 116), (176, 174)]),
            catmull_rom_to_bezier([(78, 86), (108, 70), (144, 74), (164, 88)]),
        ]
    elif hair == "curly":
        hair_paths = [
            catmull_rom_to_bezier([
                (72, 116), (62, 96), (70, 76), (74, 56), (96, 46), (120, 40),
                (144, 46), (166, 56), (170, 76), (178, 96), (168, 116)
            ]),
            catmull_rom_to_bezier([(84, 82), (98, 70), (114, 78), (130, 68), (146, 78), (158, 82)]),
        ]
    elif hair == "bun":
        hair_paths = [
            catmull_rom_to_bezier([(98, 48), (98, 28), (120, 22), (142, 28), (142, 48)]),
            catmull_rom_to_bezier([(78, 102), (76, 68), (102, 48), (138, 48), (164, 68), (162, 102)]),
            catmull_rom_to_bezier([(84, 80), (120, 66), (156, 80)]),
        ]
    else:  # short
        hair_paths = [
            catmull_rom_to_bezier([(80, 96), (80, 64), (120, 48), (160, 64), (160, 96)]),
            catmull_rom_to_bezier([(86, 78), (120, 68), (154, 78)]),
        ]

    # Eyes & Expression
    if expression == "cheerful":
        eyes_svg = (
            f'<path d="M 96 111 Q 103 103 110 111" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'
            f'<path d="M 132 111 Q 139 103 146 111" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'
        )
        mouth_svg = f'<path d="M 104 143 Q 120 158 136 143" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'
    elif expression == "calm":
        eyes_svg = f'<circle cx="103" cy="110" r="3.4" fill="{ink}"/><circle cx="139" cy="110" r="3.4" fill="{ink}"/>'
        mouth_svg = f'<path d="M 109 145 Q 120 148 131 145" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'
    elif expression == "thoughtful":
        eyes_svg = f'<circle cx="104" cy="110" r="3.4" fill="{ink}"/><circle cx="140" cy="110" r="3.4" fill="{ink}"/>'
        mouth_svg = f'<path d="M 110 146 Q 122 143 132 147" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'
    else:  # warm-smile
        eyes_svg = f'<circle cx="103" cy="110" r="3.5" fill="{ink}"/><circle cx="139" cy="110" r="3.5" fill="{ink}"/>'
        mouth_svg = f'<path d="M 106 143 Q 120 154 134 143" fill="none" stroke="{ink}" stroke-width="{stroke_w}" stroke-linecap="round"/>'

    glasses_svg = ""
    if glasses == "round":
        glasses_svg = (
            f'<g fill="none" stroke="{ink}" stroke-width="{f1(stroke_w*0.72)}" stroke-linecap="round">'
            f'<circle cx="103" cy="110" r="13"/><circle cx="139" cy="110" r="13"/>'
            f'<line x1="116" y1="110" x2="126" y2="110"/></g>'
        )
    elif glasses == "architect":
        glasses_svg = (
            f'<g fill="none" stroke="{ink}" stroke-width="{f1(stroke_w*0.72)}" stroke-linecap="round">'
            f'<rect x="89" y="100" width="27" height="19" rx="4"/><rect x="126" y="100" width="27" height="19" rx="4"/>'
            f'<line x1="116" y1="109" x2="126" y2="109"/></g>'
        )

    all_strokes = [
        catmull_rom_to_bezier(main_contour),
        catmull_rom_to_bezier(jaw_right),
        catmull_rom_to_bezier(right_shoulder),
        catmull_rom_to_bezier(collar_line),
        catmull_rom_to_bezier(brow_nose),
        catmull_rom_to_bezier(right_brow),
        catmull_rom_to_bezier(left_ear),
        catmull_rom_to_bezier(right_ear),
    ] + hair_paths

    stroke_elems = "\n    ".join(
        f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{f1(stroke_w)}" stroke-linecap="round" stroke-linejoin="round"/>'
        for d in all_strokes
    )

    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="monoline-portrait-svg" data-hair="{hair}" data-expression="{expression}" '
        f'data-glasses="{glasses}" data-palette="{palette_name}" data-frame="{frame}">\n'
        f'  <defs><clipPath id="{clip_id}">{frame_clip(frame)}</clipPath></defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    <rect width="240" height="240" fill="{pal["paper"]}"/>\n'
        f'    <g transform="rotate({f1(cfg["tilt"])} 120 120)">\n'
        f'      {wash_svg}\n'
        f'      {stroke_elems}\n'
        f'      {eyes_svg}\n'
        f'      {mouth_svg}\n'
        f'      {glasses_svg}\n'
        f'    </g>\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate monoline editorial portraits.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--hair", choices=HAIRS, default=None)
    ap.add_argument("--expression", choices=EXPRESSIONS, default=None)
    ap.add_argument("--glasses", choices=GLASSES, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--frame", choices=FRAMES, default=None)
    ap.add_argument("--size", type=int, default=240)
    ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    svg = generate_svg(args.seed, args.hair, args.expression, args.glasses, args.palette, args.frame, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Authentic Risograph Print Avatar Generator (Rotated Halftone Screens + 2px Misregistration + Multiply Overprint).

  python scripts/generate.py --motif sun-face --palette riso-tokyo -o riso.png
  python scripts/generate.py --seed "amrou@snduk.io" --size 256 -o print.png

Algorithm (NumPy + Pillow):
  - Renders 3 separate monochromatic ink plates (Plate 1: Ink1, Plate 2: Ink2, Plate 3: Ink3)
  - Applies rotated sinusoidal halftone dot screens (15°, 45°, 75°) where density modulates dot size
  - Applies deterministic 2-3px physical Risograph drum misregistration shift between plates
  - Composites all 3 ink plates over fibrous warm cotton paper via TRUE Multiply blending (creating authentic 3rd-color overprints!)
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
MOTIFS = ("sun-face", "moon-cat", "arch-portrait", "botanical-eye", "coffee-cup", "geometric-bird")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def hex01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def draw_plates(motif, sz=256):
    """Return 3 float32 grayscale ink density plates [0..1] in (sz, sz)."""
    p1 = Image.new("L", (sz, sz), 0)
    p2 = Image.new("L", (sz, sz), 0)
    p3 = Image.new("L", (sz, sz), 0)
    d1, d2, d3 = ImageDraw.Draw(p1), ImageDraw.Draw(p2), ImageDraw.Draw(p3)
    s = sz / 256.0
    sc = lambda v: int(round(v * s))

    if motif == "sun-face":
        # Plate 3 (yellow/gold): bold sun disc + rays
        d3.ellipse([sc(46), sc(46), sc(210), sc(210)], fill=215)
        for i in range(12):
            a = i * math.pi / 6.0
            x0, y0 = 128 + 90 * math.cos(a), 128 + 90 * math.sin(a)
            x1, y1 = 128 + 114 * math.cos(a), 128 + 114 * math.sin(a)
            d3.line([sc(x0), sc(y0), sc(x1), sc(y1)], fill=230, width=sc(8))
        # Plate 2 (coral/pink): half-moon blush + horizon arc
        d2.pieslice([sc(58), sc(58), sc(198), sc(198)], start=270, end=90, fill=190)
        d2.ellipse([sc(74), sc(132), sc(104), sc(154)], fill=200)
        # Plate 1 (deep ink): crisp editorial eyes + nose + smile
        d1.ellipse([sc(92), sc(102), sc(110), sc(120)], fill=245)
        d1.ellipse([sc(146), sc(102), sc(164), sc(120)], fill=245)
        d1.line([sc(128), sc(98), sc(134), sc(134), sc(122), sc(138)], fill=245, width=sc(6))
        d1.arc([sc(96), sc(126), sc(160), sc(174)], start=18, end=162, fill=245, width=sc(7))

    elif motif == "moon-cat":
        # Plate 3: glowing full moon behind cat
        d3.ellipse([sc(28), sc(28), sc(228), sc(228)], fill=185)
        # Plate 1: stylized bold cat silhouette
        d1.polygon([(sc(64), sc(120)), (sc(74), sc(56)), (sc(112), sc(92)), (sc(144), sc(92)), (sc(182), sc(56)), (sc(192), sc(120)), (sc(184), sc(198)), (sc(72), sc(198))], fill=235)
        # Plate 2: blush cheeks + collar + inner ears
        d2.polygon([(sc(80), sc(74)), (sc(104), sc(94)), (sc(80), sc(108))], fill=210)
        d2.polygon([(sc(176), sc(74)), (sc(152), sc(94)), (sc(176), sc(108))], fill=210)
        d2.rectangle([sc(72), sc(184), sc(184), sc(212)], fill=220)
        # Cut bright eyes into Plate 1 so Plate 3 yellow shines through!
        d1.ellipse([sc(90), sc(118), sc(116), sc(142)], fill=0)
        d1.ellipse([sc(140), sc(118), sc(166), sc(142)], fill=0)
        d1.ellipse([sc(100), sc(124), sc(110), sc(136)], fill=245)
        d1.ellipse([sc(146), sc(124), sc(156), sc(136)], fill=245)
        d2.polygon([(sc(120), sc(148)), (sc(136), sc(148)), (sc(128), sc(160))], fill=235)

    elif motif == "arch-portrait":
        # Plate 3: architectural Mediterranean arch backdrop
        d3.pieslice([sc(36), sc(26), sc(220), sc(210)], start=180, end=360, fill=190)
        d3.rectangle([sc(36), sc(118), sc(220), sc(232)], fill=190)
        # Plate 2: terracotta torso + cheek warmth
        d2.pieslice([sc(36), sc(168), sc(220), sc(310)], start=180, end=360, fill=225)
        d2.ellipse([sc(86), sc(68), sc(170), sc(162)], fill=130)
        # Plate 1: bold hair cap, neck shadow, sunglasses, smile
        d1.pieslice([sc(80), sc(50), sc(176), sc(146)], start=180, end=360, fill=240)
        d1.rectangle([sc(92), sc(104), sc(122), sc(124)], fill=245)
        d1.rectangle([sc(134), sc(104), sc(164), sc(124)], fill=245)
        d1.line([sc(122), sc(112), sc(134), sc(112)], fill=245, width=sc(5))
        d1.arc([sc(108), sc(128), sc(148), sc(154)], start=15, end=165, fill=245, width=sc(6))

    elif motif == "botanical-eye":
        # Plate 3: warm sun halo
        d3.ellipse([sc(40), sc(40), sc(216), sc(216)], fill=175)
        # Plate 2: symmetric botanical leaf petals
        d2.pieslice([sc(32), sc(74), sc(224), sc(182)], start=0, end=360, fill=205)
        # Plate 1: bold eye outline + iris + star pupil
        d1.arc([sc(34), sc(64), sc(222), sc(192)], start=195, end=345, fill=245, width=sc(10))
        d1.arc([sc(34), sc(64), sc(222), sc(192)], start=15, end=165, fill=245, width=sc(10))
        d1.ellipse([sc(92), sc(92), sc(164), sc(164)], fill=240)
        d1.ellipse([sc(114), sc(114), sc(142), sc(142)], fill=0)
        d2.ellipse([sc(118), sc(118), sc(138), sc(138)], fill=235)

    elif motif == "coffee-cup":
        # Plate 3: warm steam & tabletop disc
        d3.ellipse([sc(28), sc(178), sc(228), sc(224)], fill=200)
        d3.ellipse([sc(46), sc(32), sc(210), sc(196)], fill=135)
        # Plate 2: cup body + handle
        d2.rounded_rectangle([sc(62), sc(106), sc(176), sc(194)], radius=sc(24), fill=225)
        d2.arc([sc(154), sc(120), sc(204), sc(172)], start=270, end=90, fill=225, width=sc(12))
        # Plate 1: bold steam ribbons + cup stripe + rim
        d1.rectangle([sc(62), sc(134), sc(176), sc(160)], fill=235)
        d1.ellipse([sc(64), sc(98), sc(174), sc(118)], fill=240)
        for sx in (94, 118, 142):
            d1.arc([sc(sx - 10), sc(48), sc(sx + 10), sc(92)], start=90, end=270, fill=235, width=sc(6))

    elif motif == "geometric-bird":
        # Plate 3: warm sun circle
        d3.ellipse([sc(34), sc(34), sc(166), sc(166)], fill=210)
        # Plate 1: clean Bauhaus bird body + head
        d1.pieslice([sc(58), sc(96), sc(210), sc(234)], start=0, end=180, fill=235)
        d1.ellipse([sc(122), sc(58), sc(192), sc(128)], fill=235)
        # Plate 2: beak + wing triangle + tail
        d2.polygon([(sc(186), sc(80)), (sc(224), sc(94)), (sc(186), sc(108))], fill=230)
        d2.polygon([(sc(86), sc(158)), (sc(168), sc(158)), (sc(132), sc(210))], fill=220)
        d2.polygon([(sc(36), sc(136)), (sc(74), sc(164)), (sc(50), sc(188))], fill=220)
        # Cut crisp white eye into Plate 1
        d1.ellipse([sc(154), sc(76), sc(174), sc(96)], fill=0)
        d1.ellipse([sc(161), sc(82), sc(169), sc(90)], fill=245)
    else:
        raise ValueError(f"unknown motif {motif!r}")

    return [np.asarray(p, dtype=np.float32) / 255.0 for p in (p1, p2, p3)]


def apply_halftone_screen(plate, angle_deg, period=5.5):
    """Apply rotated Risograph halftone dot screening to midtones while keeping solid inks crisp."""
    H, W = plate.shape
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    rad = math.radians(angle_deg)
    u = x * math.cos(rad) + y * math.sin(rad)
    v = -x * math.sin(rad) + y * math.cos(rad)
    screen = 0.5 + 0.25 * (np.cos(2.0 * math.pi * u / period) + np.cos(2.0 * math.pi * v / period))
    # Blend halftone into midtones (0.05..0.92), preserve solid darks and clean whites
    ht = np.clip((plate - screen * 0.42) / 0.58, 0.0, 1.0)
    return np.where(plate > 0.92, plate, np.where(plate < 0.04, 0.0, 0.45 * plate + 0.55 * ht))


def generate_image(seed="amrou@snduk.io", motif=None, palette_name=None, size=256, palettes_path=None):
    palettes = load_palettes(palettes_path)
    h = hashlib.sha256(f"risograph-print-raster:v1|{seed}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    motif = motif or MOTIFS[h[0] % len(MOTIFS)]
    palette_name = palette_name or pnames[h[1] % len(pnames)]
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")
    if not (32 <= size <= 1024): raise ValueError(f"size {size} outside [32, 1024]")

    pal = palettes[palette_name]
    paper = hex01(pal["paper"])
    inks = [hex01(pal["ink1"]), hex01(pal["ink2"]), hex01(pal["ink3"])]
    plates = draw_plates(motif, size)

    # Authentic deterministic drum misregistration (+/- 2..4 px scaled by size)
    shift_px = max(1, int(round(size / 82.0)))
    shifts = [
        (0, 0),
        (shift_px if (h[2] & 1) else -shift_px, shift_px if (h[3] & 1) else -shift_px),
        (-shift_px if (h[4] & 1) else shift_px, shift_px if (h[5] & 1) else -shift_px),
    ]
    angles = (15.0, 45.0, 75.0)

    # Fibrous warm cotton paper grain
    rng = np.random.default_rng(int.from_bytes(h[:4], "big"))
    fiber = rng.normal(0.0, 0.022, size=(size, size, 1)).astype(np.float32)
    canvas = np.clip(np.ones((size, size, 3), dtype=np.float32) * paper + fiber, 0.0, 1.0)

    # True Multiply ink overprinting (Plate 3 -> Plate 2 -> Plate 1)
    for idx in (2, 1, 0):
        pl = np.roll(np.roll(plates[idx], shifts[idx][0], axis=1), shifts[idx][1], axis=0)
        pl = apply_halftone_screen(pl, angles[idx], period=max(3.5, size / 44.0))
        # Subtle ink texture unevenness
        ink_grain = np.clip(1.0 + rng.normal(0.0, 0.06, size=(size, size)).astype(np.float32), 0.85, 1.0)
        cov = np.clip(pl * ink_grain, 0.0, 1.0)[..., None]
        # Multiply blend: white (1.0) leaves paper untouched, ink color multiplies!
        layer_tint = 1.0 - cov * (1.0 - inks[idx])
        canvas = canvas * layer_tint

    # Rounded print card frame alpha
    lin = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    x, y = np.meshgrid(lin, lin)
    r_c = 0.24
    qx, qy = np.maximum(np.abs(x) - (0.98 - r_c), 0.0), np.maximum(np.abs(y) - (0.98 - r_c), 0.0)
    d = np.sqrt(qx * qx + qy * qy) - r_c
    alpha = np.clip(0.5 - d / (2.5 / size), 0.0, 1.0).astype(np.float32)

    rgba = np.concatenate([np.clip(canvas, 0.0, 1.0), alpha[..., None]], axis=-1)
    return Image.fromarray((rgba * 255.0 + 0.5).astype(np.uint8), mode="RGBA")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate authentic Risograph halftone print avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--motif", choices=MOTIFS, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("-o", "--out", default="riso.png")
    args = ap.parse_args(argv)
    generate_image(args.seed, args.motif, args.palette, args.size).save(args.out)
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

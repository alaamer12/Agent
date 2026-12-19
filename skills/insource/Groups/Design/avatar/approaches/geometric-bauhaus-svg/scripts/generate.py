#!/usr/bin/env python3
"""Generate deterministic geometric/Bauhaus SVG avatars from any seed string.

  python scripts/generate.py --seed "amrou@snduk.io" -o out.svg
  python scripts/generate.py --seed "محمد فتحي" --style beam --palette editorial-forest -o out.svg
  python scripts/generate.py --batch "Amr,Nour,محمد فتحي,山田太郎" --gallery gallery.html

Pure Python standard library. Zero fonts, zero external APIs, 100% deterministic SHA-256 bit-stream.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
STYLES = ("beam", "bauhaus", "marble-rings", "pixel-mosaic", "sunset-band")
FRAMES = ("circle", "squircle", "rounded", "square")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rel_luminance(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(c1, c2):
    l1, l2 = rel_luminance(c1), rel_luminance(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def pick_best_ink(bg_hex, candidates=("#111827", "#FFFFFF")):
    return max(candidates, key=lambda c: contrast_ratio(bg_hex, c))


class BitStream:
    """Deterministic integer/unit consumer backed by SHA-256 expansion."""
    def __init__(self, seed: str, salt: str = "geometric-bauhaus-svg:v1"):
        self._seed = f"{salt}|{seed}".encode("utf-8")
        self._buf = b""
        self._counter = 0
        self._pos = 0

    def _ensure(self, n):
        while len(self._buf) - self._pos < n:
            self._buf += hashlib.sha256(self._seed + self._counter.to_bytes(4, "big")).digest()
            self._counter += 1

    def u16(self):
        self._ensure(2)
        val = int.from_bytes(self._buf[self._pos:self._pos + 2], "big")
        self._pos += 2
        return val

    def pick(self, seq):
        return seq[self.u16() % len(seq)]

    def unit(self, lo=0.0, hi=1.0):
        return lo + (self.u16() / 65535.0) * (hi - lo)

    def boolean(self):
        return (self.u16() & 1) == 1


def frame_clip_elem(frame, size=120):
    if frame == "circle":
        return f'<circle cx="{size/2:.1f}" cy="{size/2:.1f}" r="{size/2:.1f}"/>'
    if frame == "squircle":
        r = size * 0.28
        return f'<rect x="0" y="0" width="{size}" height="{size}" rx="{r:.1f}" ry="{r:.1f}"/>'
    if frame == "rounded":
        r = size * 0.16
        return f'<rect x="0" y="0" width="{size}" height="{size}" rx="{r:.1f}" ry="{r:.1f}"/>'
    return f'<rect x="0" y="0" width="{size}" height="{size}"/>'


def _render_beam(bs, colors):
    bg = bs.pick(colors)
    others = sorted([c for c in colors if c != bg], key=lambda c: contrast_ratio(bg, c), reverse=True)
    face_c = bs.pick(others[:2])
    ink = pick_best_ink(face_c, ("#111827", "#FFFFFF"))
    accent = [c for c in colors if c not in (bg, face_c)][0]

    # Subtle bounded offset + rotation; face features live inside the SAME transformed group so they NEVER drift off the slab!
    tx = round(bs.unit(-7, 7), 1)
    ty = round(bs.unit(-6, 6), 1)
    rot = round(bs.unit(-12, 12), 1)
    face_rx = 44 if bs.boolean() else 18
    eye_spread = round(bs.unit(13.5, 17.5), 1)
    eye_r = round(bs.unit(3.8, 4.8), 1)
    eye_y = round(bs.unit(48, 53), 1)
    mouth_y = round(eye_y + bs.unit(16, 20), 1)
    mouth_open = bs.boolean()
    wink = (bs.u16() % 5 == 0)

    left_eye = f'<circle cx="{60-eye_spread:.1f}" cy="{eye_y:.1f}" r="{eye_r}" fill="{ink}"/>'
    if wink:
        right_eye = (f'<path d="M {60+eye_spread-4.5:.1f} {eye_y:.1f} Q {60+eye_spread:.1f} {eye_y-4.5:.1f} '
                     f'{60+eye_spread+4.5:.1f} {eye_y:.1f}" fill="none" stroke="{ink}" stroke-width="3.6" stroke-linecap="round"/>')
    else:
        right_eye = f'<circle cx="{60+eye_spread:.1f}" cy="{eye_y:.1f}" r="{eye_r}" fill="{ink}"/>'

    if mouth_open:
        mouth = f'<path d="M {60-11:.1f} {mouth_y:.1f} a 11 9.5 0 0 0 22 0 Z" fill="{ink}"/>'
    else:
        ctrl_y = round(mouth_y + bs.unit(8.5, 13.5), 1)
        mouth = (f'<path d="M {60-10.5:.1f} {mouth_y:.1f} Q 60 {ctrl_y:.1f} '
                 f'{60+10.5:.1f} {mouth_y:.1f}" fill="none" stroke="{ink}" '
                 f'stroke-width="4.2" stroke-linecap="round"/>')

    return [
        f'<rect width="120" height="120" fill="{bg}"/>',
        f'<circle cx="{round(bs.unit(18, 102), 1)}" cy="{round(bs.unit(18, 102), 1)}" r="30" fill="{accent}" opacity="0.25"/>',
        f'<g transform="translate({tx} {ty}) rotate({rot} 60 60)">',
        f'  <rect x="16" y="16" width="88" height="88" rx="{face_rx}" fill="{face_c}"/>',
        f'  {left_eye}',
        f'  {right_eye}',
        f'  {mouth}',
        f'</g>',
    ]


def _render_bauhaus(bs, colors):
    bg = bs.pick(colors)
    rem = sorted([c for c in colors if c != bg], key=lambda c: contrast_ratio(bg, c), reverse=True)
    c1, c2, c3 = rem[0], rem[1], rem[2]
    rect_x = round(bs.unit(8, 34), 1)
    rect_y = round(bs.unit(12, 42), 1)
    rect_rot = round(bs.unit(-38, 38), 1)
    circ_x = round(bs.unit(32, 88), 1)
    circ_y = round(bs.unit(34, 86), 1)
    circ_r = round(bs.unit(22, 34), 1)
    line_rot = round(bs.unit(-55, 55), 1)
    dot_x = round(120 - circ_x, 1)
    dot_y = round(120 - circ_y, 1)
    return [
        f'<rect width="120" height="120" fill="{bg}"/>',
        f'<rect x="{rect_x}" y="{rect_y}" width="84" height="42" rx="4" fill="{c1}" transform="rotate({rect_rot} 60 60)"/>',
        f'<circle cx="{circ_x}" cy="{circ_y}" r="{circ_r}" fill="{c2}"/>',
        f'<line x1="16" y1="60" x2="104" y2="60" stroke="{c3}" stroke-width="6.5" stroke-linecap="round" transform="rotate({line_rot} 60 60)"/>',
        f'<circle cx="{dot_x}" cy="{dot_y}" r="8" fill="{c3}"/>',
    ]


def _render_marble_rings(bs, colors):
    bg = bs.pick(colors)
    rem = sorted([c for c in colors if c != bg], key=lambda c: contrast_ratio(bg, c), reverse=True)
    c1, c2, c3 = rem[0], rem[1], rem[2]
    ox1, oy1 = round(bs.unit(-10, 10), 1), round(bs.unit(-10, 10), 1)
    ox2, oy2 = round(bs.unit(-8, 8), 1), round(bs.unit(-8, 8), 1)
    rot = round(bs.unit(0, 360), 1)
    return [
        f'<rect width="120" height="120" fill="{bg}"/>',
        f'<circle cx="{60+ox1:.1f}" cy="{60+oy1:.1f}" r="45" fill="{c1}"/>',
        f'<circle cx="{60-ox2:.1f}" cy="{60-oy2:.1f}" r="30" fill="{c2}"/>',
        f'<path d="M 60 18 A 42 42 0 0 1 102 60" fill="none" stroke="{c3}" stroke-width="8.5" stroke-linecap="round" transform="rotate({rot} 60 60)"/>',
        f'<circle cx="{60+ox2*0.45:.1f}" cy="{60+oy2*0.45:.1f}" r="12" fill="{c3}"/>',
    ]


def _render_pixel_mosaic(bs, colors):
    bg = bs.pick(colors)
    fg_pool = sorted([c for c in colors if c != bg], key=lambda c: contrast_ratio(bg, c), reverse=True)
    elems = [f'<rect width="120" height="120" fill="{bg}"/>']
    cell = 30
    for row in range(4):
        for col in range(2):
            c = bs.pick(fg_pool[:3])
            kind = bs.u16() % 4
            for mc in (col, 3 - col):
                x, y = mc * cell, row * cell
                if kind == 0:
                    elems.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{c}"/>')
                elif kind == 1:
                    elems.append(f'<circle cx="{x+cell/2:.1f}" cy="{y+cell/2:.1f}" r="{cell*0.40:.1f}" fill="{c}"/>')
                elif kind == 2:
                    if mc == col:
                        elems.append(f'<polygon points="{x},{y} {x+cell},{y} {x},{y+cell}" fill="{c}"/>')
                    else:
                        elems.append(f'<polygon points="{x},{y} {x+cell},{y} {x+cell},{y+cell}" fill="{c}"/>')
                else:
                    elems.append(f'<rect x="{x+5}" y="{y+5}" width="{cell-10}" height="{cell-10}" rx="5" fill="{c}"/>')
    return elems


def _render_sunset_band(bs, colors):
    ordered = sorted(colors, key=rel_luminance)
    if bs.boolean():
        ordered = list(reversed(ordered))
    sun_c = max(colors, key=lambda c: contrast_ratio(ordered[0], c))
    sun_x = round(bs.unit(38, 82), 1)
    sun_y = round(bs.unit(34, 48), 1)
    sun_r = round(bs.unit(15, 21), 1)
    return [
        f'<rect x="0" y="0" width="120" height="62" fill="{ordered[0]}"/>',
        f'<circle cx="{sun_x}" cy="{sun_y}" r="{sun_r}" fill="{sun_c}"/>',
        f'<rect x="0" y="60" width="120" height="20" fill="{ordered[1]}"/>',
        f'<rect x="{sun_x-14:.1f}" y="67" width="28" height="4" rx="2" fill="{sun_c}" opacity="0.65"/>',
        f'<rect x="0" y="79" width="120" height="21" fill="{ordered[2]}"/>',
        f'<rect x="0" y="99" width="120" height="21" fill="{ordered[3]}"/>',
    ]


RENDERERS = {
    "beam": _render_beam,
    "bauhaus": _render_bauhaus,
    "marble-rings": _render_marble_rings,
    "pixel-mosaic": _render_pixel_mosaic,
    "sunset-band": _render_sunset_band,
}


def generate_svg(seed: str, style: str = "beam", palette_name: str = "editorial-forest",
                 frame: str = "circle", size: int = 120, palettes_path=None):
    palettes = load_palettes(palettes_path)
    if style not in RENDERERS:
        raise ValueError(f"unknown style {style!r}; valid: {STYLES}")
    if frame not in FRAMES:
        raise ValueError(f"unknown frame {frame!r}; valid: {FRAMES}")
    if palette_name not in palettes:
        raise ValueError(f"unknown palette {palette_name!r}; valid: {sorted(palettes)}")
    colors = palettes[palette_name]["colors"]
    if len(colors) < 4:
        raise ValueError(f"palette {palette_name!r} needs >= 4 colors, got {len(colors)}")

    bs = BitStream(seed, salt=f"geometric-bauhaus-svg:v1:{style}:{palette_name}")
    clip_id = "clip-" + hashlib.sha256(f"{seed}|{style}|{frame}".encode("utf-8")).hexdigest()[:8]
    body = "\n    ".join(RENDERERS[style](bs, colors))
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 120 120" data-approach="geometric-bauhaus-svg" '
        f'data-style="{style}" data-palette="{palette_name}" data-frame="{frame}">\n'
        f'  <defs>\n'
        f'    <clipPath id="{clip_id}">{frame_clip_elem(frame, 120)}</clipPath>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n'
        f'    {body}\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def build_gallery_html(entries):
    cards = "".join(
        f'<div class="card"><div class="stage">{e["svg"]}</div>'
        f'<div class="meta"><b>{e["seed"] or "(empty)"}</b>'
        f'<span>{e["style"]} &middot; {e["palette"]} &middot; {e["frame"]}</span></div></div>'
        for e in entries
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>geometric-bauhaus-svg gallery</title>
<style>
body {{ margin:0; font-family:system-ui,sans-serif; background:#f8fafc; color:#0f172a; padding:24px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(175px,1fr)); gap:16px; }}
.card {{ background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:14px; text-align:center; }}
.stage {{ display:flex; justify-content:center; align-items:center; margin-bottom:10px; }}
.meta {{ display:flex; flex-direction:column; gap:3px; font-size:12px; }}
.meta span {{ color:#64748b; font-size:11px; }}
</style></head><body><h1>geometric-bauhaus-svg Gallery</h1><div class="grid">{cards}</div></body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate deterministic geometric/Bauhaus SVG avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--style", default="beam", choices=STYLES)
    ap.add_argument("--palette", default="editorial-forest")
    ap.add_argument("--frame", default="circle", choices=FRAMES)
    ap.add_argument("--size", type=int, default=120)
    ap.add_argument("--palettes-file", default=None)
    ap.add_argument("--batch", help="Comma-separated seeds to render into --gallery")
    ap.add_argument("--gallery", help="Write self-contained HTML gallery")
    ap.add_argument("-o", "--out", help="Output SVG file path")
    args = ap.parse_args(argv)

    if args.batch:
        seeds = [s.strip() for s in args.batch.split(",")]
        palettes = sorted(load_palettes(args.palettes_file).keys())
        entries = []
        for idx, s in enumerate(seeds):
            st, pal, fr = STYLES[idx % len(STYLES)], palettes[idx % len(palettes)], FRAMES[idx % len(FRAMES)]
            entries.append({"seed": s, "style": st, "palette": pal, "frame": fr,
                            "svg": generate_svg(s, st, pal, fr, args.size, args.palettes_file)})
        out_p = Path(args.gallery or "gallery.html")
        out_p.write_text(build_gallery_html(entries), encoding="utf-8")
        print(f"wrote {out_p} ({len(entries)} avatars)")
        return 0

    svg = generate_svg(args.seed, args.style, args.palette, args.frame, args.size, args.palettes_file)
    if args.out:
        Path(args.out).write_text(svg, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Multilingual Unicode-safe typographic badge SVG generator (HarfBuzz path-baked OR live text)."""
import argparse, ctypes, ctypes.util, glob, hashlib, html as html_lib, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
FRAMES = ("circle", "squircle", "hex", "shield")
PATTERNS = ("solid", "diagonal-split", "radial-glow", "ring-seal", "dot-grid")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rel_lum(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(c1, c2):
    l1, l2 = rel_lum(c1), rel_lum(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def is_arabic(ch):
    cp = ord(ch)
    return (0x0600 <= cp <= 0x06FF) or (0x0750 <= cp <= 0x077F) or (0x08A0 <= cp <= 0x08FF)


def is_cjk(ch):
    cp = ord(ch)
    return (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF) or (0x3040 <= cp <= 0x30FF) or (0xAC00 <= cp <= 0xD7AF)


def extract_grapheme(name: str):
    raw = unicodedata.normalize("NFC", (name or "").strip())
    if not raw:
        return ("", "fallback")
    tokens = [t for t in re.split(r"[\s\-_/.,:;!?@#$%^&*()+=\[\]{}|<>~`\"']+", raw) if t]
    alnum_tokens = []
    for t in tokens:
        clusters = []
        for ch in t:
            cat = unicodedata.category(ch)
            if cat.startswith("M") and clusters:
                clusters[-1] += ch
            elif cat[0] in ("L", "N"):
                clusters.append(ch)
        if clusters:
            alnum_tokens.append(clusters)
    if not alnum_tokens:
        return ("", "fallback")
    fc = alnum_tokens[0][0][0]
    if is_arabic(fc):
        return (f"{alnum_tokens[0][0]} {alnum_tokens[-1][0]}", "arabic") if len(alnum_tokens) >= 2 else (alnum_tokens[0][0], "arabic")
    if is_cjk(fc):
        return ("".join(c for tok in alnum_tokens for c in tok)[:2], "cjk")
    g = (alnum_tokens[0][0] + alnum_tokens[-1][0]).upper() if len(alnum_tokens) >= 2 else "".join(alnum_tokens[0][:2]).upper()
    return (g, "latin")


def pick_deterministic(name: str, palettes: dict):
    h = hashlib.sha256(f"typographic-badge-svg:v1|{name}".encode("utf-8")).digest()
    pnames = sorted(palettes.keys())
    return (pnames[h[0] % len(pnames)], FRAMES[h[1] % len(FRAMES)], PATTERNS[h[2] % len(PATTERNS)])


def _find_font_for_script(script):
    cands = {
        "latin": ["NotoSansDisplay-ExtraBold.ttf", "NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
        "arabic": ["NotoKufiArabic-Bold.ttf", "NotoSansArabic-Bold.ttf", "NotoNaskhArabic-Bold.ttf"],
        "cjk": ["NotoSansCJK-Bold.ttc", "NotoSansSC-Bold.otf", "NotoSerifCJK-Bold.ttc", "DroidSansFallbackFull.ttf"],
    }.get(script, ["NotoSans-Bold.ttf"])
    for fn in cands:
        hits = glob.glob(f"/usr/share/fonts/**/{fn}", recursive=True)
        if hits:
            return hits[0]
    return None


def bake_glyph_path(text: str, script: str, cx=60.0, cy=60.0, max_w=68.0, target_h=40.0):
    font_path = _find_font_for_script(script)
    if not font_path:
        return None
    try:
        from fontTools.ttLib import TTFont
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.pens.boundsPen import BoundsPen

        hb = ctypes.CDLL(ctypes.util.find_library("harfbuzz") or "libharfbuzz.so.0")

        class Info(ctypes.Structure):
            _fields_ = [("codepoint", ctypes.c_uint32), ("mask", ctypes.c_uint32), ("cluster", ctypes.c_uint32), ("v1", ctypes.c_uint32), ("v2", ctypes.c_uint32)]

        class Pos(ctypes.Structure):
            _fields_ = [("x_adv", ctypes.c_int32), ("y_adv", ctypes.c_int32), ("x_off", ctypes.c_int32), ("y_off", ctypes.c_int32), ("v", ctypes.c_uint32)]

        hb.hb_blob_create_from_file.restype = ctypes.c_void_p; hb.hb_blob_create_from_file.argtypes = [ctypes.c_char_p]
        hb.hb_face_create.restype = ctypes.c_void_p; hb.hb_face_create.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        hb.hb_font_create.restype = ctypes.c_void_p; hb.hb_font_create.argtypes = [ctypes.c_void_p]
        hb.hb_font_set_scale.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        hb.hb_buffer_create.restype = ctypes.c_void_p
        hb.hb_buffer_add_utf8.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_uint, ctypes.c_int]
        hb.hb_buffer_set_direction.argtypes = [ctypes.c_void_p, ctypes.c_int]
        hb.hb_buffer_set_script.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        hb.hb_buffer_set_language.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        hb.hb_script_from_string.restype = ctypes.c_uint32; hb.hb_script_from_string.argtypes = [ctypes.c_char_p, ctypes.c_int]
        hb.hb_language_from_string.restype = ctypes.c_void_p; hb.hb_language_from_string.argtypes = [ctypes.c_char_p, ctypes.c_int]
        hb.hb_shape.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
        hb.hb_buffer_get_glyph_infos.restype = ctypes.POINTER(Info); hb.hb_buffer_get_glyph_infos.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
        hb.hb_buffer_get_glyph_positions.restype = ctypes.POINTER(Pos); hb.hb_buffer_get_glyph_positions.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
        hb.hb_buffer_destroy.argtypes = [ctypes.c_void_p]; hb.hb_font_destroy.argtypes = [ctypes.c_void_p]
        hb.hb_face_destroy.argtypes = [ctypes.c_void_p]; hb.hb_blob_destroy.argtypes = [ctypes.c_void_p]

        tt = TTFont(font_path, fontNumber=0)
        upem = tt["head"].unitsPerEm
        gorder, gset = tt.getGlyphOrder(), tt.getGlyphSet()
        blob = hb.hb_blob_create_from_file(font_path.encode("utf-8"))
        face = hb.hb_face_create(blob, 0)
        hbf = hb.hb_font_create(face); hb.hb_font_set_scale(hbf, upem, upem)
        buf = hb.hb_buffer_create()
        tb = text.encode("utf-8"); hb.hb_buffer_add_utf8(buf, tb, len(tb), 0, len(tb))
        rtl = (script == "arabic")
        hb.hb_buffer_set_direction(buf, 5 if rtl else 4)
        hb.hb_buffer_set_script(buf, hb.hb_script_from_string(b"Arab" if rtl else (b"Hani" if script == "cjk" else b"Latn"), 4))
        hb.hb_buffer_set_language(buf, hb.hb_language_from_string(b"ar" if rtl else (b"zh" if script == "cjk" else b"en"), 2))
        hb.hb_shape(hbf, buf, None, 0)
        cnt = ctypes.c_uint(0)
        infos = hb.hb_buffer_get_glyph_infos(buf, ctypes.byref(cnt))
        poss = hb.hb_buffer_get_glyph_positions(buf, ctypes.byref(cnt))
        n = cnt.value
        if n == 0 or any(infos[i].codepoint == 0 for i in range(n)):
            hb.hb_buffer_destroy(buf); hb.hb_font_destroy(hbf); hb.hb_face_destroy(face); hb.hb_blob_destroy(blob); tt.close()
            return None
        bpen = BoundsPen(gset); px = py = 0.0; ops = []
        for i in range(n):
            gn = gorder[infos[i].codepoint]
            tx, ty = px + poss[i].x_off, py - poss[i].y_off
            ops.append((gn, tx, ty))
            gset[gn].draw(TransformPen(bpen, (1.0, 0, 0, -1.0, tx, ty)))
            px += poss[i].x_adv; py -= poss[i].y_adv
        hb.hb_buffer_destroy(buf); hb.hb_font_destroy(hbf); hb.hb_face_destroy(face); hb.hb_blob_destroy(blob)
        if not bpen.bounds:
            tt.close(); return None
        rx0, ry0, rx1, ry1 = bpen.bounds
        rw, rh = max(rx1 - rx0, 1e-6), max(ry1 - ry0, 1e-6)
        s = min(target_h / rh, max_w / rw)
        dx, dy = cx - (rx0 + rx1) * 0.5 * s, cy - (ry0 + ry1) * 0.5 * s
        pen = SVGPathPen(gset)
        for gn, tx, ty in ops:
            gset[gn].draw(TransformPen(pen, (s, 0, 0, -s, tx * s + dx, ty * s + dy)))
        tt.close()
        return re.sub(r"-?\d+\.\d+", lambda m: f"{float(m.group(0)):.2f}".rstrip("0").rstrip("."), pen.getCommands())
    except Exception:
        return None


def frame_shape(frame):
    if frame == "circle":   return '<circle cx="60" cy="60" r="58"/>'
    if frame == "squircle": return '<rect x="2" y="2" width="116" height="116" rx="30" ry="30"/>'
    if frame == "hex":      return '<polygon points="60,3 110,31.5 110,88.5 60,117 10,88.5 10,31.5"/>'
    if frame == "shield":   return '<path d="M 14 14 L 106 14 L 106 64 C 106 92, 82 108, 60 116 C 38 108, 14 92, 14 64 Z"/>'
    raise ValueError(f"unknown frame {frame!r}")


def seal_outline(frame, accent):
    if frame == "circle":
        return f'<circle cx="60" cy="60" r="48" fill="none" stroke="{accent}" stroke-width="2.6" opacity="0.78"/>'
    if frame == "squircle":
        return f'<rect x="11" y="11" width="98" height="98" rx="23" ry="23" fill="none" stroke="{accent}" stroke-width="2.6" opacity="0.78"/>'
    if frame == "hex":
        return f'<polygon points="60,12 102,36 102,84 60,108 18,84 18,36" fill="none" stroke="{accent}" stroke-width="2.6" stroke-linejoin="round" opacity="0.78"/>'
    return f'<path d="M 22 22 L 98 22 L 98 62 C 98 85, 78 99, 60 106 C 42 99, 22 85, 22 62 Z" fill="none" stroke="{accent}" stroke-width="2.6" stroke-linejoin="round" opacity="0.78"/>'


def pattern_layer(pattern, pal, frame="circle"):
    bg, bg2, accent = pal["bg"], pal["bg2"], pal["accent"]
    if pattern == "solid":
        return f'<rect width="120" height="120" fill="{bg}"/>'
    if pattern == "diagonal-split":
        return f'<rect width="120" height="120" fill="{bg}"/><polygon points="0,120 120,0 120,120" fill="{bg2}"/>'
    if pattern == "radial-glow":
        return f'<rect width="120" height="120" fill="{bg}"/><circle cx="96" cy="24" r="56" fill="{bg2}" opacity="0.85"/><circle cx="24" cy="96" r="36" fill="{accent}" opacity="0.18"/>'
    if pattern == "ring-seal":
        return f'<rect width="120" height="120" fill="{bg}"/>' + seal_outline(frame, accent)
    if pattern == "dot-grid":
        dots = "".join(f'<circle cx="{x}" cy="{y}" r="2.1" fill="{accent}" opacity="0.22"/>' for x in range(16, 112, 22) for y in range(16, 112, 22))
        return f'<rect width="120" height="120" fill="{bg}"/>{dots}'
    raise ValueError(f"unknown pattern {pattern!r}")


def fallback_monogram_path(ink, accent):
    return (
        f'<polygon points="60,28 84,60 60,92 36,60" fill="none" stroke="{ink}" stroke-width="6" stroke-linejoin="round"/>'
        f'<circle cx="60" cy="60" r="10" fill="{accent}"/>'
    )


def generate_badge_svg(name: str, frame: str = None, pattern: str = None, palette_name: str = None,
                       bake_paths: bool = True, size: int = 120, palettes_path=None):
    palettes = load_palettes(palettes_path)
    d_pal, d_frame, d_pat = pick_deterministic(name or "", palettes)
    palette_name, frame, pattern = palette_name or d_pal, frame or d_frame, pattern or d_pat
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")
    if frame not in FRAMES: raise ValueError(f"unknown frame {frame!r}")
    if pattern not in PATTERNS: raise ValueError(f"unknown pattern {pattern!r}")

    pal = palettes[palette_name]
    glyph, script = extract_grapheme(name)
    clip_id = "tb-" + hashlib.sha256(f"{name}|{frame}|{pattern}|{palette_name}".encode("utf-8")).hexdigest()[:8]
    cy = 58.0 if frame == "shield" else 60.0
    baked_used = False
    if script == "fallback":
        fg_svg = fallback_monogram_path(pal["ink"], pal["accent"]); baked_used = True
    else:
        d_str = bake_glyph_path(glyph, script, cx=60.0, cy=cy, max_w=66.0, target_h=38.0) if bake_paths else None
        if d_str:
            fg_svg = f'<path d="{d_str}" fill="{pal["ink"]}"/>'; baked_used = True
        else:
            esc = html_lib.escape(glyph)
            fsize = 40 if len(glyph) <= 2 else 34
            fg_svg = (f'<text x="60" y="{cy + fsize*0.35:.1f}" text-anchor="middle" '
                      f'font-family="system-ui, -apple-system, Noto Sans, sans-serif" font-weight="800" '
                      f'font-size="{fsize}" fill="{pal["ink"]}">{esc}</text>')

    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 120 120" '
        f'data-approach="typographic-badge-svg" data-script="{script}" data-glyph="{html_lib.escape(glyph)}" '
        f'data-baked="{str(baked_used).lower()}" data-frame="{frame}" data-pattern="{pattern}" data-palette="{palette_name}">\n'
        f'  <defs>\n    <clipPath id="{clip_id}">{frame_shape(frame)}</clipPath>\n  </defs>\n'
        f'  <g clip-path="url(#{clip_id})">\n    {pattern_layer(pattern, pal, frame)}\n    {fg_svg}\n  </g>\n'
        f'</svg>\n'
    )


def build_gallery_html(entries):
    cards = "".join(f'<div class="c"><div class="s">{e["svg"]}</div><b>{html_lib.escape(e["name"] or "(empty)")}</b><small>{e["script"]} &middot; baked={e["baked"]}</small></div>' for e in entries)
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Typographic Badge Gallery</title><style>body{{margin:0;font-family:system-ui,sans-serif;background:#f8fafc;padding:24px}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px}}.c{{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:12px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:6px}}small{{color:#64748b;font-size:11px}}</style></head><body><h1>typographic-badge-svg Gallery</h1><div class="g">{cards}</div></body></html>'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="Mohamed Amrou")
    ap.add_argument("--frame", choices=FRAMES, default=None)
    ap.add_argument("--pattern", choices=PATTERNS, default=None)
    ap.add_argument("--palette", default=None)
    ap.add_argument("--live-text", action="store_true")
    ap.add_argument("--size", type=int, default=120)
    ap.add_argument("--batch"); ap.add_argument("--gallery", default="badges.html"); ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    if args.batch:
        entries = []
        for nm in args.batch.split(","):
            svg = generate_badge_svg(nm, args.frame, args.pattern, args.palette, not args.live_text, args.size)
            _, sc = extract_grapheme(nm)
            entries.append({"name": nm, "script": sc, "baked": 'data-baked="true"' in svg, "svg": svg})
        Path(args.gallery).write_text(build_gallery_html(entries), encoding="utf-8")
        print(f"wrote {args.gallery} ({len(entries)} badges)"); return 0
    svg = generate_badge_svg(args.name, args.frame, args.pattern, args.palette, not args.live_text, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

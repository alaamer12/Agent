#!/usr/bin/env python3
"""Verify mesh-aura-raster: determinism, color richness (anti-mud), palette bounds, edge seeds, contact sheet."""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from generate import FRAMES, STYLES, generate_image, hex_to_rgb01, load_palettes  # noqa: E402

EDGE_SEEDS = ["", "A", "amrou@snduk.io", "محمد فتحي", "山田太郎", "🚀🔥"]


def check_palette_richness(stops):
    rgbs = np.stack([hex_to_rgb01(c) for c in stops], axis=0)
    # Luminance dynamic range check so gradients are never flat grey mud
    lums = 0.2126 * rgbs[:, 0] + 0.7152 * rgbs[:, 1] + 0.0722 * rgbs[:, 2]
    return float(lums.max() - lums.min())


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: parse error ({e})"], "checked": 0, "pass": False}

    if not palettes:
        errors.append("palettes: empty registry")
    for pname, spec in palettes.items():
        stops = spec.get("stops", [])
        if len(stops) < 4:
            errors.append(f"palette/{pname}: needs >= 4 stops, got {len(stops)}"); continue
        dr = check_palette_richness(stops)
        if dr < 0.35:
            errors.append(f"palette/{pname}: flat luminance range {dr:.2f} (< 0.35)")

    checked, tiles = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for si, style in enumerate(STYLES):
            for ei, seed in enumerate(EDGE_SEEDS):
                pal = pnames[(si + ei) % len(pnames)]
                fr = FRAMES[(si + ei) % len(FRAMES)]
                im1 = generate_image(seed, style, pal, fr, size=160, palettes_path=palettes_path)
                im2 = generate_image(seed, style, pal, fr, size=160, palettes_path=palettes_path)
                if hashlib.sha256(im1.tobytes()).hexdigest() != hashlib.sha256(im2.tobytes()).hexdigest():
                    errors.append(f"{style}/{seed[:10]}: non-deterministic raster output")
                arr = np.asarray(im1)
                opaque = arr[arr[:, :, 3] > 220][:, :3]
                if len(opaque) < 100 or float(opaque.std()) < 16.0:
                    errors.append(f"{style}/{pal}: collapsed/flat render (std={float(opaque.std()):.1f})")
                checked += 1
                if ei < 4:
                    tiles.append((f"{style} | {pal}", f"{seed[:12] or '(empty)'} · {fr}", im1))

    if out_dir and make_sheet and not errors:
        import base64, io, weasyprint, pypdfium2 as pdfium
        od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
        cards = []
        for lbl, sub, im in tiles:
            buf = io.BytesIO(); im.save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            cards.append(f'<div class="c"><img src="data:image/png;base64,{b64}"/><div class="t">{lbl}</div><div class="s">{sub}</div></div>')
        rows = ["<tr>" + "".join(f"<td>{c}</td>" for c in cards[r:r+4]) + "</tr>" for r in range(0, len(cards), 4)]
        html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
        @page {{ size: 960px 960px; margin: 22px; }}
        body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
        h2 {{ margin:0 0 12px; font-size:15px; color:#0f172a; }}
        table {{ border-collapse:separate; border-spacing:14px; margin:-14px; }}
        td {{ padding:0; vertical-align:top; }}
        .c {{ width:210px; background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:12px; text-align:center; box-sizing:border-box; }}
        .c img {{ width:146px; height:146px; display:block; margin:0 auto; }}
        .t {{ font-size:11px; font-weight:700; color:#0f172a; margin-top:8px; }}
        .s {{ font-size:10px; color:#64748b; margin-top:2px; }}
        </style></head><body><h2>mesh-aura-raster — 4 Styles x 6 Palettes x 4 Frames (NumPy Vectorized)</h2>
        <table>{''.join(rows)}</table></body></html>"""
        pdf = od / "_s.pdf"; weasyprint.HTML(string=html).write_pdf(str(pdf))
        doc = pdfium.PdfDocument(str(pdf)); doc[0].render(scale=1.5).to_pil().save(od / "sample-sheet.png"); doc.close(); pdf.unlink(missing_ok=True)

    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} auras | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

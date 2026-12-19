#!/usr/bin/env python3
"""Verify risograph-print-raster: determinism, overprint dynamic range, palette integrity, contact sheet."""
import argparse, base64, hashlib, io, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from generate import MOTIFS, generate_image, load_palettes  # noqa: E402


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: parse error ({e})"], "checked": 0, "pass": False}
    for pname, pal in palettes.items():
        if not all(k in pal for k in ("paper", "ink1", "ink2", "ink3")):
            errors.append(f"palette/{pname}: missing required keys")

    checked, items = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for idx, motif in enumerate(MOTIFS):
            pal = pnames[idx % len(pnames)]
            im1 = generate_image(f"riso-{idx}", motif, pal, size=220, palettes_path=palettes_path)
            im2 = generate_image(f"riso-{idx}", motif, pal, size=220, palettes_path=palettes_path)
            if hashlib.sha256(im1.tobytes()).hexdigest() != hashlib.sha256(im2.tobytes()).hexdigest():
                errors.append(f"{motif}: non-deterministic output")
            arr = np.asarray(im1)
            rgb = arr[arr[:, :, 3] > 220][:, :3]
            if float(rgb.std()) < 22.0:
                errors.append(f"{motif}/{pal}: washed out render (std={float(rgb.std()):.1f})")
            checked += 1
            items.append((motif, pal, im1))

        if out_dir and make_sheet and not errors:
            import weasyprint, pypdfium2 as pdfium
            od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
            cards = []
            for lbl, sub, im in items:
                buf = io.BytesIO(); im.save(buf, format="PNG")
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                cards.append(f'<div class="c"><img src="data:image/png;base64,{b64}"/><div class="t">{lbl}</div><div class="s">{sub}</div></div>')
            rows = ["<tr>" + "".join(f"<td>{c}</td>" for c in cards[r:r+3]) + "</tr>" for r in range(0, len(cards), 3)]
            html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
            @page {{ size: 780px 580px; margin: 22px; }}
            body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
            h2 {{ margin:0 0 12px; font-size:15px; color:#0f172a; }}
            table {{ border-collapse:separate; border-spacing:14px; margin:-14px; }}
            td {{ padding:0; vertical-align:top; }}
            .c {{ width:224px; background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:12px; text-align:center; box-sizing:border-box; }}
            .c img {{ width:168px; height:168px; display:block; margin:0 auto; }}
            .t {{ font-size:11px; font-weight:700; color:#0f172a; margin-top:8px; }}
            .s {{ font-size:10px; color:#64748b; margin-top:2px; }}
            </style></head><body><h2>risograph-print-raster — 3-Plate Halftone + Multiply Overprint</h2>
            <table>{''.join(rows)}</table></body></html>"""
            pdf = od / "_s.pdf"; weasyprint.HTML(string=html).write_pdf(str(pdf))
            doc = pdfium.PdfDocument(str(pdf)); doc[0].render(scale=1.5).to_pil().save(od / "sample-sheet.png"); doc.close(); pdf.unlink(missing_ok=True)
    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} prints | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

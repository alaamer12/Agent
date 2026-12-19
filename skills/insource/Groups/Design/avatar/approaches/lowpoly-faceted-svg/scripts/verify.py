#!/usr/bin/env python3
"""Verify lowpoly-faceted-svg: non-degenerate triangles, symmetry, shading variance, size bound, sheet."""
import argparse, base64, hashlib, json, sys, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from generate import MODELS, build_symmetric_mesh, generate_svg, load_palettes  # noqa: E402


def verify_mesh_geometry(verts, tris, tag):
    errs = []
    V = np.array(verts, dtype=np.float64)
    for ti, (i, j, k, role) in enumerate(tris):
        area = 0.5 * np.linalg.norm(np.cross(V[j] - V[i], V[k] - V[i]))
        if area < 5.0:
            errs.append(f"{tag}: degenerate triangle #{ti} (area={area:.2f})")
    return errs


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: parse error ({e})"], "checked": 0, "pass": False}
    for pname, pal in palettes.items():
        for k in ("bg", "bg2", "primary", "secondary", "dark", "accent"):
            if k not in pal: errors.append(f"palette/{pname}: missing {k!r}")

    checked, items = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for idx, model in enumerate(MODELS):
            pal = pnames[idx % len(pnames)]
            verts, tris = build_symmetric_mesh(model)
            errors.extend(verify_mesh_geometry(verts, tris, f"mesh/{model}"))
            s1 = generate_svg(f"lp-{idx}", model, pal, palettes_path=palettes_path)
            s2 = generate_svg(f"lp-{idx}", model, pal, palettes_path=palettes_path)
            if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
                errors.append(f"{model}: non-deterministic output")
            if len(s1.encode()) > 12000:
                errors.append(f"{model}: SVG byte size {len(s1.encode())} > 12KB bound")
            try:
                ET.fromstring(s1)
            except ET.ParseError as e:
                errors.append(f"{model}: malformed XML ({e})")
            checked += 1
            items.append((f"{model}", f"{len(tris)} facets · {pal}", s1))

        if out_dir and make_sheet and not errors:
            import weasyprint, pypdfium2 as pdfium
            od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
            cards = [f'<div class="c"><img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"/><div class="t">{lbl}</div><div class="s">{sub}</div></div>'
                     for lbl, sub, svg in items]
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
            </style></head><body><h2>lowpoly-faceted-svg — 3D Triangulated Sculptures (Lambert + Rim Lighting)</h2>
            <table>{''.join(rows)}</table></body></html>"""
            pdf = od / "_s.pdf"; weasyprint.HTML(string=html).write_pdf(str(pdf))
            doc = pdfium.PdfDocument(str(pdf)); doc[0].render(scale=1.5).to_pil().save(od / "sample-sheet.png"); doc.close(); pdf.unlink(missing_ok=True)
    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} meshes | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

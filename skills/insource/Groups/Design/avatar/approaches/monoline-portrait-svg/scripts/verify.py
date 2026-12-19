#!/usr/bin/env python3
"""Verify monoline-portrait-svg: WCAG ink/paper contrast, 32px stroke floor, determinism, XML hygiene, sheet."""
import argparse, base64, hashlib, json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate import EXPRESSIONS, FRAMES, GLASSES, HAIRS, generate_svg, load_palettes  # noqa: E402


def rel_lum(h):
    h = h.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def cr(a, b):
    l1, l2 = rel_lum(a), rel_lum(b)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def verify_svg_xml(txt, tag):
    errs = []
    if "<script" in txt.lower() or "<text" in txt.lower():
        errs.append(f"{tag}: forbidden <script> or <text>")
    try:
        root = ET.fromstring(txt)
    except ET.ParseError as e:
        return [f"{tag}: malformed XML ({e})"]
    if root.get("viewBox") != "0 0 240 240":
        errs.append(f"{tag}: unexpected viewBox {root.get('viewBox')!r}")
    for m in re.findall(r'stroke-width="([0-9.]+)"', txt):
        if float(m) < 2.8:
            errs.append(f"{tag}: hairline stroke-width={m} fails 32px floor")
    return errs


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: parse error ({e})"], "checked": 0, "pass": False}

    for pname, pal in palettes.items():
        if not all(k in pal for k in ("paper", "wash1", "wash2", "ink")):
            errors.append(f"palette/{pname}: missing required keys"); continue
        if cr(pal["ink"], pal["paper"]) < 7.0:
            errors.append(f"palette/{pname}: low ink/paper contrast {cr(pal['ink'], pal['paper']):.2f} (< 7.0)")

    checked, items = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for idx, hair in enumerate(HAIRS):
            expr = EXPRESSIONS[idx % len(EXPRESSIONS)]
            gl = GLASSES[idx % len(GLASSES)]
            pal = pnames[idx % len(pnames)]
            fr = FRAMES[idx % len(FRAMES)]
            seed = f"editorial-{idx}-{hair}"
            s1 = generate_svg(seed, hair, expr, gl, pal, fr, palettes_path=palettes_path)
            s2 = generate_svg(seed, hair, expr, gl, pal, fr, palettes_path=palettes_path)
            if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
                errors.append(f"{hair}: non-deterministic output")
            errors.extend(verify_svg_xml(s1, f"monoline/{hair}"))
            checked += 1
            items.append((f"{hair} · {expr}", f"{gl} · {pal}", s1))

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
            </style></head><body><h2>monoline-portrait-svg — Editorial Single-Line Ink + Watercolor Wash</h2>
            <table>{''.join(rows)}</table></body></html>"""
            pdf = od / "_s.pdf"; weasyprint.HTML(string=html).write_pdf(str(pdf))
            doc = pdfium.PdfDocument(str(pdf)); doc[0].render(scale=1.5).to_pil().save(od / "sample-sheet.png"); doc.close(); pdf.unlink(missing_ok=True)

    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} portraits | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

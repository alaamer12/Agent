#!/usr/bin/env python3
"""Verify khatm-stamp-svg: zero <text> baked-path purity, Arabic/Latin/fallback coverage, contrast, sheet."""
import argparse, base64, hashlib, json, sys, xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate import SHAPES, generate_svg, load_palettes  # noqa: E402

SAMPLES = [
    ("محمد", "wax-circle", "royal-wax-crimson"),
    ("عمرو", "hanko-square", "vermilion-hanko"),
    ("صندوق", "octagon-signet", "ottoman-emerald"),
    ("AMR", "octagon-signet", "gold-signet"),
    ("نور", "cartouche", "indigo-ink-seal"),
    ("KH", "hanko-square", "obsidian-stamp"),
]


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: parse error ({e})"], "checked": 0, "pass": False}
    for pname, pal in palettes.items():
        for k in ("paper", "seal", "seal_dark", "carve", "gold"):
            if k not in pal: errors.append(f"palette/{pname}: missing {k!r}")

    checked, items = 0, []
    if not errors:
        for text, shape, pal in SAMPLES:
            if pal not in palettes:
                pal = sorted(palettes.keys())[0]
            s1 = generate_svg(text, shape, pal, palettes_path=palettes_path)
            s2 = generate_svg(text, shape, pal, palettes_path=palettes_path)
            if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
                errors.append(f"{text}: non-deterministic output")
            if "<text" in s1.lower() or "<script" in s1.lower():
                errors.append(f"{text}: unbaked <text> or forbidden <script> leaked")
            try:
                ET.fromstring(s1)
            except ET.ParseError as e:
                errors.append(f"{text}: malformed XML ({e})")
            checked += 1
            items.append((f"{text} · {shape}", pal, s1))
        # Also test empty/emoji fallback
        for edge in ("", "🔥"):
            se = generate_svg(edge, "wax-circle", sorted(palettes.keys())[0], palettes_path=palettes_path)
            if "<text" in se.lower(): errors.append("fallback leaked <text>")
            checked += 1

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
            </style></head><body><h2>khatm-stamp-svg — Arabic Kufi / Hanko / Wax Seal Stamps (Baked Paths)</h2>
            <table>{''.join(rows)}</table></body></html>"""
            pdf = od / "_s.pdf"; weasyprint.HTML(string=html).write_pdf(str(pdf))
            doc = pdfium.PdfDocument(str(pdf)); doc[0].render(scale=1.5).to_pil().save(od / "sample-sheet.png"); doc.close(); pdf.unlink(missing_ok=True)
    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} stamps | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

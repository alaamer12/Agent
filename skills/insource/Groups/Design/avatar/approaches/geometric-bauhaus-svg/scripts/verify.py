#!/usr/bin/env python3
"""Verify geometric-bauhaus-svg palettes, determinism, contrast, XML hygiene, and edge inputs."""
import argparse
import base64
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate import FRAMES, STYLES, contrast_ratio, generate_svg, load_palettes  # noqa: E402

EDGE_SEEDS = ["", "A", "amrou@snduk.io", "محمد فتحي", "山田太郎", "🚀🔥", "x" * 200]


def verify_svg_xml(svg_text, tag):
    errs = []
    if "<text" in svg_text.lower() or "<script" in svg_text.lower():
        errs.append(f"{tag}: forbidden <text> or <script> element found")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        return [f"{tag}: malformed XML ({e})"]
    if root.get("viewBox") != "0 0 120 120":
        errs.append(f"{tag}: unexpected viewBox={root.get('viewBox')!r}")
    if not [el for el in root.iter() if el.tag.endswith("clipPath")]:
        errs.append(f"{tag}: missing <clipPath> boundary mask")
    return errs


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors, warnings = [], []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: failed to parse ({e})"], "warnings": [], "checked": 0, "pass": False}
    if not palettes:
        errors.append("palettes: empty palette registry")

    for pname, spec in palettes.items():
        cols = spec.get("colors", [])
        if len(cols) < 4:
            errors.append(f"palette/{pname}: needs >= 4 colors, has {len(cols)}")
            continue
        max_cr = max(contrast_ratio(a, b) for i, a in enumerate(cols) for b in cols[i + 1:])
        if max_cr < 3.0:
            errors.append(f"palette/{pname}: low max contrast {max_cr:.2f} (< 3.00)")

    checked, sheet_items = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for si, style in enumerate(STYLES):
            for ei, seed in enumerate(EDGE_SEEDS):
                pal = pnames[(si + ei) % len(pnames)]
                frame = FRAMES[(si + ei) % len(FRAMES)]
                s1 = generate_svg(seed, style, pal, frame, 120, palettes_path)
                s2 = generate_svg(seed, style, pal, frame, 120, palettes_path)
                if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
                    errors.append(f"{style}/{seed[:12]}: non-deterministic output")
                errors.extend(verify_svg_xml(s1, f"{style}/{pal}/{frame}"))
                checked += 1
                if ei < 4:
                    sheet_items.append({"label": f"{style} | {pal}", "sub": f"{seed[:14] or '(empty)'} · {frame}", "svg": s1})

    report = {"errors": errors, "warnings": warnings, "checked": checked, "pass": len(errors) == 0}
    if out_dir:
        od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
        (od / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        if make_sheet and sheet_items and not errors:
            import weasyprint, pypdfium2 as pdfium
            cards = []
            for it in sheet_items[:20]:
                b64 = base64.b64encode(it["svg"].encode("utf-8")).decode("ascii")
                cards.append(f'<div class="c"><img src="data:image/svg+xml;base64,{b64}"/><div class="t">{it["label"]}</div><div class="s">{it["sub"]}</div></div>')
            rows_html = []
            for r in range(0, len(cards), 5):
                tds = "".join(f"<td>{c}</td>" for c in cards[r:r+5])
                rows_html.append(f"<tr>{tds}</tr>")
            html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
            @page {{ size: 1180px 880px; margin: 24px; }}
            body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
            h2 {{ margin:0 0 12px; font-size:16px; color:#0f172a; }}
            table {{ border-collapse:separate; border-spacing:12px; margin:-12px; }}
            td {{ padding:0; vertical-align:top; }}
            .c {{ width:196px; background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:12px 10px; text-align:center; box-sizing:border-box; }}
            .c img {{ width:112px; height:112px; display:block; margin:0 auto; }}
            .t {{ font-size:11px; font-weight:700; color:#0f172a; margin-top:8px; }}
            .s {{ font-size:10px; color:#64748b; margin-top:3px; }}
            </style></head><body><h2>geometric-bauhaus-svg — 5 Styles x 6 Palettes x 4 Frames</h2>
            <table>{''.join(rows_html)}</table></body></html>"""
            pdf_p = od / "_sheet.pdf"
            weasyprint.HTML(string=html).write_pdf(str(pdf_p))
            doc = pdfium.PdfDocument(str(pdf_p))
            doc[0].render(scale=1.5).to_pil().save(od / "sample-gallery-sheet.png")
            doc.close(); pdf_p.unlink(missing_ok=True)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} variants | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]:
        print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

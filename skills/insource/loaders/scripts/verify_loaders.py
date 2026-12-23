#!/usr/bin/env python3
"""Verify standalone animated SVG loaders: XML, viewBox, infinite loop, a11y, reduced-motion, size bound, sheet.

  python scripts/verify_loaders.py [--dir loaders/] [--out examples/] [--sheet]
"""
import argparse
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DIR = ROOT / "loaders"
MAX_BYTES = 12288


def verify_one_svg(svg_text: str, tag: str):
    errs = []
    bsize = len(svg_text.encode("utf-8"))
    if bsize > MAX_BYTES:
        errs.append(f"{tag}: file size {bsize} bytes exceeds {MAX_BYTES} byte budget")
    low = svg_text.lower()
    if "<script" in low:
        errs.append(f"{tag}: forbidden <script> tag found (must be zero-JS standalone SVG)")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        return [f"{tag}: malformed XML ({e})"]
    if root.get("viewBox") != "0 0 120 120":
        errs.append(f"{tag}: viewBox must be '0 0 120 120', got {root.get('viewBox')!r}")
    if root.get("role") != "status":
        errs.append(f"{tag}: missing role='status' accessibility attribute")
    titles = [el for el in root if el.tag.endswith("title") and (el.text or "").strip()]
    if not titles:
        errs.append(f"{tag}: missing non-empty <title> element")
    if "infinite" not in low and 'repeatcount="indefinite"' not in low:
        errs.append(f"{tag}: no infinite/indefinite seamless loop declaration found")
    if "prefers-reduced-motion" not in low:
        errs.append(f"{tag}: missing @media (prefers-reduced-motion: reduce) guard")
    if "animation-timing-function:ease-in-out !important" in low:
        errs.append(f"{tag}: reduced-motion rule globally overrides timing-function (forbidden by 02-animation-standards.md)")
    if "transform-origin:" in low and "transform-box:" not in low:
        errs.append(f"{tag}: transform-origin declared without explicit transform-box")
    if "<animate" in low and ".rm-static" not in low:
        errs.append(f"{tag}: SMIL animation missing .rm-static reduced-motion swap layer")
    return errs


def render_contact_sheet(svg_paths, out_path, dark=False):
    import weasyprint, pypdfium2 as pdfium
    cards = []
    for p in svg_paths:
        txt = p.read_text(encoding="utf-8")
        b64 = base64.b64encode(txt.encode("utf-8")).decode("ascii")
        num = p.stem[:2]
        name = p.stem[3:].replace("-", " ").title()
        sz_kb = len(txt.encode("utf-8")) / 1024.0
        cards.append(
            f'<div class="c"><div class="st"><img src="data:image/svg+xml;base64,{b64}"/></div>'
            f'<div class="t"><span>{num}</span> {name}</div>'
            f'<div class="s">{sz_kb:.1f} KB &middot; 120x120</div></div>'
        )
    rows = ["<tr>" + "".join(f"<td>{c}</td>" for c in cards[r:r + 5]) + "</tr>" for r in range(0, len(cards), 5)]
    bg = "#0B1120" if dark else "#F8FAFC"
    card_bg = "#131C31" if dark else "#FFFFFF"
    st_bg = "#0F172A" if dark else "#F1F5F9"
    bdr = "#24324B" if dark else "#E2E8F0"
    fg = "#F1F5F9" if dark else "#0F172A"
    sub = "#94A3B8" if dark else "#64748B"
    mode_lbl = "Dark Surface" if dark else "Light Surface"
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    @page {{ size: 1180px {130 + len(rows) * 208}px; margin: 24px; }}
    body {{ margin:0; font-family:sans-serif; background:{bg}; color:{fg}; }}
    h2 {{ margin:0 0 14px; font-size:16px; color:{fg}; }}
    table {{ border-collapse:separate; border-spacing:12px; margin:-12px; }}
    td {{ padding:0; vertical-align:top; }}
    .c {{ width:202px; background:{card_bg}; border:1px solid {bdr}; border-radius:12px; padding:10px; text-align:center; box-sizing:border-box; }}
    .st {{ background:{st_bg}; border-radius:8px; padding:10px; margin-bottom:8px; }}
    .st img {{ width:108px; height:108px; display:block; margin:0 auto; }}
    .t {{ font-size:11px; font-weight:700; color:{fg}; }}
    .t span {{ color:#10B981; margin-right:3px; }}
    .s {{ font-size:10px; color:{sub}; margin-top:3px; }}
    </style></head><body><h2>loaders skill — {len(svg_paths)} Standalone Seamless SVG Loaders ({mode_lbl})</h2>
    <table>{''.join(rows)}</table></body></html>"""
    pdf = Path(out_path).with_suffix(".pdf")
    weasyprint.HTML(string=html).write_pdf(str(pdf))
    doc = pdfium.PdfDocument(str(pdf))
    doc[0].render(scale=1.2).to_pil().save(out_path)
    doc.close()
    pdf.unlink(missing_ok=True)


def verify_dir(loaders_dir=None, out_dir=None, make_sheet=False):
    ld = Path(loaders_dir) if loaders_dir else DEFAULT_DIR
    svgs = sorted(ld.glob("*.svg"))
    errors = []
    if not svgs:
        errors.append(f"{ld}: no SVG loader files found")
    for p in svgs:
        errors.extend(verify_one_svg(p.read_text(encoding="utf-8"), p.name))

    if out_dir and make_sheet and svgs and not errors:
        od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
        render_contact_sheet(svgs, od / "sample-loaders-light.png", dark=False)
        render_contact_sheet(svgs, od / "sample-loaders-dark.png", dark=True)

    return {"checked": len(svgs), "errors": errors, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify standalone SVG loaders.")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_dir(args.dir, args.out, args.sheet)
    print(f"checked: {rep['checked']} SVG loaders | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]:
        print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

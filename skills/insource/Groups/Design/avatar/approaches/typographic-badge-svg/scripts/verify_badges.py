#!/usr/bin/env python3
"""Verify typographic-badge-svg: WCAG AA contrast, Unicode grapheme rules, determinism, baked-path purity, multi-size proof."""
import argparse, base64, hashlib, json, sys, xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from badge import FRAMES, PATTERNS, contrast_ratio, extract_grapheme, generate_badge_svg, load_palettes  # noqa: E402

EDGE_CASES = [
    ("Mohamed Amrou", "MA", "latin"),
    ("Amr", "AM", "latin"),
    ("محمد فتحي", "م ف", "arabic"),
    ("ص", "ص", "arabic"),
    ("山田太郎", "山田", "cjk"),
    ("Élodie Çelik", "ÉÇ", "latin"),
    ("Al-Mansoor", "AM", "latin"),
    ("🔥🚀", "", "fallback"),
    ("---", "", "fallback"),
    ("", "", "fallback"),
    ("A" * 120, "AA", "latin"),
]


def verify_svg_doc(svg_text, tag, require_baked=False):
    errs = []
    if "<script" in svg_text.lower(): errs.append(f"{tag}: forbidden <script> tag")
    if require_baked and "<text" in svg_text.lower(): errs.append(f"{tag}: unbaked <text> leaked")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        return [f"{tag}: malformed XML ({e})"]
    if root.get("viewBox") != "0 0 120 120":
        errs.append(f"{tag}: unexpected viewBox {root.get('viewBox')!r}")
    return errs


def verify_all(palettes_path=None, out_dir=None, make_sheet=False):
    errors = []
    try:
        palettes = load_palettes(palettes_path)
    except Exception as e:
        return {"errors": [f"palettes: failed to parse ({e})"], "checked": 0, "pass": False}
    for pname, pal in palettes.items():
        for k in ("bg", "bg2", "ink", "accent"):
            if k not in pal: errors.append(f"palette/{pname}: missing key {k!r}")
        if all(k in pal for k in ("bg", "bg2", "ink")):
            c1, c2 = contrast_ratio(pal["ink"], pal["bg"]), contrast_ratio(pal["ink"], pal["bg2"])
            if min(c1, c2) < 4.5:
                errors.append(f"palette/{pname}: WCAG AA fail (bg={c1:.2f}, bg2={c2:.2f})")

    checked, sheet_items = 0, []
    if not errors:
        pnames = sorted(palettes.keys())
        for idx, (name, exp_g, exp_s) in enumerate(EDGE_CASES):
            got_g, got_s = extract_grapheme(name)
            if (got_g, got_s) != (exp_g, exp_s):
                errors.append(f"grapheme/{name[:16]}: got ({got_g!r},{got_s!r}), want ({exp_g!r},{exp_s!r})")
            pal, fr, pat = pnames[idx % len(pnames)], FRAMES[idx % len(FRAMES)], PATTERNS[idx % len(PATTERNS)]
            s1 = generate_badge_svg(name, fr, pat, pal, True, 120, palettes_path)
            s2 = generate_badge_svg(name, fr, pat, pal, True, 120, palettes_path)
            if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
                errors.append(f"badge/{name[:14]}: non-deterministic output")
            errors.extend(verify_svg_doc(s1, f"badge/{idx:02d}-{exp_s}", require_baked=(exp_s in ("latin", "arabic", "fallback"))))
            checked += 1
            if idx < 10:
                sheet_items.append((name[:18] or "(empty)", f"{exp_s} · {fr} · {pat}", s1))

        if out_dir and make_sheet and not errors:
            import weasyprint, pypdfium2 as pdfium
            od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
            cards = [f'<div class="c"><img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"/><div class="t">{lbl}</div><div class="s">{sub}</div></div>'
                     for lbl, sub, svg in sheet_items]
            rows_html = ["<tr>" + "".join(f"<td>{c}</td>" for c in cards[r:r+5]) + "</tr>" for r in range(0, len(cards), 5)]
            html1 = f"""<!doctype html><html><head><meta charset="utf-8"><style>
            @page {{ size: 1180px 520px; margin: 24px; }}
            body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
            h2 {{ margin:0 0 12px; font-size:15px; color:#0f172a; }}
            table {{ border-collapse:separate; border-spacing:12px; margin:-12px; }}
            td {{ padding:0; vertical-align:top; }}
            .c {{ width:196px; background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:12px; text-align:center; box-sizing:border-box; }}
            .c img {{ width:108px; height:108px; display:block; margin:0 auto; }}
            .t {{ font-size:11px; font-weight:700; color:#0f172a; margin-top:8px; }}
            .s {{ font-size:10px; color:#64748b; margin-top:2px; }}
            </style></head><body><h2>typographic-badge-svg — Multilingual & Edge-Case Proof (Baked Vector Paths)</h2>
            <table>{''.join(rows_html)}</table></body></html>"""
            p1 = od / "_s1.pdf"; weasyprint.HTML(string=html1).write_pdf(str(p1))
            d1 = pdfium.PdfDocument(str(p1)); d1[0].render(scale=1.5).to_pil().save(od / "sample-multilingual-sheet.png"); d1.close(); p1.unlink(missing_ok=True)

            trows = []
            for nm in ("Mohamed Amrou", "محمد فتحي", "Élodie Çelik", "🔥🚀"):
                b64 = base64.b64encode(generate_badge_svg(nm, bake_paths=True).encode()).decode()
                cells = "".join(f'<td class="sz"><img src="data:image/svg+xml;base64,{b64}" style="width:{sz}px;height:{sz}px;"/><br/><span>{sz}px</span></td>' for sz in (24, 48, 96, 128))
                trows.append(f'<tr><td class="nm">{nm}</td>{cells}</tr>')
            html2 = f"""<!doctype html><html><head><meta charset="utf-8"><style>
            @page {{ size: 820px 840px; margin: 24px; }}
            body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
            h2 {{ margin:0 0 12px; font-size:15px; color:#0f172a; }}
            table {{ width:100%; border-collapse:separate; border-spacing:0 10px; }}
            tr {{ background:#fff; }}
            td {{ padding:10px 14px; border-top:1px solid #e2e8f0; border-bottom:1px solid #e2e8f0; vertical-align:middle; }}
            td:first-child {{ border-left:1px solid #e2e8f0; border-radius:10px 0 0 10px; font-weight:700; font-size:13px; color:#0f172a; width:150px; }}
            td:last-child {{ border-right:1px solid #e2e8f0; border-radius:0 10px 10px 0; }}
            td.sz {{ text-align:center; font-size:10px; color:#64748b; }}
            </style></head><body><h2>typographic-badge-svg — 24px / 48px / 96px / 128px Legibility Proof</h2>
            <table>{''.join(trows)}</table></body></html>"""
            p2 = od / "_s2.pdf"; weasyprint.HTML(string=html2).write_pdf(str(p2))
            d2 = pdfium.PdfDocument(str(p2)); d2[0].render(scale=1.5).to_pil().save(od / "sample-sizes-sheet.png"); d2.close(); p2.unlink(missing_ok=True)
    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--palettes", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.palettes, args.out, args.sheet)
    print(f"checked: {rep['checked']} badges | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

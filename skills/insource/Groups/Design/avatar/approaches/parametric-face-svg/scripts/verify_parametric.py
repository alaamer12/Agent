#!/usr/bin/env python3
"""Verify parametric-face-svg bounds, anatomical invariants, determinism, XML, and render sheets."""
import argparse, base64, hashlib, json, sys, xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from synthesize import PRESETS_DIR, compute_geometry, interpolate_params, load_preset, load_schema, params_from_seed, synthesize_svg  # noqa: E402


def check_params_and_invariants(params, schema, tag):
    errors = []
    for k, spec in schema["continuous_params"].items():
        if k not in params:
            errors.append(f"{tag}: missing continuous param {k!r}"); continue
        val = float(params[k])
        if val < spec["min"] or val > spec["max"]:
            errors.append(f"{tag}: param {k}={val} out of bounds [{spec['min']}, {spec['max']}]")
    for k, opts in schema["discrete_params"].items():
        if params.get(k) not in opts:
            errors.append(f"{tag}: invalid discrete param {k}={params.get(k)!r}")
    if params.get("palette") not in schema["palettes"]:
        errors.append(f"{tag}: unknown palette {params.get('palette')!r}")
    if errors:
        return errors

    inv = schema["invariants"]
    g = compute_geometry(params, schema)
    ov = g.get("overrides", {})
    eye_dx, mouth_y, neck_top = ov.get("eye_dx", g["eye_dx"]), ov.get("mouth_y", g["mouth_y"]), ov.get("neck_top_y", g["neck_top_y"])
    if g["head_rx"] - (eye_dx + g["eye_rx"]) < inv["min_eye_temple_margin"]:
        errors.append(f"{tag}: anatomical violation: eye temple margin too tight")
    if (g["eye_y"] - g["eye_ry"]) - g["brow_y"] < inv["min_brow_eye_gap"]:
        errors.append(f"{tag}: anatomical violation: brow-eye gap too tight")
    if mouth_y - g["nose_base_y"] < inv["min_nose_mouth_gap"]:
        errors.append(f"{tag}: anatomical violation: nose-mouth gap too tight")
    if g["chin_y"] - mouth_y < inv["min_mouth_chin_gap"]:
        errors.append(f"{tag}: anatomical violation: mouth-chin gap too tight")
    if g["chin_y"] - neck_top < inv["min_neck_overlap"]:
        errors.append(f"{tag}: anatomical violation: neck-head overlap too small")

    s1, s2 = synthesize_svg(params, schema), synthesize_svg(params, schema)
    if hashlib.sha256(s1.encode()).hexdigest() != hashlib.sha256(s2.encode()).hexdigest():
        errors.append(f"{tag}: non-deterministic SVG output")
    try:
        ET.fromstring(s1)
    except ET.ParseError as e:
        errors.append(f"{tag}: malformed XML ({e})")
    return errors


def render_sheet_png(items, title, out_path, cols=3):
    import weasyprint, pypdfium2 as pdfium
    cards = [f'<div class="c"><img src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}"/><div class="t">{lbl}</div><div class="s">{sub}</div></div>'
             for lbl, sub, svg in items]
    rows_html = []
    for r in range(0, len(cards), cols):
        rows_html.append("<tr>" + "".join(f"<td>{c}</td>" for c in cards[r:r+cols]) + "</tr>")
    n_rows = max(1, (len(cards) + cols - 1) // cols)
    w_px = cols * 228 + 80
    h_px = n_rows * 246 + 100
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    @page {{ size: {w_px}px {h_px}px; margin: 20px; }}
    body {{ margin:0; font-family:sans-serif; background:#f8fafc; }}
    h2 {{ margin:0 0 12px; font-size:15px; color:#0f172a; }}
    table {{ border-collapse:separate; border-spacing:14px; margin:-14px; }}
    td {{ padding:0; vertical-align:top; }}
    .c {{ width:204px; background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:12px; text-align:center; box-sizing:border-box; }}
    .c img {{ width:146px; height:146px; display:block; margin:0 auto; }}
    .t {{ font-size:12px; font-weight:700; color:#0f172a; margin-top:8px; }}
    .s {{ font-size:10px; color:#64748b; margin-top:3px; }}
    </style></head><body><h2>{title}</h2><table>{''.join(rows_html)}</table></body></html>"""
    pdf_p = Path(out_path).with_suffix(".pdf")
    weasyprint.HTML(string=html).write_pdf(str(pdf_p))
    doc = pdfium.PdfDocument(str(pdf_p))
    doc[0].render(scale=1.5).to_pil().save(out_path)
    doc.close(); pdf_p.unlink(missing_ok=True)


def verify_all(preset_file=None, out_dir=None, make_sheet=False):
    schema = load_schema()
    errors, checked = [], 0
    if preset_file:
        p = json.loads(Path(preset_file).read_text(encoding="utf-8"))
        errors.extend(check_params_and_invariants(p, schema, Path(preset_file).stem))
        return {"errors": errors, "checked": 1, "pass": len(errors) == 0}

    preset_items = []
    for f in sorted(PRESETS_DIR.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        errors.extend(check_params_and_invariants(p, schema, f"preset/{f.stem}"))
        checked += 1
        preset_items.append((f.stem, f"{p['hair_style']} · {p['glasses']} · {p['palette']}", synthesize_svg(p, schema)))

    for nm, val in (("all-min-0.0", 0.0), ("all-max-1.0", 1.0)):
        p = {k: val for k in schema["continuous_params"]}
        p.update({"hair_style": "side-part", "glasses": "round", "collar": "crew", "palette": "editorial-warm"})
        errors.extend(check_params_and_invariants(p, schema, f"extreme/{nm}")); checked += 1

    for seed in ("Amr", "Nour", "محمد فتحي", "山田太郎", ""):
        errors.extend(check_params_and_invariants(params_from_seed(seed, schema), schema, f"seed/{seed or 'empty'}")); checked += 1

    pa, pb = load_preset("architect"), load_preset("artist")
    interp_items = []
    for i in range(5):
        t = i / 4.0
        pi = interpolate_params(pa, pb, t, schema)
        errors.extend(check_params_and_invariants(pi, schema, f"interp/t={t:.2f}")); checked += 1
        interp_items.append((f"t = {t:.2f}", f"round={pi['head_roundness']:.2f} smile={pi['smile_curve']:.2f}", synthesize_svg(pi, schema)))

    if out_dir and make_sheet and not errors:
        od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
        render_sheet_png(preset_items, "parametric-face-svg — 6 Archetype Presets", od / "sample-presets-sheet.png", cols=3)
        render_sheet_png(interp_items, "parametric-face-svg — Continuous Morph (architect -> artist)", od / "sample-interpolation-sheet.png", cols=5)
    return {"errors": errors, "checked": checked, "pass": len(errors) == 0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset-file", default=None); ap.add_argument("--out", default=None); ap.add_argument("--sheet", action="store_true")
    args = ap.parse_args(argv)
    rep = verify_all(args.preset_file, args.out, args.sheet)
    print(f"checked: {rep['checked']} configs | result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]: print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

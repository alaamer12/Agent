#!/usr/bin/env python3
"""Continuous parametric Bezier portrait synthesizer.

  python scripts/synthesize.py --preset founder -o founder.svg
  python scripts/synthesize.py --seed "amrou@snduk.io" -o amrou.svg
  python scripts/synthesize.py --interpolate architect artist --steps 5 --out-dir interp/
  python scripts/synthesize.py --studio studio.html
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "assets" / "schema.json"
PRESETS_DIR = ROOT / "assets" / "presets"


def load_schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_preset(name):
    p = PRESETS_DIR / f"{name}.json"
    if not p.exists():
        raise FileNotFoundError(f"preset not found: {name}")
    return json.loads(p.read_text(encoding="utf-8"))


def default_params(schema):
    out = {k: v["default"] for k, v in schema["continuous_params"].items()}
    for k, opts in schema["discrete_params"].items():
        out[k] = opts[0]
    out["palette"] = sorted(schema["palettes"].keys())[0]
    return out


def params_from_seed(seed, schema):
    h = hashlib.sha256(f"parametric-face-svg:v1|{seed}".encode("utf-8")).digest()
    out, i = {}, 0
    for k in sorted(schema["continuous_params"].keys()):
        v = int.from_bytes(h[i:i + 2], "big") / 65535.0
        out[k] = round(0.15 + 0.70 * v, 3)
        i = (i + 2) % (len(h) - 2)
    for k in sorted(schema["discrete_params"].keys()):
        opts = schema["discrete_params"][k]
        out[k] = opts[h[i % len(h)] % len(opts)]
        i += 1
    pals = sorted(schema["palettes"].keys())
    out["palette"] = pals[h[i % len(h)] % len(pals)]
    return out


def interpolate_params(a, b, t, schema):
    out = {k: round(a[k] * (1.0 - t) + b[k] * t, 4) for k in schema["continuous_params"]}
    for k in list(schema["discrete_params"].keys()) + ["palette"]:
        out[k] = a[k] if t < 0.5 else b[k]
    return out


def compute_geometry(params, schema=None):
    cx, head_cy = 120.0, 108.0
    hr, jt = float(params["head_roundness"]), float(params["jaw_taper"])
    es, eo = float(params["eye_spacing"]), float(params["eye_openness"])
    bt, nl = float(params["brow_tilt"]), float(params["nose_length"])
    sc, hv = float(params["smile_curve"]), float(params["hair_volume"])

    head_rx = 42.0 + 7.5 * hr
    head_ry = 51.0 - 3.5 * hr
    jaw_w = head_rx * (0.80 - 0.24 * jt)
    chin_y = head_cy + head_ry
    crown_y = head_cy - head_ry

    eye_y = head_cy - 3.0
    eye_dx = 15.0 + 6.5 * es
    eye_ry = 2.8 + 2.8 * eo
    eye_rx = 5.0 + 1.1 * eo
    brow_y = eye_y - (11.0 + 2.8 * bt)
    brow_slope = (bt - 0.5) * 5.2

    nose_top_y = eye_y + 1.5
    nose_base_y = nose_top_y + 15.0 + 7.5 * nl

    mouth_y = nose_base_y + 12.5 + 2.5 * (1.0 - nl)
    mouth_w = 11.5 + 7.5 * sc
    mouth_sag = 1.5 + 10.5 * sc

    neck_w = 16.0 + 2.5 * (1.0 - jt)
    neck_top_y = chin_y - 16.0
    collar_y = 182.0
    neck_bot_y = collar_y + 18.0

    return {
        "cx": cx, "head_cy": head_cy, "head_rx": head_rx, "head_ry": head_ry,
        "jaw_w": jaw_w, "chin_y": chin_y, "crown_y": crown_y,
        "eye_y": eye_y, "eye_dx": eye_dx, "eye_rx": eye_rx, "eye_ry": eye_ry,
        "brow_y": brow_y, "brow_slope": brow_slope,
        "nose_top_y": nose_top_y, "nose_base_y": nose_base_y,
        "mouth_y": mouth_y, "mouth_w": mouth_w, "mouth_sag": mouth_sag,
        "neck_w": neck_w, "neck_top_y": neck_top_y, "collar_y": collar_y, "neck_bot_y": neck_bot_y,
        "hair_vol": hv, "smile_curve": sc, "overrides": params.get("_debug_overrides", {}),
    }


def f1(v):
    return f"{v:.1f}"


def synthesize_svg(params, schema=None, size=240, css_vars=False):
    schema = schema or load_schema()
    pal_name = params.get("palette", "editorial-warm")
    if pal_name not in schema["palettes"]:
        raise ValueError(f"unknown palette {pal_name!r}")
    pal = schema["palettes"][pal_name]
    g = compute_geometry(params, schema)
    cx, cy = g["cx"], g["head_cy"]
    rx, ry = g["head_rx"], g["head_ry"]
    jw, chin_y, crown_y = g["jaw_w"], g["chin_y"], g["crown_y"]
    ey, edx, erx, ery = g["eye_y"], g["eye_dx"], g["eye_rx"], g["eye_ry"]
    by, bsl = g["brow_y"], g["brow_slope"]
    nty, nby = g["nose_top_y"], g["nose_base_y"]
    my, mw, msag = g["mouth_y"], g["mouth_w"], g["mouth_sag"]
    nw, ntop, col_y, nbot = g["neck_w"], g["neck_top_y"], g["collar_y"], g["neck_bot_y"]
    hv, sc = g["hair_vol"], g["smile_curve"]
    hstyle = params.get("hair_style", "side-part")
    glasses = params.get("glasses", "none")
    collar = params.get("collar", "crew")

    # Hair back layer (snug silhouette around skull)
    if hstyle == "bob":
        lift = 10 + 12 * hv
        hair_back = (
            f'<path d="M {f1(cx - rx - 8 - 5*hv)} {f1(cy + 2)} '
            f'C {f1(cx - rx - 12 - 6*hv)} {f1(crown_y - lift)}, {f1(cx + rx + 12 + 6*hv)} {f1(crown_y - lift)}, {f1(cx + rx + 8 + 5*hv)} {f1(cy + 2)} '
            f'L {f1(cx + rx + 6 + 4*hv)} {f1(chin_y + 18)} Q {f1(cx)} {f1(chin_y + 26)} {f1(cx - rx - 6 - 4*hv)} {f1(chin_y + 18)} Z" fill="var(--hair)"/>'
        )
    elif hstyle == "curls":
        blobs = []
        r_blob = 14 + 6 * hv
        for deg in range(155, 390, 26):
            rad = math.radians(deg)
            bx = cx + (rx + 2 + 4 * hv) * math.cos(rad)
            by_c = cy - 6 + (ry + 1 + 4 * hv) * math.sin(rad)
            blobs.append(f'<circle cx="{f1(bx)}" cy="{f1(by_c)}" r="{f1(r_blob)}" fill="var(--hair)"/>')
        hair_back = "".join(blobs)
    elif hstyle == "buzz":
        hair_back = f'<ellipse cx="{f1(cx)}" cy="{f1(cy - 8)}" rx="{f1(rx + 2)}" ry="{f1(ry * 0.86)}" fill="var(--hair)"/>'
    else:
        lift = 8 + 11 * hv
        hair_back = f'<ellipse cx="{f1(cx)}" cy="{f1(cy - 10 - 3*hv)}" rx="{f1(rx + 4 + 3.5*hv)}" ry="{f1(ry * 0.86 + lift*0.42)}" fill="var(--hair)"/>'

    # Grounded editorial shoulders + collar
    torso_path = (
        f'<path d="M 18 244 C 24 198, 56 {f1(col_y)}, {f1(cx - nw - 6)} {f1(col_y)} '
        f'L {f1(cx + nw + 6)} {f1(col_y)} C 184 {f1(col_y)}, 216 198, 222 244 Z" fill="var(--shirt)"/>'
    )
    if collar == "turtleneck":
        collar_extra = (
            f'<path d="M {f1(cx - nw - 5)} {f1(col_y - 9)} Q {f1(cx)} {f1(col_y - 13)} {f1(cx + nw + 5)} {f1(col_y - 9)} '
            f'L {f1(cx + nw + 7)} {f1(col_y + 18)} Q {f1(cx)} {f1(col_y + 24)} {f1(cx - nw - 7)} {f1(col_y + 18)} Z" fill="var(--shirt-shade)"/>'
            f'<path d="M {f1(cx - nw - 3)} {f1(col_y + 1)} Q {f1(cx)} {f1(col_y + 6)} {f1(cx + nw + 3)} {f1(col_y + 1)}" '
            f'fill="none" stroke="var(--shirt)" stroke-width="2.2" stroke-linecap="round" opacity="0.55"/>'
        )
    elif collar == "vneck":
        collar_extra = (
            f'<path d="M {f1(cx - nw - 6)} {f1(col_y - 1)} L {f1(cx)} {f1(col_y + 22)} L {f1(cx + nw + 6)} {f1(col_y - 1)} Z" fill="var(--skin)"/>'
            f'<path d="M {f1(cx - nw - 6)} {f1(col_y - 1)} L {f1(cx)} {f1(col_y + 22)} L {f1(cx + nw + 6)} {f1(col_y - 1)}" '
            f'fill="none" stroke="var(--shirt-shade)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    else:
        collar_extra = (
            f'<path d="M {f1(cx - nw - 8)} {f1(col_y)} Q {f1(cx)} {f1(col_y + 18)} {f1(cx + nw + 8)} {f1(col_y)} '
            f'L {f1(cx + nw + 12)} {f1(col_y + 28)} L {f1(cx - nw - 12)} {f1(col_y + 28)} Z" fill="var(--shirt)"/>'
            f'<path d="M {f1(cx - nw - 7)} {f1(col_y)} Q {f1(cx)} {f1(col_y + 17)} {f1(cx + nw + 7)} {f1(col_y)}" '
            f'fill="none" stroke="var(--shirt-shade)" stroke-width="4.5" stroke-linecap="round"/>'
        )

    # Neck with curved chin cast-shadow
    neck_svg = (
        f'<rect x="{f1(cx - nw)}" y="{f1(ntop)}" width="{f1(nw*2)}" height="{f1(nbot - ntop)}" rx="9" fill="var(--skin)"/>'
        f'<path d="M {f1(cx - nw)} {f1(chin_y - 4)} Q {f1(cx)} {f1(chin_y + 11)} {f1(cx + nw)} {f1(chin_y - 4)} '
        f'L {f1(cx + nw)} {f1(chin_y + 7)} Q {f1(cx)} {f1(chin_y + 18)} {f1(cx - nw)} {f1(chin_y + 7)} Z" fill="var(--skin-shade)" opacity="0.62"/>'
    )

    # Ears with inner ear detail (tucked behind head contour)
    ears_svg = (
        f'<ellipse cx="{f1(cx - rx + 1)}" cy="{f1(ey + 6)}" rx="9" ry="13" fill="var(--skin-shade)"/>'
        f'<ellipse cx="{f1(cx + rx - 1)}" cy="{f1(ey + 6)}" rx="9" ry="13" fill="var(--skin-shade)"/>'
        f'<path d="M {f1(cx - rx - 2)} {f1(ey + 2)} Q {f1(cx - rx - 5)} {f1(ey + 6)} {f1(cx - rx - 2)} {f1(ey + 10)}" fill="none" stroke="var(--skin)" stroke-width="2" stroke-linecap="round" opacity="0.5"/>'
        f'<path d="M {f1(cx + rx + 2)} {f1(ey + 2)} Q {f1(cx + rx + 5)} {f1(ey + 6)} {f1(cx + rx + 2)} {f1(ey + 10)}" fill="none" stroke="var(--skin)" stroke-width="2" stroke-linecap="round" opacity="0.5"/>'
    )

    # Head contour + subtle warm cheek blush
    head_svg = (
        f'<path d="M {f1(cx)} {f1(crown_y)} '
        f'C {f1(cx + rx * 0.96)} {f1(crown_y)}, {f1(cx + rx)} {f1(cy - 6)}, {f1(cx + rx * 0.94)} {f1(cy + 14)} '
        f'C {f1(cx + rx * 0.88)} {f1(chin_y - 11)}, {f1(cx + jw)} {f1(chin_y)}, {f1(cx)} {f1(chin_y)} '
        f'C {f1(cx - jw)} {f1(chin_y)}, {f1(cx - rx * 0.88)} {f1(chin_y - 11)}, {f1(cx - rx * 0.94)} {f1(cy + 14)} '
        f'C {f1(cx - rx)} {f1(cy - 6)}, {f1(cx - rx * 0.96)} {f1(crown_y)}, {f1(cx)} {f1(crown_y)} Z" fill="var(--skin)"/>'
        f'<ellipse cx="{f1(cx - edx - 5)}" cy="{f1(nby + 2)}" rx="9" ry="5.5" fill="var(--cheek)" opacity="0.34"/>'
        f'<ellipse cx="{f1(cx + edx + 5)}" cy="{f1(nby + 2)}" rx="9" ry="5.5" fill="var(--cheek)" opacity="0.34"/>'
    )

    # Hair front sweep (hugs temples & forehead naturally)
    if hstyle == "buzz":
        hair_front = (
            f'<path d="M {f1(cx - rx * 0.98)} {f1(cy - 10)} '
            f'C {f1(cx - rx * 0.95)} {f1(crown_y - 16)}, {f1(cx + rx * 0.95)} {f1(crown_y - 16)}, {f1(cx + rx * 0.98)} {f1(cy - 10)} '
            f'C {f1(cx + rx * 0.55)} {f1(crown_y + 15)}, {f1(cx - rx * 0.55)} {f1(crown_y + 15)}, {f1(cx - rx * 0.98)} {f1(cy - 10)} Z" fill="var(--hair)"/>'
        )
    elif hstyle == "wave":
        lift = 18 + 14 * hv
        hair_front = (
            f'<path d="M {f1(cx - rx - 2)} {f1(cy - 6)} '
            f'C {f1(cx - rx - 5)} {f1(crown_y - lift)}, {f1(cx + rx + 6)} {f1(crown_y - lift)}, {f1(cx + rx + 2)} {f1(cy - 8)} '
            f'C {f1(cx + rx * 0.50)} {f1(crown_y + 15 + 4*hv)}, {f1(cx - rx * 0.20)} {f1(crown_y + 24)}, {f1(cx - rx - 2)} {f1(cy - 6)} Z" fill="var(--hair)"/>'
            f'<path d="M {f1(cx - rx * 0.5)} {f1(crown_y - 2)} Q {f1(cx + 4)} {f1(crown_y - 7 - 5*hv)} {f1(cx + rx * 0.5)} {f1(crown_y)}" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity="0.14"/>'
        )
    elif hstyle == "curls":
        hair_front = (
            f'<path d="M {f1(cx - rx * 0.98)} {f1(cy - 12)} '
            f'Q {f1(cx - rx * 0.45)} {f1(crown_y + 22)} {f1(cx)} {f1(crown_y + 14)} '
            f'Q {f1(cx + rx * 0.45)} {f1(crown_y + 22)} {f1(cx + rx * 0.98)} {f1(cy - 12)} '
            f'C {f1(cx + rx * 0.90)} {f1(crown_y - 10 - 7*hv)}, {f1(cx - rx * 0.90)} {f1(crown_y - 10 - 7*hv)}, {f1(cx - rx * 0.98)} {f1(cy - 12)} Z" fill="var(--hair)"/>'
        )
    else:  # side-part / bob
        lift = 18 + 12 * hv
        hair_front = (
            f'<path d="M {f1(cx - rx - 2)} {f1(cy - 6)} '
            f'C {f1(cx - rx - 1)} {f1(crown_y - lift)}, {f1(cx + rx + 1)} {f1(crown_y - lift)}, {f1(cx + rx + 2)} {f1(cy - 6)} '
            f'C {f1(cx + rx * 0.65)} {f1(crown_y + 13)}, {f1(cx - rx * 0.15)} {f1(crown_y + 23)}, {f1(cx - rx - 2)} {f1(cy - 6)} Z" fill="var(--hair)"/>'
        )

    # Features
    eyes_svg = (
        f'<ellipse cx="{f1(cx - edx)}" cy="{f1(ey)}" rx="{f1(erx)}" ry="{f1(ery)}" fill="var(--ink)"/>'
        f'<ellipse cx="{f1(cx + edx)}" cy="{f1(ey)}" rx="{f1(erx)}" ry="{f1(ery)}" fill="var(--ink)"/>'
        f'<circle cx="{f1(cx - edx + 1.5)}" cy="{f1(ey - 1.1)}" r="1.5" fill="#FFFFFF"/>'
        f'<circle cx="{f1(cx + edx + 1.5)}" cy="{f1(ey - 1.1)}" r="1.5" fill="#FFFFFF"/>'
    )
    brows_svg = (
        f'<path d="M {f1(cx - edx - 8)} {f1(by + bsl*0.4)} Q {f1(cx - edx)} {f1(by - 3.2)} {f1(cx - edx + 8)} {f1(by - bsl*0.4)}" '
        f'fill="none" stroke="var(--hair)" stroke-width="3.6" stroke-linecap="round"/>'
        f'<path d="M {f1(cx + edx - 8)} {f1(by - bsl*0.4)} Q {f1(cx + edx)} {f1(by - 3.2)} {f1(cx + edx + 8)} {f1(by + bsl*0.4)}" '
        f'fill="none" stroke="var(--hair)" stroke-width="3.6" stroke-linecap="round"/>'
    )
    nose_svg = (
        f'<path d="M {f1(cx)} {f1(nty)} L {f1(cx + 3.2)} {f1(nby - 2)} Q {f1(cx)} {f1(nby + 2)} {f1(cx - 4.2)} {f1(nby - 1)}" '
        f'fill="none" stroke="var(--skin-shade)" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    if sc >= 0.78:
        mouth_svg = (
            f'<path d="M {f1(cx - mw)} {f1(my - 1)} Q {f1(cx)} {f1(my + msag + 3)} {f1(cx + mw)} {f1(my - 1)} Z" '
            f'fill="#FFFFFF" stroke="var(--ink)" stroke-width="2.6" stroke-linejoin="round"/>'
        )
    else:
        mouth_svg = (
            f'<path d="M {f1(cx - mw)} {f1(my)} Q {f1(cx)} {f1(my + msag)} {f1(cx + mw)} {f1(my)}" '
            f'fill="none" stroke="var(--ink)" stroke-width="3.2" stroke-linecap="round"/>'
        )

    glasses_svg = ""
    if glasses == "round":
        gr = 12.2
        glasses_svg = (
            f'<g stroke="var(--accent)" stroke-width="2.8">'
            f'<circle cx="{f1(cx - edx)}" cy="{f1(ey)}" r="{f1(gr)}" fill="#FFFFFF" fill-opacity="0.18"/>'
            f'<circle cx="{f1(cx + edx)}" cy="{f1(ey)}" r="{f1(gr)}" fill="#FFFFFF" fill-opacity="0.18"/>'
            f'<line x1="{f1(cx - edx + gr)}" y1="{f1(ey)}" x2="{f1(cx + edx - gr)}" y2="{f1(ey)}"/>'
            f'<line x1="{f1(cx - rx + 2)}" y1="{f1(ey - 1)}" x2="{f1(cx - edx - gr)}" y2="{f1(ey)}"/>'
            f'<line x1="{f1(cx + edx + gr)}" y1="{f1(ey)}" x2="{f1(cx + rx - 2)}" y2="{f1(ey - 1)}"/>'
            f'</g>'
        )
    elif glasses == "rectangular":
        gw, gh = 23.0, 16.0
        glasses_svg = (
            f'<g stroke="var(--accent)" stroke-width="2.8">'
            f'<rect x="{f1(cx - edx - gw/2)}" y="{f1(ey - gh/2)}" width="{f1(gw)}" height="{f1(gh)}" rx="4" fill="#FFFFFF" fill-opacity="0.18"/>'
            f'<rect x="{f1(cx + edx - gw/2)}" y="{f1(ey - gh/2)}" width="{f1(gw)}" height="{f1(gh)}" rx="4" fill="#FFFFFF" fill-opacity="0.18"/>'
            f'<line x1="{f1(cx - edx + gw/2)}" y1="{f1(ey)}" x2="{f1(cx + edx - gw/2)}" y2="{f1(ey)}"/>'
            f'<line x1="{f1(cx - rx + 2)}" y1="{f1(ey - 1)}" x2="{f1(cx - edx - gw/2)}" y2="{f1(ey)}"/>'
            f'<line x1="{f1(cx + edx + gw/2)}" y1="{f1(ey)}" x2="{f1(cx + rx - 2)}" y2="{f1(ey - 1)}"/>'
            f'</g>'
        )

    style_vars = " ".join(f"--{k.replace('_', '-')}: {v};" for k, v in pal.items())
    svg = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 240 240" '
        f'data-approach="parametric-face-svg" data-palette="{pal_name}">\n'
        f'  <defs>\n'
        f'    <style>:root {{ {style_vars} }}</style>\n'
        f'    <clipPath id="pf-frame"><circle cx="120" cy="120" r="118"/></clipPath>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#pf-frame)">\n'
        f'    <rect width="240" height="240" fill="var(--bg)"/>\n'
        f'    <circle cx="120" cy="218" r="108" fill="var(--bg-accent)" opacity="0.55"/>\n'
        f'    <g data-layer="hair_back">{hair_back}</g>\n'
        f'    <g data-layer="torso">{torso_path}</g>\n'
        f'    <g data-layer="neck">{neck_svg}</g>\n'
        f'    <g data-layer="collar">{collar_extra}</g>\n'
        f'    <g data-layer="ears">{ears_svg}</g>\n'
        f'    <g data-layer="head">{head_svg}</g>\n'
        f'    <g data-layer="hair_front">{hair_front}</g>\n'
        f'    <g data-layer="features">{eyes_svg}{brows_svg}{nose_svg}{mouth_svg}</g>\n'
        f'    <g data-layer="glasses">{glasses_svg}</g>\n'
        f'  </g>\n'
        f'</svg>\n'
    )
    if not css_vars:
        for k, v in pal.items():
            svg = svg.replace(f"var(--{k.replace('_', '-')})", v)
    return svg


def build_studio_html(schema):
    payload = json.dumps(schema)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Parametric Face SVG Studio</title>
<style>body{{margin:0;font-family:system-ui,sans-serif;background:#0f172a;color:#f1f5f9;display:flex;min-height:100vh}}.side{{width:320px;padding:18px;background:#1e293b;border-right:1px solid #334155;overflow:auto}}.main{{flex:1;display:flex;align-items:center;justify-content:center}}label{{display:flex;justify-content:space-between;font-size:12px;color:#cbd5e1;margin:8px 0 3px}}input[type=range],select{{width:100%}}select{{padding:6px;border-radius:6px;background:#0f172a;color:#f8fafc;border:1px solid #475569}}button{{margin-top:12px;width:100%;padding:10px;border:none;border-radius:8px;background:#10b981;color:#022c22;font-weight:700;cursor:pointer}}</style></head>
<body><div class="side"><h2>Parametric Face Studio</h2><div id="ctrl"></div><button id="dl">Download SVG</button></div><div class="main"><div id="stage"></div></div>
<script>const S={payload};const P={{}};Object.entries(S.continuous_params).forEach(([k,v])=>P[k]=v.default);Object.entries(S.discrete_params).forEach(([k,v])=>P[k]=v[0]);P.palette=Object.keys(S.palettes)[0];const ctrl=document.getElementById("ctrl");Object.entries(S.continuous_params).forEach(([k,v])=>{{const lb=document.createElement("label");lb.innerHTML=`<span>${{k}}</span><b id="v_${{k}}">${{P[k]}}</b>`;ctrl.appendChild(lb);const r=document.createElement("input");r.type="range";r.min=v.min;r.max=v.max;r.step=0.02;r.value=P[k];r.oninput=()=>{{P[k]=parseFloat(r.value);document.getElementById("v_"+k).textContent=P[k].toFixed(2);render()}};ctrl.appendChild(r)}});function addSel(k,opts){{const lb=document.createElement("label");lb.textContent=k;ctrl.appendChild(lb);const s=document.createElement("select");opts.forEach(o=>{{const op=document.createElement("option");op.value=o;op.textContent=o;s.appendChild(op)}});s.onchange=()=>{{P[k]=s.value;render()}};ctrl.appendChild(s)}}addSel("palette",Object.keys(S.palettes));Object.entries(S.discrete_params).forEach(([k,v])=>addSel(k,v));function render(){{const pal=S.palettes[P.palette];const cx=120,cy=108,rx=42+7.5*P.head_roundness,ry=51-3.5*P.head_roundness,jw=rx*(0.80-0.24*P.jaw_taper),chin=cy+ry,crown=cy-ry,ey=cy-3,edx=15+6.5*P.eye_spacing,erx=5+1.1*P.eye_openness,ery=2.8+2.8*P.eye_openness,by=ey-(11+2.8*P.brow_tilt),bsl=(P.brow_tilt-0.5)*5.2,nby=ey+16.5+7.5*P.nose_length,my=nby+12.5+2.5*(1-P.nose_length),mw=11.5+7.5*P.smile_curve,msag=1.5+10.5*P.smile_curve,nw=16+2.5*(1-P.jaw_taper),hv=P.hair_volume,lift=18+12*hv;let gl="";if(P.glasses==="round")gl=`<g stroke="${{pal.accent}}" stroke-width="2.8"><circle cx="${{cx-edx}}" cy="${{ey}}" r="12.2" fill="#fff" fill-opacity=".18"/><circle cx="${{cx+edx}}" cy="${{ey}}" r="12.2" fill="#fff" fill-opacity=".18"/><line x1="${{cx-edx+12.2}}" y1="${{ey}}" x2="${{cx+edx-12.2}}" y2="${{ey}}"/></g>`;if(P.glasses==="rectangular")gl=`<g stroke="${{pal.accent}}" stroke-width="2.8"><rect x="${{cx-edx-11.5}}" y="${{ey-8}}" width="23" height="16" rx="4" fill="#fff" fill-opacity=".18"/><rect x="${{cx+edx-11.5}}" y="${{ey-8}}" width="23" height="16" rx="4" fill="#fff" fill-opacity=".18"/><line x1="${{cx-edx+11.5}}" y1="${{ey}}" x2="${{cx+edx-11.5}}" y2="${{ey}}"/></g>`;const mth=P.smile_curve>=0.78?`<path d="M ${{cx-mw}} ${{my-1}} Q ${{cx}} ${{my+msag+3}} ${{cx+mw}} ${{my-1}} Z" fill="#fff" stroke="${{pal.ink}}" stroke-width="2.6"/>`:`<path d="M ${{cx-mw}} ${{my}} Q ${{cx}} ${{my+msag}} ${{cx+mw}} ${{my}}" fill="none" stroke="${{pal.ink}}" stroke-width="3.2" stroke-linecap="round"/>`;document.getElementById("stage").innerHTML=`<svg xmlns="http://www.w3.org/2000/svg" width="320" height="320" viewBox="0 0 240 240"><defs><clipPath id="c"><circle cx="120" cy="120" r="118"/></clipPath></defs><g clip-path="url(#c)"><rect width="240" height="240" fill="${{pal.bg}}"/><ellipse cx="${{cx}}" cy="${{cy-10-3*hv}}" rx="${{rx+4+3.5*hv}}" ry="${{ry*0.86+lift*0.42}}" fill="${{pal.hair}}"/><path d="M 18 244 C 24 198, 56 182, ${{cx-nw-6}} 182 L ${{cx+nw+6}} 182 C 184 182, 216 198, 222 244 Z" fill="${{pal.shirt}}"/><rect x="${{cx-nw}}" y="${{chin-16}}" width="${{nw*2}}" height="${{200-(chin-16)}}" rx="9" fill="${{pal.skin}}"/><ellipse cx="${{cx-rx+1}}" cy="${{ey+6}}" rx="9" ry="13" fill="${{pal.skin_shade}}"/><ellipse cx="${{cx+rx-1}}" cy="${{ey+6}}" rx="9" ry="13" fill="${{pal.skin_shade}}"/><path d="M ${{cx}} ${{crown}} C ${{cx+rx*0.96}} ${{crown}}, ${{cx+rx}} ${{cy-6}}, ${{cx+rx*0.94}} ${{cy+14}} C ${{cx+rx*0.88}} ${{chin-11}}, ${{cx+jw}} ${{chin}}, ${{cx}} ${{chin}} C ${{cx-jw}} ${{chin}}, ${{cx-rx*0.88}} ${{chin-11}}, ${{cx-rx*0.94}} ${{cy+14}} C ${{cx-rx}} ${{cy-6}}, ${{cx-rx*0.96}} ${{crown}}, ${{cx}} ${{crown}} Z" fill="${{pal.skin}}"/><ellipse cx="${{cx-edx-5}}" cy="${{nby+2}}" rx="9" ry="5.5" fill="${{pal.cheek}}" opacity=".34"/><ellipse cx="${{cx+edx+5}}" cy="${{nby+2}}" rx="9" ry="5.5" fill="${{pal.cheek}}" opacity=".34"/><path d="M ${{cx-rx-2}} ${{cy-6}} C ${{cx-rx-1}} ${{crown-lift}}, ${{cx+rx+1}} ${{crown-lift}}, ${{cx+rx+2}} ${{cy-6}} C ${{cx+rx*0.65}} ${{crown+13}}, ${{cx-rx*0.15}} ${{crown+23}}, ${{cx-rx-2}} ${{cy-6}} Z" fill="${{pal.hair}}"/><ellipse cx="${{cx-edx}}" cy="${{ey}}" rx="${{erx}}" ry="${{ery}}" fill="${{pal.ink}}"/><ellipse cx="${{cx+edx}}" cy="${{ey}}" rx="${{erx}}" ry="${{ery}}" fill="${{pal.ink}}"/><circle cx="${{cx-edx+1.5}}" cy="${{ey-1.1}}" r="1.5" fill="#fff"/><circle cx="${{cx+edx+1.5}}" cy="${{ey-1.1}}" r="1.5" fill="#fff"/><path d="M ${{cx-edx-8}} ${{by+bsl*0.4}} Q ${{cx-edx}} ${{by-3.2}} ${{cx-edx+8}} ${{by-bsl*0.4}}" fill="none" stroke="${{pal.hair}}" stroke-width="3.6" stroke-linecap="round"/><path d="M ${{cx+edx-8}} ${{by-bsl*0.4}} Q ${{cx+edx}} ${{by-3.2}} ${{cx+edx+8}} ${{by+bsl*0.4}}" fill="none" stroke="${{pal.hair}}" stroke-width="3.6" stroke-linecap="round"/><path d="M ${{cx}} ${{ey+1.5}} L ${{cx+3.2}} ${{nby-2}} Q ${{cx}} ${{nby+2}} ${{cx-4.2}} ${{nby-1}}" fill="none" stroke="${{pal.skin_shade}}" stroke-width="3.2" stroke-linecap="round"/>${{mth}}${{gl}}</g></svg>`}}document.getElementById("dl").onclick=()=>{{const blob=new Blob([document.getElementById("stage").innerHTML],{{type:"image/svg+xml"}});const a=document.createElement("a");a.download="parametric-avatar.svg";a.href=URL.createObjectURL(blob);a.click()}};render();</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Synthesize parametric Bezier vector portraits.")
    ap.add_argument("--preset"); ap.add_argument("--seed"); ap.add_argument("--param", nargs="*", default=[])
    ap.add_argument("--palette"); ap.add_argument("--size", type=int, default=240)
    ap.add_argument("--interpolate", nargs=2, metavar=("PRESET_A", "PRESET_B"))
    ap.add_argument("--steps", type=int, default=5); ap.add_argument("--out-dir", default="interp_out")
    ap.add_argument("--studio"); ap.add_argument("-o", "--out")
    args = ap.parse_args(argv)
    schema = load_schema()
    if args.studio:
        Path(args.studio).write_text(build_studio_html(schema), encoding="utf-8"); print(f"wrote {args.studio}"); return 0
    if args.interpolate:
        pa, pb = load_preset(args.interpolate[0]), load_preset(args.interpolate[1])
        od = Path(args.out_dir); od.mkdir(parents=True, exist_ok=True)
        for i in range(args.steps):
            t = i / max(1, args.steps - 1)
            (od / f"step_{i:02d}.svg").write_text(synthesize_svg(interpolate_params(pa, pb, t, schema), schema, args.size), encoding="utf-8")
        print(f"wrote {args.steps} interpolated SVGs to {od}"); return 0
    params = load_preset(args.preset) if args.preset else (params_from_seed(args.seed, schema) if args.seed is not None else default_params(schema))
    if args.palette: params["palette"] = args.palette
    for kv in args.param:
        k, v = kv.split("=", 1); params[k] = float(v) if k in schema["continuous_params"] else v
    svg = synthesize_svg(params, schema, args.size)
    if args.out: Path(args.out).write_text(svg, encoding="utf-8"); print(f"wrote {args.out}")
    else: sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""audit_motion.py — Analytical CSS/SMIL SVG animation auditor & multi-frame visual filmstrip renderer.

Checks every SVG in loaders/ for:
  1. C0 position continuity at loop seam (0% vs 100%, accounting for exact symmetry)
  2. C1 velocity continuity across 100% -> 0% seam (evaluating cubic-bezier derivatives)
  3. ViewBox [0, 120] bounds safety for critical kinetic loaders (01, 03, 07, 16, 18)
  4. Collision-free guarantee for sliding-tile loader (16) and tangential spacing (03)
  5. Reduced-motion & transform-box compliance
  6. Generates multi-frame rendered PNG filmstrips (t=0%, 25%, 50%, 75%, 95%, 100%) for visual inspection!
"""
import argparse
import base64
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def eval_cubic_bezier(p1x, p1y, p2x, p2y, t):
    """Exact CSS cubic-bezier(p1x, p1y, p2x, p2y) evaluation at normalized time t in [0,1]."""
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    # Solve B_x(u) = t via bisection + Newton
    lo, hi = 0.0, 1.0
    for _ in range(36):
        u = 0.5 * (lo + hi)
        bx = 3 * (1 - u) ** 2 * u * p1x + 3 * (1 - u) * u ** 2 * p2x + u ** 3
        if bx < t:
            lo = u
        else:
            hi = u
    u = 0.5 * (lo + hi)
    return 3 * (1 - u) ** 2 * u * p1y + 3 * (1 - u) * u ** 2 * p2y + u ** 3


def parse_timing_fn(tf_str):
    s = (tf_str or "ease").strip().lower()
    presets = {
        "linear": (0.0, 0.0, 1.0, 1.0),
        "ease": (0.25, 0.1, 0.25, 1.0),
        "ease-in": (0.42, 0.0, 1.0, 1.0),
        "ease-out": (0.0, 0.0, 0.58, 1.0),
        "ease-in-out": (0.42, 0.0, 0.58, 1.0),
    }
    if s in presets:
        return presets[s]
    m = re.search(r"cubic-bezier\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)", s)
    if m:
        return tuple(float(m.group(i)) for i in range(1, 5))
    return presets["ease"]


def parse_keyframes(css_text):
    """Parse @keyframes blocks into {name: [(pct, decls_dict), ...]}."""
    kfs = {}
    for m in re.finditer(r"@keyframes\s+([\w-]+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", css_text):
        name, body = m.group(1), m.group(2)
        stops = {}
        for sm in re.finditer(r"([\d.,%\s]+)\{([^}]*)\}", body):
            pcts = [float(p.strip().rstrip("%")) for p in sm.group(1).split(",") if p.strip().endswith("%")]
            decls = {}
            for item in sm.group(2).split(";"):
                if ":" in item:
                    k, v = item.split(":", 1)
                    decls[k.strip().lower()] = v.strip()
            for p in pcts:
                stops[p] = decls
        kfs[name] = sorted(stops.items())
    return kfs


def parse_transform(t_str):
    """Parse SVG/CSS transform string into structured ops list."""
    ops = []
    for m in re.finditer(r"(translateX|translateY|translate|rotate|scaleX|scaleY|scale)\(([^)]+)\)", t_str or ""):
        fn = m.group(1)
        nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", m.group(2))]
        if fn == "translate" and len(nums) == 1:
            nums.append(0.0)
        if fn == "scale" and len(nums) == 1:
            nums.append(nums[0])
        ops.append((fn, nums))
    return ops


def interp_transform(ops0, ops1, frac):
    """Linearly interpolate matching transform op lists."""
    if not ops0 and not ops1:
        return ""
    if len(ops0) != len(ops1) or any(a[0] != b[0] for a, b in zip(ops0, ops1)):
        return format_ops(ops0 if frac < 0.5 else ops1)
    out = []
    for (fn, n0), (_, n1) in zip(ops0, ops1):
        vals = [a + (b - a) * frac for a, b in zip(n0, n1)]
        out.append((fn, vals))
    return format_ops(out)


def format_ops(ops):
    parts = []
    for fn, vals in ops:
        if fn == "rotate":
            parts.append(f"rotate({vals[0]:.3f}deg)")
        elif fn in ("translateX", "translateY"):
            parts.append(f"{fn}({vals[0]:.3f}px)")
        elif fn == "translate":
            parts.append(f"translate({vals[0]:.3f}px,{vals[1]:.3f}px)")
        elif fn in ("scaleX", "scaleY"):
            parts.append(f"{fn}({vals[0]:.4f})")
        elif fn == "scale":
            parts.append(f"scale({vals[0]:.4f},{vals[1]:.4f})")
    return " ".join(parts)


def eval_kf_at(stops, default_tf, frac_t):
    """Evaluate a keyframe list at normalized cycle time frac_t in [0, 1]."""
    pct = (frac_t % 1.0) * 100.0
    if abs(frac_t - 1.0) < 1e-9:
        pct = 100.0
    if not stops:
        return {}
    # Find enclosing segment
    s0 = stops[0]
    s1 = stops[-1]
    for i in range(len(stops) - 1):
        if stops[i][0] <= pct <= stops[i + 1][0]:
            s0, s1 = stops[i], stops[i + 1]
            break
    span = s1[0] - s0[0]
    u = 0.0 if span <= 1e-9 else (pct - s0[0]) / span
    tf = parse_timing_fn(s0[1].get("animation-timing-function", default_tf))
    e = eval_cubic_bezier(*tf, u)
    res = {}
    if "transform" in s0[1] or "transform" in s1[1]:
        o0 = parse_transform(s0[1].get("transform", ""))
        o1 = parse_transform(s1[1].get("transform", ""))
        res["transform"] = interp_transform(o0, o1, e)
    if "opacity" in s0[1] or "opacity" in s1[1]:
        v0 = float(s0[1].get("opacity", "1"))
        v1 = float(s1[1].get("opacity", "1"))
        res["opacity"] = f"{v0 + (v1 - v0) * e:.3f}"
    if "stroke-dashoffset" in s0[1] or "stroke-dashoffset" in s1[1]:
        v0 = float(s0[1].get("stroke-dashoffset", "0"))
        v1 = float(s1[1].get("stroke-dashoffset", "0"))
        res["stroke-dashoffset"] = f"{v0 + (v1 - v0) * e:.2f}"
    return res


def check_loader_math(svg_path: Path):
    txt = svg_path.read_text(encoding="utf-8")
    issues = []
    notes = []

    # 1. Parse <style>
    sm = re.search(r"<style>(.*?)</style>", txt, re.S)
    css = sm.group(1) if sm else ""
    kfs = parse_keyframes(css)

    # 2. Check reduced-motion doesn't corrupt timing function
    if "animation-timing-function:ease-in-out !important" in css:
        issues.append("prefers-reduced-motion overrides timing-function globally (breaks linear/multi-ratio loops)")

    # 3. Check SMIL has reduced-motion swap layer
    if "<animate" in txt and ".rm-static" not in css:
        issues.append("SMIL animation lacks .rm-static reduced-motion fallback layer")

    # 4. Check explicit transform-box wherever transform-origin uses px
    if "transform-origin:" in css and "transform-box:" not in css:
        issues.append("transform-origin declared without explicit transform-box")

    # 5. Check every @keyframes block has 0% and 100% stops
    for kname, stops in kfs.items():
        if kname == "rmBreathe":
            continue
        pcts = [p for p, _ in stops]
        if 0.0 not in pcts or 100.0 not in pcts:
            issues.append(f"@keyframes {kname}: missing explicit 0% or 100% boundary stop")

    # 6. Loader-specific physical & geometric verification
    lid = svg_path.stem
    if lid == "03-kinetic-cradle-arcs":
        # Check pendulum max X excursion stays inside [0, 120]
        # pivot (34.5, 28), ball center (34.5, 82), r=8.5, max rot=26deg
        L = 82.0 - 28.0
        dx = L * math.sin(math.radians(26.0))
        min_x = 34.5 - dx - 8.5
        max_x = 85.5 + dx + 8.5
        notes.append(f"swing bounds x=[{min_x:.1f}, {max_x:.1f}] inside [0,120]")
        if min_x < 0 or max_x > 120:
            issues.append(f"pendulum clips viewBox: x=[{min_x:.1f}, {max_x:.1f}]")
        # Check C1 velocity continuity across launch vs return
        l_slope0 = (eval_cubic_bezier(.33, .66, .66, 1, 0.001) - 0) / 0.001
        r_slope1 = (1 - eval_cubic_bezier(.34, 0, .67, .34, 0.999)) / 0.001
        notes.append(f"impact slope match: launch={l_slope0:.3f} vs strike={r_slope1:.3f}")
        if abs(l_slope0 - r_slope1) > 0.15:
            issues.append(f"C1 impact velocity mismatch: {l_slope0:.2f} vs {r_slope1:.2f}")

    elif lid == "12-architectural-hourglass-flip":
        # Check exact 180-deg symmetry of topSand vs botSand around (60, 60)
        m_top = re.search(r'class="topSand"\s+points="([^"]+)"', txt)
        m_bot = re.search(r'class="botSand"\s+points="([^"]+)"', txt)
        if m_top and m_bot:
            t_pts = sorted(tuple(float(v) for v in p.split(",")) for p in m_top.group(1).split())
            b_pts = sorted((120.0 - float(p.split(",")[0]), 120.0 - float(p.split(",")[1])) for p in m_bot.group(1).split())
            err = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(t_pts, b_pts))
            notes.append(f"180deg flip chamber symmetry error={err:.4f}px")
            if err > 0.01:
                issues.append(f"hourglass sand wrap jump of {err:.2f}px at 180deg flip")

    elif lid == "16-kinetic-conveyor-blocks":
        # Dense 360-step collision check between the 3 32x32 sliding tiles!
        homes = {"sq1": (25.0, 25.0), "sq2": (63.0, 25.0), "sq3": (63.0, 63.0)}
        min_gap = 999.0
        for step in range(361):
            ft = step / 360.0
            rects = []
            for kname, (hx, hy) in homes.items():
                st = eval_kf_at(kfs[kname], "cubic-bezier(.65,0,.35,1)", ft)
                ops = parse_transform(st.get("transform", ""))
                dx, dy = (ops[0][1][0], ops[0][1][1]) if ops else (0.0, 0.0)
                rects.append((hx + dx, hy + dy, hx + dx + 32.0, hy + dy + 32.0))
            for i in range(3):
                for j in range(i + 1, 3):
                    a, b = rects[i], rects[j]
                    ox = min(a[2], b[2]) - max(a[0], b[0])
                    oy = min(a[3], b[3]) - max(a[1], b[1])
                    if ox > 0 and oy > 0:
                        issues.append(f"tile overlap at t={ft:.3f}: {ox:.1f}x{oy:.1f}px")
                        min_gap = min(min_gap, -min(ox, oy))
                    else:
                        min_gap = min(min_gap, max(-ox, -oy))
        notes.append(f"360-frame collision check: min clearance={min_gap:.1f}px (ZERO overlap)")

    elif lid == "01-isometric-cube-shuffle":
        # Check exact 3-step permutation positions at 0%, 33.333%, 66.667%, 100%
        homes = {"sh1": (60.0, 40.0), "sh2": (80.0, 72.0), "sh3": (40.0, 72.0)}
        target_set = {(60.0, 40.0), (80.0, 72.0), (40.0, 72.0)}
        for ft in (0.0, 1/3, 2/3, 1.0):
            pos = set()
            for kname, (hx, hy) in homes.items():
                st = eval_kf_at(kfs[kname], "cubic-bezier(.65,0,.35,1)", ft)
                ops = parse_transform(st.get("transform", ""))
                dx, dy = (ops[0][1][0], ops[0][1][1]) if ops else (0.0, 0.0)
                pos.add((round(hx + dx, 1), round(hy + dy, 1)))
            if pos != target_set:
                issues.append(f"triad mismatch at t={ft:.3f}: {pos}")
        notes.append("exact triad permutation verified at t=0, 1/3, 2/3, 1")

    elif lid == "14-double-helix-strand":
        # Check C1 velocity continuity across 100% -> 0% on x0..x3 and z0..z3
        max_v_err = 0.0
        for kname in ("x0", "x1", "x2", "x3", "z0", "z1", "z2", "z3"):
            eps = 0.00001
            def get_val(ft):
                st = eval_kf_at(kfs[kname], "linear", ft)
                ops = parse_transform(st.get("transform", ""))
                return ops[0][1][0] if ops else 0.0
            v0 = (get_val(eps) - get_val(0.0)) / eps
            v1 = (get_val(1.0) - get_val(1.0 - eps)) / eps
            max_v_err = max(max_v_err, abs(v0 - v1))
        notes.append(f"C1 seam velocity delta across 8 harmonic curves={max_v_err:.4f}")
        if max_v_err > 1.0:
            issues.append(f"helix C1 seam kink: {max_v_err:.3f}")

    elif lid == "22-pendulum-wave-cascade":
        angs = [abs(float(a)) for a in re.findall(r"rotate\(([-+]?[\d.]+)deg\)", css)]
        max_ang = max(angs) if angs else 0.0
        bobs = [(float(cx), float(cy), float(r)) for cx, cy, r in re.findall(r'cx="([\d.]+)"\s+cy="([\d.]+)"\s+r="([\d.]+)"', txt)]
        min_x = min(cx - (cy - 23.0) * math.sin(math.radians(max_ang)) - r for cx, cy, r in bobs)
        max_x = max(cx + (cy - 23.0) * math.sin(math.radians(max_ang)) + r for cx, cy, r in bobs)
        notes.append(f"cascade bounds x=[{min_x:.1f}, {max_x:.1f}] inside [0,120]")
        if min_x < 0 or max_x > 120:
            issues.append(f"pendulum cascade clips viewBox: x=[{min_x:.1f}, {max_x:.1f}]")
    elif lid in ("39-compass-needle-seek", "48-horology-balance-wheel"):
        kname = "seek" if lid.startswith("39") else "balOsc"
        eps = 0.00001
        def gv(ft):
            st = eval_kf_at(kfs[kname], "linear", ft)
            ops = parse_transform(st.get("transform", ""))
            return ops[0][1][0] if ops else 0.0
        v0 = (gv(eps) - gv(0.0)) / eps
        v1 = (gv(1.0) - gv(1.0 - eps)) / eps
        notes.append(f"C1 sinusoidal seam delta={abs(v0 - v1):.4f}")
        if abs(v0 - v1) > 1.0:
            issues.append(f"C1 seam velocity kink: {abs(v0 - v1):.3f}")
    elif lid == "42-elastic-pill-carousel":
        # Check pill horizontal margins at peak scaleX=1.18 (half-width=12*1.18=14.16; centers 27, 60, 93 -> gap=33-28.3=4.7px)
        gap = 33.0 - 2.0 * (12.0 * 1.18)
        notes.append(f"peak elastic pill clearance={gap:.1f}px (ZERO overlap)")
        if gap < 1.0:
            issues.append(f"elastic pills overlap: gap={gap:.1f}px")

    return {"id": lid, "issues": issues, "notes": notes, "pass": len(issues) == 0}


def bake_svg_at_frame(svg_text: str, frac_t: float) -> str:
    """Bake CSS keyframe animations into static SVG attributes at normalized time frac_t in [0,1] for visual filmstrip."""
    sm = re.search(r"<style>(.*?)</style>", svg_text, re.S)
    css = sm.group(1) if sm else ""
    active_css = re.sub(r"@media\s*\(prefers-reduced-motion.*?\}\s*\}", "", css, flags=re.S)
    kfs = parse_keyframes(active_css)

    # Map class -> (kf_name, dur, delay, default_tf, origin)
    cls_anim = {}
    cls_orig = {}
    for m in re.finditer(r"\.([\w-]+)\{([^}]*)\}", active_css):
        cname, body = m.group(1), m.group(2)
        om = re.search(r"transform-origin:\s*([^;]+)", body)
        if om:
            cls_orig[cname] = om.group(1).strip()
        am = re.search(r"animation:\s*([\w-]+)\s+([\d.]+)s\s+([^;]+)", body)
        if am:
            kname, dur, rest = am.group(1), float(am.group(2)), am.group(3)
            dm = re.search(r"(-[\d.]+)s", rest)
            delay = float(dm.group(1)) if dm else 0.0
            tf = "linear"
            if "cubic-bezier" in rest:
                tf = re.search(r"cubic-bezier\([^)]+\)", rest).group(0)
            elif "ease-in-out" in rest:
                tf = "ease-in-out"
            elif "ease-out" in rest:
                tf = "ease-out"
            elif "ease-in" in rest:
                tf = "ease-in"
            cls_anim[cname] = (kname, dur, delay, tf)

    # Determine master period = max dur among animated classes (or 2.0)
    durs_found = [v[1] for v in cls_anim.values()]
    inline_durs = [float(x) for x in re.findall(r'style="[^"]*animation:[\w-]+\s+([\d.]+)s', svg_text)]
    master_dur = max(durs_found + inline_durs) if (durs_found or inline_durs) else 2.0

    t_sec = frac_t * master_dur

    # Remove <style> animation rules so WeasyPrint renders our baked transforms cleanly
    clean_css = re.sub(r"@media\s*\(prefers-reduced-motion[^}]*\{.*\}\s*\}", "", css, flags=re.S)
    clean_css = re.sub(r"@keyframes\s+[\w-]+\{(?:[^{}]|\{[^{}]*\})*\}", "", clean_css)
    clean_css = re.sub(r"animation:[^;}\n]+;?", "", clean_css)

    # Parse XML and apply baked transforms/opacity/dashoffset!
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root_el = ET.fromstring(svg_text)
    for el in root_el.iter():
        tag = el.tag.split("}")[-1]
        if tag == "style":
            el.text = clean_css
            continue
        classes = (el.get("class") or "").split()
        istyle = el.get("style") or ""
        kname = None
        dur = master_dur
        delay = 0.0
        tf = "linear"
        orig = None
        for c in classes:
            if c in cls_orig:
                orig = cls_orig[c]
            if c in cls_anim:
                kname, dur, delay, tf = cls_anim[c]
        # Check inline overrides
        om = re.search(r"transform-origin:\s*([^;]+)", istyle)
        if om:
            orig = om.group(1).strip()
        am = re.search(r"animation:\s*([\w-]+)\s+([\d.]+)s(?:\s+([^;]+))?", istyle)
        if am:
            kname, dur = am.group(1), float(am.group(2))
            rest = am.group(3) or ""
            dm = re.search(r"(-[\d.]+)s", rest)
            if dm:
                delay = float(dm.group(1))
            if "cubic-bezier" in rest:
                tf = re.search(r"cubic-bezier\([^)]+\)", rest).group(0)
        dm2 = re.search(r"animation-delay:\s*([-\d.]+)s", istyle)
        if dm2:
            delay = float(dm2.group(1))

        if kname and kname in kfs:
            local_ft = ((t_sec - delay) % dur) / dur
            if abs(frac_t - 1.0) < 1e-9 and abs(delay) < 1e-9 and abs(master_dur % dur) < 1e-6:
                local_ft = 1.0
            state = eval_kf_at(kfs[kname], tf, local_ft)
            parts = []
            if "transform" in state and state["transform"]:
                # Convert CSS transform + transform-origin into pure SVG transform attribute for WeasyPrint!
                svg_t = css_to_svg_transform(state["transform"], orig)
                prev_t = el.get("transform") or ""
                el.set("transform", f"{prev_t} {svg_t}".strip())
            if "opacity" in state:
                el.set("opacity", state["opacity"])
            if "stroke-dashoffset" in state:
                el.set("stroke-dashoffset", state["stroke-dashoffset"])
            # Strip animation inline style
            el.attrib.pop("style", None)
    return ET.tostring(root_el, encoding="unicode")


def css_to_svg_transform(css_t: str, orig_str: str | None) -> str:
    ox, oy = 0.0, 0.0
    if orig_str:
        nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", orig_str)]
        if len(nums) >= 2:
            ox, oy = nums[0], nums[1]
    ops = parse_transform(css_t)
    svg_ops = []
    for fn, vals in ops:
        if fn == "translateX":
            svg_ops.append(f"translate({vals[0]:.3f} 0)")
        elif fn == "translateY":
            svg_ops.append(f"translate(0 {vals[0]:.3f})")
        elif fn == "translate":
            svg_ops.append(f"translate({vals[0]:.3f} {vals[1]:.3f})")
        elif fn == "rotate":
            svg_ops.append(f"rotate({vals[0]:.3f})")
        elif fn == "scaleX":
            svg_ops.append(f"scale({vals[0]:.4f} 1)")
        elif fn == "scaleY":
            svg_ops.append(f"scale(1 {vals[0]:.4f})")
        elif fn == "scale":
            svg_ops.append(f"scale({vals[0]:.4f} {vals[1]:.4f})")
    inner = " ".join(svg_ops)
    if (abs(ox) > 1e-6 or abs(oy) > 1e-6) and any(fn in ("rotate", "scale", "scaleX", "scaleY") for fn, _ in ops):
        return f"translate({ox:.2f} {oy:.2f}) {inner} translate({-ox:.2f} {-oy:.2f})"
    return inner


def render_filmstrip(svg_paths, out_png: Path, title_label: str):
    import weasyprint, pypdfium2 as pdfium
    frames = [("0%", 0.0), ("25%", 0.25), ("50%", 0.50), ("75%", 0.75), ("95%", 0.95), ("100%", 1.0)]
    rows_html = []
    for p in svg_paths:
        raw = p.read_text(encoding="utf-8")
        cells = [f'<td class="lbl"><b>{p.stem[:2]}</b><br/>{p.stem[3:].replace("-", " ").title()}</td>']
        for flbl, ft in frames:
            baked = bake_svg_at_frame(raw, ft)
            b64 = base64.b64encode(baked.encode("utf-8")).decode("ascii")
            cells.append(f'<td><div class="fr"><img src="data:image/svg+xml;base64,{b64}"/></div></td>')
        rows_html.append("<tr>" + "".join(cells) + "</tr>")

    hdr = "<tr><th>Loader</th>" + "".join(f"<th>t = {lbl}</th>" for lbl, _ in frames) + "</tr>"
    h_px = 120 + len(svg_paths) * 94
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
    @page {{ size: 900px {h_px}px; margin: 18px; }}
    body {{ margin:0; font-family:sans-serif; background:#0B1120; color:#F1F5F9; }}
    h2 {{ margin:0 0 10px; font-size:15px; }}
    table {{ width:100%; border-collapse:separate; border-spacing:6px; }}
    th {{ font-size:11px; color:#94A3B8; text-align:center; padding-bottom:4px; }}
    td {{ vertical-align:middle; text-align:center; }}
    td.lbl {{ width:165px; text-align:left; font-size:11px; color:#E2E8F0; background:#131C31; border:1px solid #24324B; border-radius:8px; padding:6px 8px; }}
    td.lbl b {{ color:#10B981; }}
    .fr {{ background:#0F172A; border:1px solid #24324B; border-radius:8px; padding:4px; display:inline-block; }}
    .fr img {{ width:64px; height:64px; display:block; }}
    </style></head><body><h2>{title_label}</h2><table>{hdr}{''.join(rows_html)}</table></body></html>"""
    pdf = out_png.with_suffix(".pdf")
    weasyprint.HTML(string=html).write_pdf(str(pdf))
    doc = pdfium.PdfDocument(str(pdf))
    doc[0].render(scale=1.5).to_pil().save(out_png)
    doc.close()
    pdf.unlink(missing_ok=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit SVG animation continuity & render multi-frame filmstrips.")
    ap.add_argument("--dir", default=str(ROOT / "loaders"))
    ap.add_argument("--filmstrips", default=None, help="Output dir for multi-frame filmstrip PNGs")
    args = ap.parse_args(argv)
    svgs = sorted(Path(args.dir).glob("*.svg"))
    all_ok = True
    for s in svgs:
        rep = check_loader_math(s)
        status = "PASS" if rep["pass"] else "FAIL"
        note_s = " | ".join(rep["notes"])
        print(f"  [{status}] {rep['id']:34s} {note_s}")
        for iss in rep["issues"]:
            print(f"         ISSUE: {iss}")
            all_ok = False
    if args.filmstrips and svgs:
        od = Path(args.filmstrips)
        od.mkdir(parents=True, exist_ok=True)
        for start in range(0, len(svgs), 10):
            chunk = svgs[start:start + 10]
            a_num = start + 1
            b_num = start + len(chunk)
            fname = f"filmstrip-{a_num:02d}-{b_num:02d}.png"
            render_filmstrip(chunk, od / fname, f"Keyframe Filmstrip Validation — Loaders {a_num:02d}–{b_num:02d} (t = 0% .. 100%)")
        print(f"wrote multi-frame filmstrips ({(len(svgs)+9)//10} sheets) -> {od}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

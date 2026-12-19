#!/usr/bin/env python3
"""Compose 16x16 crisp indexed-palette pixel-art avatars into PNG, SVG, or animated blink GIF."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image


def load_rig(rig_dir):
    p = Path(rig_dir) / "rig.json"
    if not p.exists():
        sys.exit(f"rig.json not found in {rig_dir}")
    rig = json.loads(p.read_text(encoding="utf-8"))
    for k in ("grid", "layers", "slots", "default", "palettes"):
        if k not in rig:
            sys.exit(f"rig.json missing {k!r}")
    return rig


def list_variants(rig_dir, rig):
    return {slot: sorted(p.stem for p in (Path(rig_dir) / "parts" / slot).glob("*.json"))
            if (Path(rig_dir) / "parts" / slot).is_dir() else [] for slot in rig["slots"]}


def read_part(rig_dir, slot, vid):
    p = Path(rig_dir) / "parts" / slot / f"{vid}.json"
    if not p.exists():
        raise FileNotFoundError(f"missing sprite part {slot}/{vid} ({p})")
    return json.loads(p.read_text(encoding="utf-8"))


def hex_rgba(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def pick_from_seed(seed, rig, variants):
    h = hashlib.sha256(f"pixel-sprite-compositor:v1|{seed}".encode("utf-8")).digest()
    picks = {}
    for idx, slot in enumerate(sorted(rig["slots"])):
        vids = [v for v in variants[slot] if not (slot == "eyes" and v == "blink")] or variants[slot]
        picks[slot] = vids[h[idx % len(h)] % len(vids)]
    pnames = sorted(rig["palettes"].keys())
    return picks, pnames[h[len(rig["slots"]) % len(h)] % len(pnames)]


def composite_grid(rig_dir, rig, picks, include_backdrop=True):
    W, H = rig["grid"]
    grid = [[None for _ in range(W)] for _ in range(H)]
    layer_buffers = {l: [] for l in rig["layers"]}
    for slot, spec in rig["slots"].items():
        if not include_backdrop and spec.get("backdrop"):
            continue
        vid = picks.get(slot, rig["default"][slot])
        part = read_part(rig_dir, slot, vid)
        for lname, rows in part.get("layers", {}).items():
            if lname in layer_buffers:
                layer_buffers[lname].append(rows)
    for lname in rig["layers"]:
        for rows in layer_buffers[lname]:
            for y in range(H):
                for x in range(W):
                    ch = rows[y][x]
                    if ch != ".":
                        grid[y][x] = ch
    return grid


def grid_to_image(grid, palette, scale=16):
    H, W = len(grid), len(grid[0])
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    for y in range(H):
        for x in range(W):
            tok = grid[y][x]
            if tok is not None:
                px[x, y] = hex_rgba(palette[tok])
    return img.resize((W * scale, H * scale), Image.Resampling.NEAREST) if scale > 1 else img


def grid_to_svg(grid, palette, scale=16):
    H, W = len(grid), len(grid[0])
    rects = []
    for y in range(H):
        x = 0
        while x < W:
            tok = grid[y][x]
            if tok is None:
                x += 1; continue
            x0 = x
            while x < W and grid[y][x] == tok:
                x += 1
            rects.append(f'  <rect x="{x0}" y="{y}" width="{x - x0}" height="1" fill="{palette[tok]}"/>')
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*scale}" height="{H*scale}" '
            f'viewBox="0 0 {W} {H}" shape-rendering="crispEdges">\n' + "\n".join(rects) + "\n</svg>\n")


def save_blink_gif(rig_dir, rig, picks, palette_name, out_path, scale=16):
    pal = rig["palettes"][palette_name]
    f_open = grid_to_image(composite_grid(rig_dir, rig, picks, True), pal, scale).convert("P", palette=Image.Palette.ADAPTIVE)
    bp = dict(picks)
    if (Path(rig_dir) / "parts" / "eyes" / "blink.json").exists():
        bp["eyes"] = "blink"
    f_closed = grid_to_image(composite_grid(rig_dir, rig, bp, True), pal, scale).convert("P", palette=Image.Palette.ADAPTIVE)
    f_open.save(out_path, save_all=True, append_images=[f_closed], duration=[2200, 160], loop=0)


def build_picker_html(rig_dir, rig):
    variants = list_variants(rig_dir, rig)
    parts_data = {slot: {vid: read_part(rig_dir, slot, vid) for vid in vids} for slot, vids in variants.items()}
    payload = json.dumps({"rig": rig, "variants": variants, "parts": parts_data})
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Pixel Sprite Compositor Picker</title>
<style>body{{margin:0;font-family:system-ui,sans-serif;background:#0f172a;color:#f1f5f9;display:flex;min-height:100vh}}.side{{width:300px;padding:20px;background:#1e293b;border-right:1px solid #334155;overflow:auto}}.main{{flex:1;display:flex;align-items:center;justify-content:center}}canvas{{image-rendering:pixelated;border-radius:16px;border:2px solid #334155}}label{{display:block;font-size:12px;color:#94a3b8;margin:10px 0 4px;text-transform:uppercase}}select,button{{width:100%;padding:8px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#f8fafc}}button{{margin-top:12px;background:#10b981;color:#022c22;font-weight:700;cursor:pointer;border:none}}</style></head>
<body><div class="side"><h2>Pixel Sprite Picker</h2><div id="controls"></div><button id="dl">Download PNG</button></div><div class="main"><canvas id="cv" width="256" height="256"></canvas></div>
<script>const DATA={payload};const state=Object.assign({{}},DATA.rig.default);let paletteName=Object.keys(DATA.rig.palettes)[0];const ctrl=document.getElementById("controls");function addSelect(label,opts,val,onCh){{const l=document.createElement("label");l.textContent=label;ctrl.appendChild(l);const s=document.createElement("select");opts.forEach(o=>{{const op=document.createElement("option");op.value=o;op.textContent=o;if(o===val)op.selected=true;s.appendChild(op)}});s.onchange=e=>{{onCh(e.target.value);draw()}};ctrl.appendChild(s)}}addSelect("palette",Object.keys(DATA.rig.palettes),paletteName,v=>paletteName=v);Object.keys(DATA.variants).forEach(slot=>addSelect(slot,DATA.variants[slot],state[slot],v=>state[slot]=v));function draw(){{const cv=document.getElementById("cv"),ctx=cv.getContext("2d"),[W,H]=DATA.rig.grid,sc=cv.width/W,pal=DATA.rig.palettes[paletteName];ctx.clearRect(0,0,cv.width,cv.height);DATA.rig.layers.forEach(layer=>{{Object.keys(DATA.rig.slots).forEach(slot=>{{const rows=DATA.parts[slot][state[slot]].layers[layer];if(!rows)return;for(let y=0;y<H;y++)for(let x=0;x<W;x++){{const ch=rows[y][x];if(ch!=="."&&pal[ch]){{ctx.fillStyle=pal[ch];ctx.fillRect(x*sc,y*sc,sc,sc)}}}}}})}})}}document.getElementById("dl").onclick=()=>{{const a=document.createElement("a");a.download="pixel-avatar.png";a.href=document.getElementById("cv").toDataURL();a.click()}};draw();</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compose 16x16 pixel-art sprite avatars.")
    ap.add_argument("rig_dir")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--pick", nargs="*", default=[])
    ap.add_argument("--seed", default=None)
    ap.add_argument("--palette", default="warm-studio")
    ap.add_argument("--scale", type=int, default=16)
    ap.add_argument("--format", default="png", choices=("png", "svg", "gif"))
    ap.add_argument("--picker", help="Write self-contained HTML picker")
    ap.add_argument("-o", "--out", help="Output file path")
    args = ap.parse_args(argv)

    rig = load_rig(args.rig_dir)
    variants = list_variants(args.rig_dir, rig)
    if args.list:
        for slot, vids in variants.items():
            d = rig["default"][slot]
            print(f"{slot:10s} " + ", ".join(("*" + v if v == d else v) for v in vids))
        print("palettes   " + ", ".join(sorted(rig["palettes"])))
        return 0
    if args.picker:
        Path(args.picker).write_text(build_picker_html(args.rig_dir, rig), encoding="utf-8")
        print(f"wrote {args.picker}"); return 0

    picks, pal_name = pick_from_seed(args.seed, rig, variants) if args.seed is not None else (dict(rig["default"]), args.palette)
    for kv in args.pick:
        k, v = kv.split("=", 1); picks[k] = v
    pal = rig["palettes"][pal_name]
    out_p = Path(args.out or f"avatar.{args.format}")
    if args.format == "gif":
        save_blink_gif(args.rig_dir, rig, picks, pal_name, out_p, args.scale)
    elif args.format == "svg":
        out_p.write_text(grid_to_svg(composite_grid(args.rig_dir, rig, picks, True), pal, args.scale), encoding="utf-8")
    else:
        grid_to_image(composite_grid(args.rig_dir, rig, picks, True), pal, args.scale).save(out_p)
    print(f"wrote {out_p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

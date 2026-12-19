#!/usr/bin/env python3
"""Verify pixel-sprite-compositor parts: schema/tokens, envelope isolation, connectivity, sharpness, combos."""
import argparse
import json
import random
import sys
from pathlib import Path
import numpy as np
import scipy.ndimage as ndi
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
from compose import composite_grid, grid_to_image, hex_rgba, list_variants, load_rig, read_part, save_blink_gif  # noqa: E402


def lint_parts(rig_dir, rig, variants):
    errors = []
    W, H = rig["grid"]
    valid_tokens = {k for pal in rig["palettes"].values() for k in pal}
    for slot, vids in variants.items():
        if not vids:
            errors.append(f"{slot}: no parts found")
        allowed = set(rig["slots"][slot]["layers"])
        for vid in vids:
            tag = f"{slot}/{vid}"
            try:
                part = read_part(rig_dir, slot, vid)
            except Exception as e:
                errors.append(f"{tag}: failed to load ({e})"); continue
            layers = part.get("layers", {})
            extra = set(layers) - allowed
            if extra:
                errors.append(f"{tag}: paints unowned layer(s) {sorted(extra)}")
            for lname, rows in layers.items():
                if len(rows) != H or any(len(r) != W for r in rows):
                    errors.append(f"{tag}: layer {lname!r} is not {W}x{H}"); continue
                bad = {ch for r in rows for ch in r if ch != "." and ch not in valid_tokens}
                if bad:
                    errors.append(f"{tag}: undeclared palette token(s) {sorted(bad)}")
    return errors


def count_pieces(grid):
    arr = np.array([[0 if c is None else 1 for c in row] for row in grid], dtype=np.uint8)
    _, n = ndi.label(arr)
    return int(n)


def diff_bbox(g1, g2):
    xs, ys = [], []
    for y in range(len(g1)):
        for x in range(len(g1[0])):
            if g1[y][x] != g2[y][x]:
                xs.append(x); ys.append(y)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1] if xs else None


def verify_sharpness(img, palette):
    allowed = {hex_rgba(c) for c in palette.values()} | {(0, 0, 0, 0)}
    uniq = {tuple(int(v) for v in px) for px in np.asarray(img).reshape(-1, 4)}
    return len(uniq - allowed) == 0


def make_sheet(items, out_path, cols=5, tile=144):
    rows = max(1, (len(items) + cols - 1) // cols)
    pad, lh = 14, 24
    canvas = Image.new("RGB", (cols * (tile + pad) + pad, rows * (tile + lh + pad) + pad), (248, 250, 252))
    draw = ImageDraw.Draw(canvas)
    for idx, (label, img, ok) in enumerate(items):
        r, c = divmod(idx, cols)
        x, y = pad + c * (tile + pad), pad + r * (tile + lh + pad)
        canvas.paste(img.resize((tile, tile), Image.Resampling.NEAREST).convert("RGB"), (x, y))
        draw.rectangle([x - 1, y - 1, x + tile, y + tile], outline=(220, 38, 38) if not ok else (203, 213, 225), width=2 if not ok else 1)
        draw.text((x + 2, y + tile + 5), label[:20], fill=(15, 23, 42))
    canvas.save(out_path)


def verify_rig(rig_dir, combos=8, seed=1, out_dir=None):
    rig = load_rig(rig_dir)
    variants = list_variants(rig_dir, rig)
    errors = lint_parts(rig_dir, rig, variants)
    default = dict(rig["default"])
    pal_names = sorted(rig["palettes"].keys())
    default_pal = rig["palettes"][pal_names[0]]

    if not errors:
        base_full = composite_grid(rig_dir, rig, default, True)
        base_sil = composite_grid(rig_dir, rig, default, False)
        if count_pieces(base_sil) != 1:
            errors.append(f"default: silhouette has {count_pieces(base_sil)} pieces (want 1)")
        base_img = grid_to_image(base_full, default_pal, scale=12)
        if not verify_sharpness(base_img, default_pal):
            errors.append("default: upscaled PNG contains off-palette pixels")

        var_tiles = [("default", base_img, True)]
        for slot, vids in variants.items():
            env = rig["slots"][slot]["envelope"]
            for vid in vids:
                if vid == default[slot]:
                    continue
                tag = f"{slot}/{vid}"
                p = dict(default); p[slot] = vid
                g_full = composite_grid(rig_dir, rig, p, True)
                g_sil = composite_grid(rig_dir, rig, p, False)
                ok = True
                bb = diff_bbox(base_full, g_full)
                if bb is not None and not rig["slots"][slot].get("backdrop"):
                    if bb[0] < env[0] or bb[1] < env[1] or bb[2] > env[2] or bb[3] > env[3]:
                        errors.append(f"{tag}: isolation violation: changed bbox {bb} exceeds envelope {env}"); ok = False
                if count_pieces(g_sil) != 1:
                    errors.append(f"{tag}: connectivity violation: {count_pieces(g_sil)} pieces (want 1)"); ok = False
                var_tiles.append((tag, grid_to_image(g_full, default_pal, scale=12), ok))

        rng = random.Random(seed)
        combo_tiles = []
        for ci in range(combos):
            picks = {s: rng.choice([v for v in vids if not (s == "eyes" and v == "blink")] or vids) for s, vids in variants.items()}
            pname = pal_names[ci % len(pal_names)]
            g_full = composite_grid(rig_dir, rig, picks, True)
            g_sil = composite_grid(rig_dir, rig, picks, False)
            ok = count_pieces(g_sil) == 1
            if not ok:
                errors.append(f"combo-{ci+1}: disconnected silhouette ({count_pieces(g_sil)} pieces)")
            img = grid_to_image(g_full, rig["palettes"][pname], scale=12)
            if not verify_sharpness(img, rig["palettes"][pname]):
                errors.append(f"combo-{ci+1}: sharpness/palette purity failure"); ok = False
            combo_tiles.append((f"#{ci+1} {pname}", img, ok))

        if out_dir:
            od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
            make_sheet(var_tiles, od / "sample-variants-sheet.png", cols=5)
            make_sheet(combo_tiles, od / "sample-combos-sheet.png", cols=4)
            save_blink_gif(rig_dir, rig, default, pal_names[0], od / "sample-blink.gif", scale=16)

    report = {"errors": errors, "pass": len(errors) == 0}
    if out_dir:
        od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
        (od / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("rig_dir")
    ap.add_argument("--combos", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    rep = verify_rig(args.rig_dir, args.combos, args.seed, args.out)
    print(f"result: {'PASS' if rep['pass'] else 'FAIL'} ({len(rep['errors'])} error(s))")
    for e in rep["errors"]:
        print("  ERROR:", e)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

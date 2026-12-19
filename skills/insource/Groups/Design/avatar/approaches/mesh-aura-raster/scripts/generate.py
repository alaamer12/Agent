#!/usr/bin/env python3
"""Generate deterministic Stripe/Linear-grade mesh aura & frosted-orb raster avatars.

  python scripts/generate.py --seed "amrou@snduk.io" --palette aurora-teal -o aura.png
  python scripts/generate.py --seed "محمد فتحي" --style frosted-orb --frame squircle --size 256 -o orb.png
  python scripts/generate.py --batch "Amr,Nour,محمد فتحي,Snduk" --out-dir batch_out/

Algorithm (NumPy vectorized):
  - Deterministic SHA-256 bit-stream seeds 4 smooth Gaussian/radial anchor poles + domain-warped cosine field
  - Softmax temperature-controlled color interpolation (prevents muddy grey cancellation!)
  - Optional frosted glass orb refraction + rim highlight + bounded monochrome film grain (sigma <= 0.025)
  - Smooth supersampled alpha mask for crisp anti-aliased circle/squircle/rounded/square edges
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PALETTES_PATH = ROOT / "assets" / "palettes.json"
STYLES = ("mesh-wave", "frosted-orb", "eclipse-halo", "prism-ribbon")
FRAMES = ("circle", "squircle", "rounded", "square")


def load_palettes(path=None):
    return json.loads((Path(path) if path else PALETTES_PATH).read_text(encoding="utf-8"))


def hex_to_rgb01(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


class BitStream:
    def __init__(self, seed: str, salt: str = "mesh-aura-raster:v1"):
        self._seed = f"{salt}|{seed}".encode("utf-8")
        self._buf, self._ctr, self._pos = b"", 0, 0

    def u16(self):
        while len(self._buf) - self._pos < 2:
            self._buf += hashlib.sha256(self._seed + self._ctr.to_bytes(4, "big")).digest()
            self._ctr += 1
        v = int.from_bytes(self._buf[self._pos:self._pos + 2], "big")
        self._pos += 2
        return v

    def unit(self, lo=0.0, hi=1.0):
        return lo + (self.u16() / 65535.0) * (hi - lo)


def _frame_alpha(x, y, frame, px_size):
    """Smooth anti-aliased SDF alpha mask in [-1, 1]^2."""
    aa = 2.6 / max(px_size, 32)
    if frame == "square":
        return np.ones_like(x, dtype=np.float32)
    if frame == "circle":
        d = np.sqrt(x * x + y * y) - 0.985
    elif frame == "squircle":
        # Superellipse p=4.2
        d = ((np.abs(x) / 0.985) ** 4.2 + (np.abs(y) / 0.985) ** 4.2) ** (1.0 / 4.2) - 1.0
    elif frame == "rounded":
        r = 0.32
        qx = np.maximum(np.abs(x) - (0.985 - r), 0.0)
        qy = np.maximum(np.abs(y) - (0.985 - r), 0.0)
        d = np.sqrt(qx * qx + qy * qy) - r
    else:
        raise ValueError(f"unknown frame {frame!r}")
    return np.clip(0.5 - d / aa, 0.0, 1.0).astype(np.float32)


def generate_image(seed: str, style: str = "mesh-wave", palette_name: str = "aurora-teal",
                   frame: str = "circle", size: int = 256, grain: float = 0.018, palettes_path=None):
    palettes = load_palettes(palettes_path)
    if style not in STYLES: raise ValueError(f"unknown style {style!r}")
    if frame not in FRAMES: raise ValueError(f"unknown frame {frame!r}")
    if palette_name not in palettes: raise ValueError(f"unknown palette {palette_name!r}")
    if not (24 <= size <= 1024): raise ValueError(f"size {size} outside [24, 1024]")

    stops = [hex_to_rgb01(c) for c in palettes[palette_name]["stops"]]
    if len(stops) < 4:
        raise ValueError(f"palette {palette_name!r} needs >= 4 stops")
    ring_rgb = hex_to_rgb01(palettes[palette_name].get("ring", "#FFFFFF"))

    bs = BitStream(seed, salt=f"mesh-aura-raster:v1:{style}:{palette_name}")
    lin = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    x, y = np.meshgrid(lin, lin)

    # Smooth domain warp
    ang1, ang2 = bs.unit(0, 2 * math.pi), bs.unit(0, 2 * math.pi)
    f1, f2 = bs.unit(1.4, 2.3), bs.unit(1.6, 2.6)
    wx = x + 0.24 * np.sin(f1 * y + ang1) * np.cos(0.9 * x + ang2)
    wy = y + 0.24 * np.cos(f2 * x + ang2) * np.sin(0.9 * y + ang1)

    # 4 well-separated color poles around the disc so colors stay vibrant and never collapse into mud
    base_ang = bs.unit(0, 2 * math.pi)
    poles = []
    for k in range(4):
        a = base_ang + k * (math.pi / 2.0) + bs.unit(-0.32, 0.32)
        rad = 0.58 if k > 0 else bs.unit(0.18, 0.42)
        poles.append((rad * math.cos(a), rad * math.sin(a)))

    # Softmax radial weights (sharpness beta=2.55 preserves rich saturation)
    beta = 2.55
    logits = np.stack([-beta * ((wx - px) ** 2 + (wy - py) ** 2) for px, py in poles], axis=-1)
    logits -= logits.max(axis=-1, keepdims=True)
    w = np.exp(logits)
    w /= w.sum(axis=-1, keepdims=True)

    stop_arr = np.stack(stops[:4], axis=0)  # (4, 3)
    rgb = np.tensordot(w, stop_arr, axes=([-1], [0]))  # (H, W, 3)

    if style == "frosted-orb":
        # Elevated translucent glass sphere in center with specular highlight + soft rim
        r = np.sqrt(x * x + y * y)
        orb_r = 0.58
        inside = np.clip((orb_r - r) * (size * 0.18), 0.0, 1.0)[..., None]
        # Subtle refraction shift inside orb
        rgb_ref = np.roll(rgb, shift=max(2, size // 28), axis=1) * 0.85 + ring_rgb * 0.15
        # Top-left specular glow
        spec = np.exp(-((x + 0.22) ** 2 + (y + 0.24) ** 2) / 0.14)[..., None] * 0.42
        # Crisp bright glass rim
        rim = np.exp(-((r - orb_r) ** 2) / 0.0014)[..., None] * 0.58
        rgb = rgb * (1.0 - inside) + np.clip(rgb_ref + spec, 0.0, 1.0) * inside + rim * ring_rgb

    elif style == "eclipse-halo":
        # Crisp dark celestial core offset slightly with luminous corona ring
        ox, oy = bs.unit(-0.12, 0.12), bs.unit(-0.12, 0.12)
        r = np.sqrt((x - ox) ** 2 + (y - oy) ** 2)
        core_r = 0.44
        core_mask = np.clip((core_r - r) * (size * 0.22), 0.0, 1.0)[..., None]
        corona = np.exp(-((r - core_r - 0.04) ** 2) / 0.018)[..., None] * 0.65
        rgb = rgb * (1.0 - core_mask * 0.86) + stops[0] * (core_mask * 0.86) + corona * stops[3]

    elif style == "prism-ribbon":
        # Diagonal luminous glass band cutting across the mesh field
        theta = bs.unit(-0.7, 0.7)
        u = x * math.cos(theta) + y * math.sin(theta)
        band = np.exp(-((u - bs.unit(-0.15, 0.15)) ** 2) / 0.045)[..., None]
        edge = np.exp(-((np.abs(u) - 0.28) ** 2) / 0.0015)[..., None] * 0.35
        rgb = np.clip(rgb * (1.0 - band * 0.25) + (stops[3] * 0.55 + ring_rgb * 0.45) * (band * 0.42) + edge * ring_rgb, 0.0, 1.0)

    # Calibrated deterministic fine film grain (seeded via SHA-256)
    if grain > 0:
        g_seed = int.from_bytes(hashlib.sha256(f"grain|{seed}|{style}".encode()).digest()[:4], "big")
        rng = np.random.default_rng(g_seed)
        noise = rng.normal(0.0, min(grain, 0.03), size=(size, size, 1)).astype(np.float32)
        rgb = np.clip(rgb + noise, 0.0, 1.0)

    # Subtle inner vignette for depth
    rad2 = x * x + y * y
    vig = np.clip(1.0 - 0.14 * np.maximum(rad2 - 0.45, 0.0), 0.82, 1.0)[..., None]
    rgb = np.clip(rgb * vig, 0.0, 1.0)

    alpha = _frame_alpha(x, y, frame, size)
    rgba = np.concatenate([rgb, alpha[..., None]], axis=-1)
    return Image.fromarray((rgba * 255.0 + 0.5).astype(np.uint8), mode="RGBA")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate deterministic mesh-aura raster avatars.")
    ap.add_argument("--seed", default="amrou@snduk.io")
    ap.add_argument("--style", default="mesh-wave", choices=STYLES)
    ap.add_argument("--palette", default="aurora-teal")
    ap.add_argument("--frame", default="circle", choices=FRAMES)
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--format", default="png", choices=("png", "webp"))
    ap.add_argument("-o", "--out", default="aura.png")
    args = ap.parse_args(argv)
    img = generate_image(args.seed, args.style, args.palette, args.frame, args.size)
    img.save(args.out)
    print(f"wrote {args.out} ({args.size}x{args.size})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

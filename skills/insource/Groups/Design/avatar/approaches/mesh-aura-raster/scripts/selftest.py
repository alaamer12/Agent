#!/usr/bin/env python3
"""Self-test for mesh-aura-raster."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all  # noqa: E402
from generate import generate_image  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} auras): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    for fn in ("flat-mud-palette.json", "too-few-stops.json", "bad-json.json"):
        hit = not verify_all(palettes_path=BROKEN / fn)["pass"]
        print(f"  {fn:26s} {'caught' if hit else 'MISSED'}")
        if not hit: fails.append(fn)
    try:
        generate_image("x", size=8)
        fails.append("tiny size not rejected")
    except ValueError:
        print(f"  {'size=8 (<24px bound)':26s} caught")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

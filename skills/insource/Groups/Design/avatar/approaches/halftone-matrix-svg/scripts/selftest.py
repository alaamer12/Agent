#!/usr/bin/env python3
"""Self-test for halftone-matrix-svg."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all  # noqa: E402
from generate import generate_svg  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} matrices): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit1 = not verify_all(palettes_path=BROKEN / "low-contrast.json")["pass"]
    print(f"  {'low-contrast.json':24s} {'caught' if hit1 else 'MISSED'}")
    if not hit1: fails.append("low-contrast")
    try:
        generate_svg("x", mode="plasma")
        fails.append("invalid mode not caught")
    except ValueError:
        print(f"  {'mode=plasma (invalid)':24s} caught")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

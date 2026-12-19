#!/usr/bin/env python3
"""Self-test for risograph-print-raster."""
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
    print(f"clean suite ({rep['checked']} prints): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit1 = not verify_all(palettes_path=BROKEN / "missing-ink.json")["pass"]
    print(f"  {'missing-ink.json':24s} {'caught' if hit1 else 'MISSED'}")
    if not hit1: fails.append("missing-ink")
    try:
        generate_image("x", size=12)
        fails.append("tiny size not caught")
    except ValueError:
        print(f"  {'size=12 (<32px bound)':24s} caught")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Self-test for khatm-stamp-svg."""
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
    print(f"clean suite ({rep['checked']} stamps): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit1 = not verify_all(palettes_path=BROKEN / "missing-seal.json")["pass"]
    print(f"  {'missing-seal.json':24s} {'caught' if hit1 else 'MISSED'}")
    if not hit1: fails.append("missing-seal")
    try:
        generate_svg("محمد", shape="triangle")
        fails.append("bad shape not caught")
    except ValueError:
        print(f"  {'shape=triangle (bad)':24s} caught")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

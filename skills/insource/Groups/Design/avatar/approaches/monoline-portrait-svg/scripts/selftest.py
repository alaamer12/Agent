#!/usr/bin/env python3
"""Self-test for monoline-portrait-svg."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all, verify_svg_xml  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} portraits): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit = not verify_all(palettes_path=BROKEN / "pale-ink.json")["pass"]
    print(f"  {'pale-ink.json':24s} {'caught' if hit else 'MISSED'}")
    if not hit: fails.append("pale-ink")
    for fn in ("hairline.svg", "bad-viewbox.svg"):
        h = len(verify_svg_xml((BROKEN / fn).read_text(encoding="utf-8"), fn)) > 0
        print(f"  {fn:24s} {'caught' if h else 'MISSED'}")
        if not h: fails.append(fn)
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

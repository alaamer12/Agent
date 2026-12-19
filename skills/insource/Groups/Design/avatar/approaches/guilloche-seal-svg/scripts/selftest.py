#!/usr/bin/env python3
"""Self-test for guilloche-seal-svg."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} seals): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    for fn in ("low-contrast.json", "missing-keys.json"):
        hit = not verify_all(palettes_path=BROKEN / fn)["pass"]
        print(f"  {fn:24s} {'caught' if hit else 'MISSED'}")
        if not hit: fails.append(fn)
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

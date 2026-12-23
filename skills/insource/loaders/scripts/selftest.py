#!/usr/bin/env python3
"""Self-test: verifier must PASS all 50 clean SVG loaders and FAIL every known-bad fixture."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-loaders"
sys.path.insert(0, str(ROOT / "scripts"))
from verify_loaders import verify_dir, verify_one_svg  # noqa: E402


def main():
    fails = []
    rep = verify_dir()
    print(f"clean loaders ({rep['checked']} SVGs): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"] or rep["checked"] != 50:
        fails.append(f"clean suite failed (checked={rep['checked']}, errors={rep['errors']})")
    for f in sorted(BROKEN.glob("*.svg")):
        errs = verify_one_svg(f.read_text(encoding="utf-8"), f.name)
        hit = len(errs) > 0
        print(f"  {f.name:24s} {'caught' if hit else 'MISSED'}")
        if not hit:
            fails.append(f"{f.name} not caught")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

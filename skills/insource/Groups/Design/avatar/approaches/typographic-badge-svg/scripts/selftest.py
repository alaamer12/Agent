#!/usr/bin/env python3
"""Self-test: verifier must PASS clean multilingual suite and FAIL every known-bad fixture."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-badges"
sys.path.insert(0, str(ROOT / "scripts"))
from verify_badges import verify_all, verify_svg_doc  # noqa: E402


def main():
    failures = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} badges): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: failures.append("clean suite failed")
    for fn in ("low-contrast.json", "missing-keys.json"):
        hit = not verify_all(palettes_path=BROKEN / fn)["pass"]
        print(f"  {fn:24s} {'caught' if hit else 'MISSED'}")
        if not hit: failures.append(f"{fn} not caught")
    for fn in ("unbaked-text-leak.svg", "bad-viewbox.svg"):
        hit = len(verify_svg_doc((BROKEN / fn).read_text(encoding="utf-8"), fn, require_baked=True)) > 0
        print(f"  {fn:24s} {'caught' if hit else 'MISSED'}")
        if not hit: failures.append(f"{fn} not caught")
    print("selftest:", "PASS" if not failures else "FAIL - " + "; ".join(failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

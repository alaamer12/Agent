#!/usr/bin/env python3
"""Self-test: verifier must PASS clean assets and FAIL every known-bad fixture."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all, verify_svg_xml  # noqa: E402


def main():
    failures = []
    rep = verify_all()
    print(f"clean assets ({rep['checked']} checks): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]:
        failures.append("clean assets failed")
    for name in ("low-contrast-palette.json", "missing-colors.json"):
        r = verify_all(palettes_path=BROKEN / name)
        hit = not r["pass"]
        print(f"  {name:28s} {'caught' if hit else 'MISSED'}")
        if not hit:
            failures.append(f"{name} not caught")
    for name in ("bad-viewbox.svg", "script-leak.svg"):
        errs = verify_svg_xml((BROKEN / name).read_text(encoding="utf-8"), name)
        hit = len(errs) > 0
        print(f"  {name:28s} {'caught' if hit else 'MISSED'}")
        if not hit:
            failures.append(f"{name} not caught")
    print("selftest:", "PASS" if not failures else "FAIL - " + "; ".join(failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

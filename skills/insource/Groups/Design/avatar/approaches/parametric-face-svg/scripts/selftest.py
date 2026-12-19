#!/usr/bin/env python3
"""Self-test: verifier must PASS clean presets/extremes/morphs and FAIL every broken preset."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-presets"
sys.path.insert(0, str(ROOT / "scripts"))
from verify_parametric import verify_all  # noqa: E402


def main():
    failures = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} checks): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]:
        failures.append("clean suite failed")
    for f in sorted(BROKEN.glob("*.json")):
        r = verify_all(preset_file=f)
        hit = not r["pass"]
        print(f"  {f.name:24s} {'caught' if hit else 'MISSED'}")
        if not hit:
            failures.append(f"{f.name} not caught")
    print("selftest:", "PASS" if not failures else "FAIL - " + "; ".join(failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

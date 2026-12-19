#!/usr/bin/env python3
"""Self-test: verifier must PASS clean sprite-rig and FAIL every known-bad part."""
import shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "assets" / "sprite-rig"
BROKEN = ROOT / "examples" / "broken-parts"
sys.path.insert(0, str(ROOT / "scripts"))
from verify_sprites import verify_rig  # noqa: E402


def main():
    failures = []
    rep = verify_rig(TEMPLATE, combos=6)
    print(f"clean sprite-rig: {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]:
        failures.append("clean sprite-rig failed")
    for f in sorted(BROKEN.glob("*/*.json")):
        tmp = Path(tempfile.mkdtemp(prefix="pixel-selftest-"))
        try:
            rig = tmp / "rig"; shutil.copytree(TEMPLATE, rig)
            shutil.copy(f, rig / "parts" / f.parent.name / f.name)
            r = verify_rig(rig, combos=2)
            tag = f"{f.parent.name}/{f.stem}"
            hit = (not r["pass"]) and any(e.startswith(tag + ":") for e in r["errors"])
            print(f"  {tag:24s} {'caught' if hit else 'MISSED'}")
            if not hit:
                failures.append(f"{tag} not caught")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "PASS" if not failures else "FAIL - " + "; ".join(failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

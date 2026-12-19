#!/usr/bin/env python3
"""Self-test for lowpoly-faceted-svg."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import verify_all, verify_mesh_geometry  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} meshes): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit1 = not verify_all(palettes_path=BROKEN / "missing-roles.json")["pass"]
    print(f"  {'missing-roles.json':26s} {'caught' if hit1 else 'MISSED'}")
    if not hit1: fails.append("missing-roles")
    hit2 = len(verify_mesh_geometry([(0,0,0),(1,0,0),(2,0,0)], [(0,1,2,"primary")], "collinear")) > 0
    print(f"  {'collinear-zero-area-tri':26s} {'caught' if hit2 else 'MISSED'}")
    if not hit2: fails.append("degenerate-tri")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

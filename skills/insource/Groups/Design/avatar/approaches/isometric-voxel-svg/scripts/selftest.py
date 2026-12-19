#!/usr/bin/env python3
"""Self-test for isometric-voxel-svg."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
BROKEN = ROOT / "examples" / "broken-configs"
sys.path.insert(0, str(ROOT / "scripts"))
from verify import count_3d_components, verify_all  # noqa: E402
from generate import build_voxels  # noqa: E402

def main():
    fails = []
    rep = verify_all()
    print(f"clean suite ({rep['checked']} voxel avatars): {'PASS' if rep['pass'] else 'FAIL'}")
    if not rep["pass"]: fails.append("clean failed")
    hit1 = not verify_all(palettes_path=BROKEN / "missing-roles.json")["pass"]
    print(f"  {'missing-roles.json':26s} {'caught' if hit1 else 'MISSED'}")
    if not hit1: fails.append("missing-roles")
    # Floating detached voxel test
    v = build_voxels("astro-bot", "flat")
    v[(0, 0, 9)] = "accent"
    hit2 = count_3d_components(v) > 1
    print(f"  {'floating-3d-voxel':26s} {'caught' if hit2 else 'MISSED'}")
    if not hit2: fails.append("floating-voxel")
    print("selftest:", "PASS" if not fails else "FAIL - " + "; ".join(fails))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()

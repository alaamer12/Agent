#!/usr/bin/env python3
"""Pick the FF tier for a project (lite / standard / scale) and write <dir>/ff.config.json.

  python ff_init.py --detect                 # look at the repo, print signals and a recommended tier (writes nothing)
  python ff_init.py --tier standard          # write ff.config.json (+ registry README for standard/scale)
  python ff_init.py --tier scale --force     # change the tier later

Signals: number of flag keys found in code, number of recent committers, platforms present, flag-service SDKs.
The recommendation is a starting point. The person who owns the project decides. Python 3 standard library only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffcommon import (CONFIG_NAME, TIER_DEFAULTS, deep_config, git, git_root, scan_flags,  # noqa: E402
                      write_registry, today)

SDK_RE = re.compile(r"launchdarkly|unleash|growthbook|flagsmith|openfeature|posthog|statsig|split\.io|splitio|"
                    r"flipper|togglz|configcat|optimizely|harness.*ff|flagd", re.I)
MANIFESTS = ["package.json", "requirements.txt", "pyproject.toml", "Pipfile", "Gemfile", "go.mod", "pom.xml",
             "build.gradle", "build.gradle.kts", "Podfile", "Package.swift", "Cargo.toml", "composer.json", "pubspec.yaml"]
PLATFORM_DIRS = {"web": ["web", "frontend", "client"], "ios": ["ios"], "android": ["android"],
                 "desktop": ["desktop", "macos", "windows", "electron", "tauri"], "backend": ["api", "server", "backend", "services"]}


def detect(root):
    flags = scan_flags(root)
    committers = {l.split("\t", 1)[-1].strip() for l in
                  git("shortlog", "-sne", "--since=12 months ago", "HEAD", cwd=root, timeout=20).splitlines() if l.strip()}
    sdks = set()
    for m in MANIFESTS:
        for f in list(root.glob(m)) + list(root.glob(f"*/{m}")):
            try:
                sdks |= {x.lower() for x in SDK_RE.findall(f.read_text(encoding="utf-8", errors="ignore"))}
            except OSError:
                pass
    plats = [p for p, names in PLATFORM_DIRS.items() if p != "backend" and any((root / n).is_dir() for n in names)]
    n_flags, n_people = len(flags), len(committers)
    reasons = []
    if n_flags >= 40 or (n_flags >= 20 and (n_people >= 15 or len(plats) >= 3)):
        tier = "scale"
        reasons.append(f"{n_flags} flag keys in code" + (f", {n_people} committers, platforms: {', '.join(plats)}" if n_people or plats else ""))
    elif n_flags <= 10 and n_people <= 8 and len(plats) <= 2 and not sdks:
        tier = "lite"
        reasons.append(f"only {n_flags} flag keys, {n_people} recent committer(s), no flag-service SDK")
    else:
        tier = "standard"
        reasons.append(f"{n_flags} flag keys, {n_people} committer(s)" + (f", SDK: {', '.join(sorted(sdks))}" if sdks else ""))
    borderline = (8 <= n_flags <= 14) or (30 <= n_flags <= 45) or (n_flags < 40 and n_flags >= 20 and (n_people >= 10 or len(plats) >= 2))
    return {"recommended_tier": tier, "reasons": reasons, "borderline": borderline, "flag_keys_in_code": n_flags,
            "recent_committers": n_people, "platforms": plats, "flag_service_sdks": sorted(sdks)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--dir", default=None, help="records directory (default: <repo>/docs/feature-flags)")
    ap.add_argument("--tier", choices=sorted(TIER_DEFAULTS))
    ap.add_argument("--detect", action="store_true", help="print signals and a recommendation; write nothing")
    ap.add_argument("--force", action="store_true", help="overwrite an existing ff.config.json (change tier)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    root = git_root(Path(a.root).resolve())
    base = Path(a.dir) if a.dir else root / "docs" / "feature-flags"
    if not base.is_absolute():
        base = root / base

    if a.detect or not a.tier:
        d = detect(root)
        if a.json:
            print(json.dumps(d, indent=2))
        else:
            print(f"recommended tier: {d['recommended_tier']}{'  (borderline: confirm with the user)' if d['borderline'] else ''}")
            print(f"  why: {'; '.join(d['reasons'])}")
            print(f"  signals: flag keys in code={d['flag_keys_in_code']}, recent committers={d['recent_committers']}, "
                  f"platforms={d['platforms'] or 'none detected'}, flag SDKs={d['flag_service_sdks'] or 'none'}")
            cfgf = base / CONFIG_NAME
            print(f"  existing config: {cfgf if cfgf.exists() else 'none'}")
        if not a.tier:
            return 0

    cfgf = base / CONFIG_NAME
    if cfgf.exists() and not a.force:
        print(f"error: {cfgf} exists; use --force to change the tier", file=sys.stderr)
        return 1
    base.mkdir(parents=True, exist_ok=True)
    cfg = deep_config(a.tier)
    cfgf.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {cfgf.relative_to(root) if root in cfgf.parents else cfgf} (tier: {a.tier}, {today().isoformat()})")
    if a.tier != "lite" and not (base / "README.md").exists():
        write_registry(base, [])
        print("created README.md (registry table)")
    print({"lite": "lite: simple flags need only a code comment; dossiers only for hard-off or multi-platform.",
           "standard": "standard: one registry row per flag; dossiers for hard-off or multi-platform; ON/OFF tests; review dates.",
           "scale": "scale: hierarchical names, parent/child, cleanup tickets, CI checks (ff_check.py --strict), audit program."}[a.tier])
    return 0


if __name__ == "__main__":
    sys.exit(main())

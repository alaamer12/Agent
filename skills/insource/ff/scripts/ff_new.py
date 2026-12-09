#!/usr/bin/env python3
"""Create a flag record: a registry row, and (when needed) a Flag Dossier folder <dir>/<key>/index.md.

  python ff_new.py billing.bulk-export --mode hard-off --owner team-billing --title "Bulk CSV export"
  python ff_new.py search.new-ranking --owner team-search --title "New ranking"                # simple flag: registry row only
  python ff_new.py onboarding.flow --platforms web,ios,android --owner team-growth             # multi-platform: dossier
  python ff_new.py rel.funds.withdrawals.instant --type release --parent ops.funds.withdrawals.enabled \\
        --owner payments --cleanup-ticket PAY-412                                             # 'scale' tier

What gets created depends on the project tier (ff.config.json; no file = standard):
  - hard-off or several platforms  -> always a dossier (+ registry row)
  - simple soft-gate flag          -> lite: nothing (keep owner/remove-by in a code comment, unless --light)
                                      standard/scale: one registry row (unless --dossier)
Python 3 standard library only.
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffcommon import (BASE_PATTERN, MODES, PREFIX_TYPE, STATUSES, TEMPLATES, TYPES, git, git_root,  # noqa: E402
                      load_config, parse_platforms, read_registry, write_registry)


def platform_section(plats):
    if len(plats) < 2:
        return ""
    rows = "\n".join(f"| {x} | <yes/no, from which version> | <min version / channel> | <how it is closed on this platform> "
                     f"| <how fast a change reaches it> | <yes/no> |" for x in plats)
    return ("## Platform matrix\n\n"
            "One row per platform. Closing and reopening differ most here: installed apps and desktop builds cannot be recalled, "
            "so what a platform can still do depends on which shipped builds contain the code. See `references/platform-targeting.md`.\n\n"
            "| Platform | Shipped builds contain the code? | Min version / channel | How it is closed | Propagation / latency | Reopen needs a release? |\n"
            "|----------|----------------------------------|-----------------------|------------------|-----------------------|-------------------------|\n"
            + rows + "\n\n")


def fail(msg):
    print(f"error: {msg}", file=sys.stderr)
    return 2


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("key")
    p.add_argument("--mode", choices=MODES, default="soft-gate")
    p.add_argument("--type", dest="ftype", choices=TYPES, default="release")
    p.add_argument("--owner", default=None, help="owning team (required unless the tier is lite)")
    p.add_argument("--title", default=None, help="human title (defaults to the key)")
    p.add_argument("--status", choices=STATUSES, default="draft")
    p.add_argument("--platforms", default="all", help="comma list, e.g. web,ios,android (more than one => dossier with a Platform matrix)")
    p.add_argument("--parent", default="", help="key of the parent flag (child is only effective when the parent is on)")
    p.add_argument("--cleanup-ticket", default="", help="ticket that removes this flag (required for release/experiment in 'scale')")
    p.add_argument("--review-days", type=int, default=None, help="days until review_by")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--light", action="store_true", help="registry row only, even in lite tier")
    g.add_argument("--dossier", action="store_true", help="create a full dossier even for a simple flag")
    p.add_argument("--form", choices=["full", "lite"], default=None, help="dossier form (default: from the tier)")
    p.add_argument("--dir", default=None, help="records directory (default: <repo>/docs/feature-flags)")
    p.add_argument("--root", default=".")
    a = p.parse_args()

    root = git_root(Path(a.root).resolve())
    base = Path(a.dir) if a.dir else root / "docs" / "feature-flags"
    if not base.is_absolute():
        base = root / base
    cfg = load_config(base) if base.is_dir() else load_config(root / "__none__")
    req = cfg["require"]

    # ---- validate
    if not re.match(BASE_PATTERN, a.key):
        return fail(f"key '{a.key}' must be lowercase letters/digits separated by . - _ and start with a letter")
    if not re.match(cfg["naming_pattern"], a.key):
        msg = f"key '{a.key}' does not match the project naming pattern {cfg['naming_pattern']}"
        if cfg["naming_enforced"]:
            return fail(msg + " (scale tier: <type>.<domain>.<sub_feature>[.<scope>], type prefix in ops|rel|exp|perm)")
        print(f"warning: {msg}", file=sys.stderr)
    head = a.key.split(".")[0]
    if cfg["naming_enforced"] and head in PREFIX_TYPE and PREFIX_TYPE[head] != a.ftype:
        return fail(f"prefix '{head}.' means type '{PREFIX_TYPE[head]}', but --type is '{a.ftype}'")
    if req["owner"] and not a.owner:
        return fail(f"--owner is required in the {cfg['tier']} tier")
    if req["cleanup_ticket"] and a.ftype in {"release", "experiment"} and not a.cleanup_ticket:
        return fail(f"--cleanup-ticket is required for {a.ftype} flags in the {cfg['tier']} tier (the ticket that deletes this flag)")

    rows, _ = read_registry(base)
    known = {r["key"] for r in rows} | ({d.name for d in base.iterdir() if d.is_dir()} if base.is_dir() else set())
    if a.key in known:
        return fail(f"'{a.key}' already exists. Update it instead of creating a new one (never reuse a retired key for a new meaning).")
    if a.parent and a.parent not in known:
        msg = f"parent '{a.parent}' is not a known flag (create it first, or fix the key)"
        if req["parent_resolves"]:
            return fail(msg)
        print(f"warning: {msg}", file=sys.stderr)

    plats = parse_platforms(a.platforms)
    needs_dossier = a.mode == "hard-off" or len(plats) > 1
    if a.light and needs_dossier:
        return fail("hard-off and multi-platform flags need a dossier; drop --light")
    want_dossier = needs_dossier or a.dossier

    if not want_dossier and cfg["simple_flag_record"] == "code" and not a.light:
        print("tier lite: a simple soft-gate flag needs no registry row or dossier. Put owner, type and a remove-by date in a "
              "comment next to the flag definition, keep the safe default off, and test ON/OFF.\n"
              "(use --light for a registry row anyway, or --dossier for a dossier)")
        return 0

    today = dt.date.today()
    days = a.review_days if a.review_days is not None else cfg["review_days"][a.ftype]
    values = {
        "key": a.key, "title": a.title or a.key, "status": a.status, "mode": a.mode, "type": a.ftype,
        "owner": a.owner or "", "today": today.isoformat(), "review_by": (today + dt.timedelta(days=days)).isoformat(),
        "base_ref": git("rev-parse", "--short", "HEAD", cwd=root) or "TBD", "platforms": ", ".join(plats),
        "platform_section": platform_section(plats), "parent": a.parent, "cleanup_ticket": a.cleanup_ticket,
    }

    base.mkdir(parents=True, exist_ok=True)
    dossier_rel, form = "", (a.form or cfg["dossier_form"])
    if want_dossier:
        text = (TEMPLATES / ("dossier-lite.md" if form == "lite" else "dossier-index.md")).read_text(encoding="utf-8")
        for k, v in values.items():
            text = text.replace("{{" + k + "}}", v)
        target = base / a.key
        target.mkdir(parents=True)
        (target / "index.md").write_text(text, encoding="utf-8")
        dossier_rel = f"{a.key}/index.md"

    rows.append({"key": a.key, "title": values["title"], "type": a.ftype, "mode": a.mode, "status": a.status,
                 "parent": a.parent, "platforms": values["platforms"], "owner": a.owner or "",
                 "review_by": values["review_by"], "cleanup_ticket": a.cleanup_ticket, "dossier": dossier_rel})
    write_registry(base, rows)

    def rel(pth):
        try:
            return pth.relative_to(root)
        except ValueError:
            return pth
    if want_dossier:
        print(f"created {rel(base / a.key)}/index.md ({form} dossier)")
        print("next: fill the Surface inventory while you edit code; finish every section; run ff_check.py")
    else:
        print("simple flag: registry row only (no dossier needed). Create one later with --dossier if it grows complicated.")
    print(f"registered in {rel(base / 'README.md')} (review by {values['review_by']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

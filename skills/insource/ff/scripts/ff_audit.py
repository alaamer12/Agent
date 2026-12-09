#!/usr/bin/env python3
"""Inventory the feature flags used in code, suggest a type and action for each, and reconcile with the registry.

  python ff_audit.py                              # scan the repo, print a Markdown report
  python ff_audit.py --out docs/feature-flags/audit-2026-11.md --age
  python ff_audit.py --code-root src --code-root services --pattern 'flags\\.get\\("([^"]+)"'

IMPORTANT: suggestions come from flag *names* and code references only. Whether a flag is 100% rolled out, still
evaluated, or used by other repos can only be confirmed in the flag service (or by its owner). Never delete a
flag on the strength of this report alone. Python 3 standard library only.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffcommon import (PREFIX_TYPE, classify, count_key_refs, first_last_seen, git_root, load_config,  # noqa: E402
                      read_registry, scan_flags, today)


STOP = {"enable", "enabled", "disable", "disabled", "kill", "killswitch", "exp", "experiment", "rel", "release",
        "ops", "perm", "new", "use", "show", "hide", "is", "has", "feature", "flag", "toggle", "the"}
CONTAINERS = {"features", "modules", "pages", "domains", "apps", "packages", "services", "screens", "routes", "components"}


def domain_of(key, files=()):
    """Best-effort domain (module) for grouping: name tokens that match a directory, else the feature directory
    where the flag is used, else the name itself."""
    parts = key.lower().split(".")
    tokens = [t for t in re.split(r"[._\-]", key.lower()) if t and t not in STOP and not re.fullmatch(r"v?\d+", t)]
    dirs, votes = set(), Counter()
    for f in files:
        ps = Path(f).parts
        dirs.update(x.lower() for x in ps[:-1])
        cont = [ps[i + 1] for i in range(len(ps) - 2) if ps[i].lower() in CONTAINERS]
        if cont:
            votes[cont[0].lower()] += 1
        elif len(ps) > 1:
            votes[Path(ps[-1]).stem.lower()] += 1
    for t in tokens:
        if t in dirs or t in votes:
            return t
    if parts[0] in PREFIX_TYPE and len(parts) > 1:
        return parts[1]
    if votes:
        return votes.most_common(1)[0][0]
    return tokens[0] if tokens else key


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--dir", default="docs/feature-flags", help="records directory (for the registry and config)")
    ap.add_argument("--code-root", action="append", help="directory (relative to root) to scan; repeatable. Default: config or '.'")
    ap.add_argument("--pattern", action="append", default=[], help="extra regex with ONE capture group for the flag key; repeatable")
    ap.add_argument("--exclude", action="append", default=[], help="glob of paths to skip, e.g. 'tests/*'; repeatable")
    ap.add_argument("--min-refs", type=int, default=1)
    ap.add_argument("--age", action="store_true", help="add first/last commit dates per flag via git pickaxe (slower)")
    ap.add_argument("--out", help="write the Markdown report to this file as well")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    a = ap.parse_args()

    root = git_root(Path(a.root).resolve())
    base = Path(a.dir) if Path(a.dir).is_absolute() else root / a.dir
    cfg = load_config(base) if base.is_dir() else load_config(root / "__none__")
    code_roots = a.code_root or cfg["code_roots"]
    patterns = list(cfg["flag_call_patterns"]) + a.pattern

    found = scan_flags(root, code_roots, patterns, a.exclude)
    rows, _ = read_registry(base)
    reg = {r["key"]: r for r in rows}
    nfiles = len({f for d in found.values() for f in d["files"]})

    entries = []
    for key, d in found.items():
        if d["refs"] < a.min_refs:
            continue
        t, action, why = classify(key)
        e = {"key": key, "refs": d["refs"], "files": [f for f, _ in d["files"].most_common(3)], "n_files": len(d["files"]),
             "via": sorted(d["via"]), "suggested_type": t, "suggested_action": action, "why": why,
             "registered": key in reg, "domain": domain_of(key, list(d["files"]))}
        if key in reg and reg[key].get("type"):
            e["suggested_type"] = reg[key]["type"]
        if a.age:
            e["first_seen"], e["last_touched"] = first_last_seen(root, key)
        entries.append(e)

    # registered keys the scan did not find: count plain occurrences before calling them orphans
    missing = [k for k in reg if k not in found]
    refs = count_key_refs(root, missing, code_roots, a.exclude) if missing else {}
    orphans = [k for k in missing if refs.get(k, (0, []))[0] == 0]
    overdue = [k for k, r in reg.items() if r.get("review_by") and r["review_by"] < today().isoformat()
               and r.get("status") != "retired"]

    order = {"delete-candidate": 0, "migrate-candidate": 1, "keep-rename-candidate": 2, "investigate": 3}
    entries.sort(key=lambda e: (order.get(e["suggested_action"], 9), e["domain"], e["key"]))

    if a.json:
        print(json.dumps({"flags": entries, "orphans": orphans, "overdue": overdue}, indent=2))
        return 0

    L = []
    L.append(f"# Flag audit — {today().isoformat()}\n")
    L.append(f"Scanned {', '.join('the repository' if c == '.' else c for c in code_roots)}: **{len(entries)} distinct flag keys** referenced in {nfiles} files "
             f"({sum(1 for e in entries if e['registered'])} registered, {sum(1 for e in entries if not e['registered'])} not in the registry).\n")
    L.append("> **Heuristics only.** Types and actions are guessed from names and references. Confirm each flag's rollout state "
             "(100% on/off? still evaluated? used by other repos or apps?) in the flag service before deleting or migrating anything.\n")
    cnt = Counter(e["suggested_action"] for e in entries)
    L.append("## Summary\n\n| Suggested action | Flags | Meaning |\n|---|---|---|")
    meaning = {"delete-candidate": "likely temporary/finished; confirm 100% rollout, then retire",
               "migrate-candidate": "looks like a permission/entitlement; move to RBAC/billing",
               "keep-rename-candidate": "looks like a kill switch/ops flag; keep, register, rename",
               "investigate": "no clear signal; ask the owner or read the code"}
    for k in order:
        if cnt.get(k):
            L.append(f"| {k} | {cnt[k]} | {meaning[k]} |")
    by_dom = defaultdict(list)
    for e in entries:
        by_dom[e["domain"]].append(e)
    L.append("\n## By domain (pick ONE for the pilot)\n\n| Domain | Flags | Delete candidates | Migrate | Keep/rename | Investigate |\n|---|---|---|---|---|---|")
    for dom, es in sorted(by_dom.items(), key=lambda kv: -len(kv[1])):
        c = Counter(e["suggested_action"] for e in es)
        L.append(f"| {dom} | {len(es)} | {c['delete-candidate']} | {c['migrate-candidate']} | {c['keep-rename-candidate']} | {c['investigate']} |")
    L.append("\n## Inventory\n")
    head = "| Flag | Refs | Files | Suggested type | Suggested action | Registered |" + (" First seen | Last touched |" if a.age else "") + " Why |"
    L.append(head)
    L.append("|" + "---|" * (head.count("|") - 1))
    for e in entries:
        files = ", ".join(f"`{f}`" for f in e["files"]) + (f" (+{e['n_files'] - 3})" if e["n_files"] > 3 else "")
        age = f" {e.get('first_seen', '')} | {e.get('last_touched', '')} |" if a.age else ""
        L.append(f"| `{e['key']}` | {e['refs']} | {files} | {e['suggested_type']} | {e['suggested_action']} | "
                 f"{'yes' if e['registered'] else 'no'} |{age} {e['why']} |")
    if orphans:
        L.append("\n## Registered but not referenced in code\n\nThe row may be left over (delete it), or the flag may be read "
                 "by something this scan can't see (config, another repo, a mobile client). Check before removing.\n")
        L += [f"- `{k}`" for k in orphans]
    if overdue:
        L.append("\n## Registry rows past their review date\n")
        L += [f"- `{k}` (review by {reg[k]['review_by']})" for k in overdue]
    L.append("\n## Next steps (module by module, never all at once)\n\n"
             "1. Pick one domain from the table above for a pilot.\n"
             "2. For each flag in it, confirm the real state in the flag service; fill the decision: **delete now / migrate / keep & rename**.\n"
             "3. Retire deletable flags one change at a time (`modes/retire.md`); move permissions to RBAC/billing; "
             "register and rename survivors as you touch them (`references/taxonomy-and-naming.md`).\n"
             "4. Review what was awkward, adjust conventions, then repeat for the next domain.\n"
             "5. Add the CI check (`ff_check.py --strict`, plus this audit on a schedule) so sprawl doesn't return.\n")
    report = "\n".join(L) + "\n"
    print(report)
    if a.out:
        out = Path(a.out) if Path(a.out).is_absolute() else root / a.out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report, encoding="utf-8")
        print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

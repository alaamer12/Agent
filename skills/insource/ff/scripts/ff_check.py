#!/usr/bin/env python3
"""Validate the flag registry and Flag Dossiers; optionally detect drift between dossiers and code.

  python ff_check.py --dir docs/feature-flags            # registry + dossiers, strictness from ff.config.json (tier)
  python ff_check.py --dir docs/feature-flags --drift    # + do the Surface-inventory anchors still exist in code?
  python ff_check.py --dir docs/feature-flags --write-registry   # regenerate the README table from dossiers
  python ff_check.py --dir docs/feature-flags --only billing.bulk-export --drift
  python ff_check.py --dir docs/feature-flags --strict   # warnings fail the run (use this in CI for 'scale')

Tiers (lite / standard / scale) are set in <dir>/ff.config.json by ff_init.py; no file = standard.
Exit code 1 if any ERROR (or any WARN with --strict). Python 3 standard library only.
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffcommon import (BASE_PATTERN, MODES, PREFIX_TYPE, STATUSES, TYPES, git_root, load_config,  # noqa: E402
                      parse_front_matter, parse_platforms, read_registry, row_from_front_matter,
                      split_row, write_registry)

KINDS = {"ui", "route", "api", "job", "event", "webhook", "db", "config", "perm", "i18n", "docs",
         "analytics", "notify", "search", "cache", "infra", "test", "other"}
STATES = {"gated", "removed", "stubbed", "added", "unchanged"}
SECTIONS_FULL = ["what it is", "why it is flagged", "surface inventory", "how to close", "how to reopen",
                 "data and migrations", "verification", "drift log"]
SECTIONS_LITE = ["what it is", "why it is flagged", "how to close", "how to reopen", "verification"]
PLACEHOLDER_RE = re.compile(r"(?<![\w/])<[A-Za-z][^<>\n]{2,}>")
HTML_OK = re.compile(r"^<(/?)(br|p|a|b|i|em|strong|code|pre|details|summary|kbd|sup|sub|img|hr|div|span|table|tr|td|th|ul|ol|li)\b", re.I)
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", "target"}
MAX_FILE = 2_000_000
COMPARE = ["status", "mode", "type", "owner", "review_by", "parent", "cleanup_ticket"]


class Report:
    def __init__(self):
        self.errors = self.warns = 0

    def out(self, level, where, msg):
        if level == "ERROR":
            self.errors += 1
        elif level == "WARN":
            self.warns += 1
        print(f"{level:5} {where}: {msg}")


# ----------------------------------------------------------------------------- markdown parsing
def sections(body):
    """List of (heading_lowercase, content) for '## ' headings, ignoring fenced code."""
    out, cur, buf, fence = [], None, [], False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            if cur is not None:
                out.append((cur, "\n".join(buf)))
            cur, buf = line[3:].strip().lower(), []
        else:
            buf.append(line)
    if cur is not None:
        out.append((cur, "\n".join(buf)))
    return out


def find_placeholders(text):
    hits, fence = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence or "ff-ignore" in line:
            continue
        for m in PLACEHOLDER_RE.finditer(line):
            tok = m.group(0)
            if HTML_OK.match(tok) or tok.endswith("/>") or "=" in tok:     # html/JSX, not a placeholder
                continue
            hits.append((n, tok))
    return hits


def clean(cell):
    return cell.strip().strip("`").strip()


def inventory_rows(sec_text):
    rows = []
    for line in sec_text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) < 7:
            continue
        if cells[0].lower() in {"#", ""} or set(cells[0]) <= set("-: "):
            continue
        rows.append(cells[:7])
    return rows


# ----------------------------------------------------------------------------- drift
def iter_files(p):
    if p.is_file():
        yield p
        return
    for f in p.rglob("*"):
        if f.is_file() and not any(part in SKIP_DIRS for part in f.parts) and f.stat().st_size < MAX_FILE:
            yield f


def anchor_in(path, anchor):
    for f in iter_files(path):
        try:
            if anchor in f.read_text(encoding="utf-8", errors="ignore"):
                return True
        except OSError:
            continue
    return False


def check_drift(rep, where, root, rows):
    for cells in rows:
        num, loc, anchor, state = cells[0], clean(cells[2]), clean(cells[3]), clean(cells[4]).lower()
        tag = f"{where} row {num}"
        loc = re.sub(r":\d+(-\d+)?$", "", loc)
        if not loc or loc.startswith("<"):
            continue
        anchor = None if anchor in {"", "-"} else anchor
        path = root / loc
        if state == "removed":
            if not path.exists():
                if anchor:   # code was cut out of a file that should still exist, so a missing file means it moved
                    rep.out("WARN", tag, f"DRIFT: '{loc}' (where code was removed, near '{anchor}') no longer exists — find where it moved")
                else:        # no anchor = the whole file/dir was removed
                    rep.out("INFO", tag, f"'{loc}' absent as expected (whole file removed); recreate on reopen"
                            + ("" if path.parent.exists() else f" — NOTE parent dir '{path.parent.relative_to(root)}' is gone too"))
            elif anchor and not anchor_in(path, anchor):
                rep.out("WARN", tag, f"DRIFT: re-insertion anchor '{anchor}' not found in '{loc}' (neighbor renamed or moved?)")
            else:
                rep.out("OK", tag, f"'{loc}' present; re-insertion anchor still found")
        else:
            if not path.exists():
                rep.out("WARN", tag, f"DRIFT: '{loc}' no longer exists (moved or deleted since the dossier was written)")
            elif anchor and not anchor_in(path, anchor):
                rep.out("WARN", tag, f"DRIFT: anchor '{anchor}' not found in '{loc}'")
            else:
                rep.out("OK", tag, f"'{loc}' anchor found")


# ----------------------------------------------------------------------------- dossier checks
def check_dossier(rep, d, root, cfg, drift, today):
    where = d.name
    idx = d / "index.md"
    if not idx.exists():
        rep.out("ERROR", where, "missing index.md")
        return None
    fm, body = parse_front_matter(idx.read_text(encoding="utf-8"))
    if fm is None:
        rep.out("ERROR", where, "missing front matter (--- block at the top)")
        return None

    required = ["key", "title", "status", "mode", "type", "created", "review_by", "base_ref", "change_ref"]
    if cfg["require"]["owner"]:
        required.append("owner")
    for k in required:
        if not fm.get(k):
            rep.out("ERROR", where, f"front matter '{k}' is missing or empty")
    if fm.get("key") and fm["key"] != d.name:
        rep.out("ERROR", where, f"front matter key '{fm['key']}' != folder name '{d.name}'")
    for k, allowed in (("status", STATUSES), ("mode", MODES), ("type", TYPES), ("scope", ("full", "partial"))):
        if fm.get(k) and fm[k] not in allowed:
            rep.out("ERROR", where, f"'{k}: {fm[k]}' not one of {sorted(allowed)}")

    status, mode = fm.get("status", "draft"), fm.get("mode", "")
    secs = sections(body)
    heads = [h for h, _ in secs]
    need = list(SECTIONS_FULL if cfg["dossier_form"] == "full" else SECTIONS_LITE)
    if cfg["dossier_form"] == "lite" and mode == "hard-off":
        need.insert(2, "surface inventory")
    for n in need:
        if not any(h.startswith(n) for h in heads):
            rep.out("ERROR", where, f"missing section '## {n.capitalize()}…'")

    if status != "draft":
        fm_text = "\n".join(f"{k}: {v}" for k, v in fm.items())
        hits = [(f"line {ln}", ph) for ln, ph in find_placeholders(body)]
        hits += [("front matter", ph) for _, ph in find_placeholders(fm_text)]
        if hits:
            shown = "; ".join(f"{w}: {ph[:40]}" for w, ph in hits[:4])
            rep.out("ERROR", where, f"{len(hits)} unfilled placeholder(s) while status is '{status}' "
                    f"({shown}{' …' if len(hits) > 4 else ''}). Fill them, or append <!-- ff-ignore --> to an intentional line")
        if fm.get("change_ref", "TBD") in {"TBD", ""} and status in {"off", "on", "retired"}:
            rep.out("WARN", where, "change_ref is TBD — fill in the commit/PR once the change is committed")
        if fm.get("base_ref", "TBD") == "TBD":
            rep.out("WARN", where, "base_ref is TBD — record the commit before the change (git rev-parse --short HEAD)")

    rows = []
    for h, content in secs:
        if h.startswith("surface inventory"):
            rows = inventory_rows(content)
    real_rows = [r for r in rows if not clean(r[2]).startswith("<")]
    if mode == "hard-off" and status in {"off", "rolling-out", "retired"} and not real_rows:
        rep.out("ERROR", where, "hard-off dossier has no filled Surface inventory rows — without them the feature cannot be reopened safely")
    for r in real_rows:
        kind, state = clean(r[1]).lower(), clean(r[4]).lower()
        if kind not in KINDS:
            rep.out("ERROR", f"{where} row {r[0]}", f"kind '{kind}' not in {sorted(KINDS)}")
        if state not in STATES:
            rep.out("ERROR", f"{where} row {r[0]}", f"state '{state}' not in {sorted(STATES)}")
        if state == "removed" and (not clean(r[6]) or clean(r[6]) == "-"):
            rep.out("ERROR", f"{where} row {r[0]}", "state 'removed' needs a concrete Reopen action")

    for h, content in secs:
        if h.startswith("how to reopen") and status != "draft" and not re.search(r"^\s*\d+\.\s+\S", content, re.M):
            rep.out("ERROR", where, "'How to reopen' has no numbered steps")

    plats = parse_platforms(fm.get("platforms", "all"))
    if len(plats) > 1:
        pm = [c for h, c in secs if h.startswith("platform matrix")]
        if not pm:
            rep.out("ERROR", where, f"platforms lists {plats} but there is no '## Platform matrix' section "
                    "(see references/platform-targeting.md)")
        elif status != "draft":
            named = set()
            for line in pm[0].splitlines():
                if line.strip().startswith("|"):
                    c = split_row(line)
                    if len(c) >= 6 and "".join(c[0]).strip(" -:") and clean(c[0]).lower() != "platform":
                        named.add(clean(c[0]).lower())
            missing = [x for x in plats if x not in named]
            if missing:
                rep.out("ERROR", where, f"Platform matrix has no row for: {', '.join(missing)}")

    if drift:
        check_drift(rep, where, root, real_rows)
    return fm


# ----------------------------------------------------------------------------- flag-level (registry) checks
def parse_date(s):
    try:
        return dt.date.fromisoformat(s)
    except (ValueError, TypeError):
        return None


def find_cycle(flags):
    for start in flags:
        seen, cur = [], start
        while cur and cur in flags:
            if cur in seen:
                return seen[seen.index(cur):] + [cur]
            seen.append(cur)
            cur = flags[cur].get("parent", "")
    return None


def check_flags(rep, cfg, flags, dossier_keys, today, only):
    req = cfg["require"]
    pattern = re.compile(cfg["naming_pattern"])
    base = re.compile(BASE_PATTERN)
    for key, f in sorted(flags.items()):
        if only and key != only:
            continue
        w = f"flag {key}"
        if not base.match(key):
            rep.out("ERROR", w, "key must be lowercase letters/digits separated by . - _ and start with a letter")
        elif not pattern.match(key):
            rep.out("ERROR" if cfg["naming_enforced"] else "WARN", w,
                    f"key does not match the project naming pattern {cfg['naming_pattern']}")
        elif cfg["naming_enforced"]:
            head = key.split(".")[0]
            if head in PREFIX_TYPE and f.get("type") and PREFIX_TYPE[head] != f["type"]:
                rep.out("ERROR", w, f"prefix '{head}.' means type '{PREFIX_TYPE[head]}' but the flag is type '{f['type']}'")
        if f.get("type") and f["type"] not in TYPES:
            rep.out("ERROR", w, f"type '{f['type']}' not one of {list(TYPES)}")
        if f.get("mode") and f["mode"] not in MODES:
            rep.out("ERROR", w, f"mode '{f['mode']}' not one of {list(MODES)}")
        if f.get("status") and f["status"] not in STATUSES:
            rep.out("ERROR", w, f"status '{f['status']}' not one of {list(STATUSES)}")
        if req["owner"] and not f.get("owner"):
            rep.out("ERROR", w, "owner is required by this tier")
        if key not in dossier_keys:      # dossiers get their own date/field checks
            rb = parse_date(f.get("review_by", ""))
            if req["review_by"] and rb is None:
                rep.out("ERROR", w, "review_by must be an ISO date YYYY-MM-DD")
            elif rb and f.get("status") != "retired" and rb < today:
                rep.out("WARN", w, f"review_by {rb} is overdue — decide: keep (new date + reason), reopen, or retire")
        if (req["cleanup_ticket"] and f.get("type") in {"release", "experiment"}
                and f.get("status") != "retired" and not f.get("cleanup_ticket")):
            rep.out("ERROR", w, "release/experiment flags need a cleanup ticket in this tier (cleanup_ticket)")
        parent = f.get("parent", "")
        if parent:
            if parent not in flags:
                rep.out("ERROR" if req["parent_resolves"] else "WARN", w, f"parent '{parent}' is not a known flag")
            elif cfg["naming_enforced"]:
                a, b = key.split("."), parent.split(".")
                if len(a) > 1 and len(b) > 1 and a[1] != b[1]:
                    rep.out("WARN", w, f"parent '{parent}' is in a different domain ('{b[1]}' vs '{a[1]}')")
        plats = parse_platforms(f.get("platforms", "all"))
        needs = []
        if f.get("mode") == "hard-off" and "hard-off" in cfg["dossier_required_for"]:
            needs.append("hard-off")
        if len(plats) > 1 and "multi-platform" in cfg["dossier_required_for"]:
            needs.append("multi-platform")
        if needs and key not in dossier_keys:
            rep.out("WARN" if f.get("status") == "draft" else "ERROR", w,
                    f"needs a Flag Dossier ({', '.join(needs)}): run ff_new.py {key} --dossier, or fill docs/feature-flags/{key}/index.md")
    cyc = find_cycle(flags)
    if cyc and not only:
        rep.out("ERROR", "registry", "parent cycle: " + " -> ".join(cyc))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="docs/feature-flags")
    ap.add_argument("--root", default=".", help="project root (anchors are resolved relative to this; default: git root)")
    ap.add_argument("--drift", action="store_true", help="check that inventory locations/anchors still exist in code")
    ap.add_argument("--only", help="check a single flag key")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--write-registry", action="store_true")
    a = ap.parse_args()

    root = git_root(Path(a.root).resolve())
    base = Path(a.dir)
    if not base.is_absolute():
        base = root / base
    if not base.is_dir():
        print(f"ERROR: directory not found: {base} (run ff_init.py, or ff_new.py to create the first record)", file=sys.stderr)
        return 1
    cfg = load_config(base)
    print(f"tier: {cfg['tier']} ({'ff.config.json' if cfg['_has_file'] else 'default; run ff_init.py to choose'})")

    rep, today = Report(), dt.date.today()
    folders = sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("."))
    if a.only:
        folders = [p for p in folders if p.name == a.only]

    dossiers = {}
    for d in folders:
        fm = check_dossier(rep, d, root, cfg, a.drift, today)
        if fm:
            dossiers[d.name] = fm

    rows, reg_path = read_registry(base)
    row_map = {r["key"]: r for r in rows}
    if a.write_registry:
        keep = [r for r in rows if r["key"] not in dossiers and not (r["dossier"] and (base / r["dossier"]).exists())]
        merged = keep + [row_from_front_matter(fm, k) for k, fm in dossiers.items()]
        if a.only:
            merged += [r for r in rows if r["key"] not in {m["key"] for m in merged}]
        write_registry(base, merged)
        print(f"wrote registry table ({len(merged)} flags) to {reg_path}")
        rows, _ = read_registry(base)
        row_map = {r["key"]: r for r in rows}

    flags = {}
    for k, r in row_map.items():
        flags[k] = dict(r)
    for k, fm in dossiers.items():
        merged = dict(flags.get(k, {}))
        merged.update({kk: vv for kk, vv in row_from_front_matter(fm, k).items() if vv})
        flags[k] = merged

    if not a.only:
        if not reg_path.exists() and cfg["registry"] == "required":
            rep.out("WARN", "registry", "README.md missing — every flag should have a registry row (ff_new.py creates it)")
        for k, fm in dossiers.items():
            if k not in row_map and (reg_path.exists() or cfg["registry"] == "required"):
                rep.out("WARN", "registry", f"'{k}' has a dossier but no registry row (run --write-registry)")
            elif k in row_map:
                for fld in COMPARE:
                    rv, dv = (row_map[k].get(fld) or "").strip(), (fm.get(fld) or "").strip()
                    if rv != dv and not (fld in {"parent", "cleanup_ticket"} and not rv and not dv):
                        rep.out("WARN", "registry", f"row for '{k}' is out of date: {fld} is '{rv}' but the dossier says '{dv}' (run --write-registry)")
                        break
        for k, r in row_map.items():
            if r["dossier"] and not (base / r["dossier"]).exists():
                rep.out("ERROR", "registry", f"row '{k}' links to a dossier that does not exist: {r['dossier']}")

    check_flags(rep, cfg, flags, set(dossiers), today, a.only)

    print(f"\n{len(flags)} flag(s), {len(dossiers)} dossier(s) checked: {rep.errors} error(s), {rep.warns} warning(s)")
    if a.drift:
        print("drift mode: WARN lines starting with DRIFT are the rows to reconcile before reopening "
              "(see references/reenable-playbook.md)")
    return 1 if rep.errors or (a.strict and rep.warns) else 0


if __name__ == "__main__":
    sys.exit(main())

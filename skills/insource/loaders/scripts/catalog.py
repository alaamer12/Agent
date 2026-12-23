#!/usr/bin/env python3
"""catalog.py - read/write interface for the loaders skill catalog (data.csv + log.csv).

Usage:
  catalog.py list [--category C] [--status S] [--cols a,b,c]
  catalog.py get ID [ID...]
  catalog.py search TEXT
  catalog.py stats
  catalog.py stamp ID [ID...]
  catalog.py set ID key=value [...] [--note N]
  catalog.py add --id ID --category C --physics P --status S [...]
  catalog.py export [--format md|json] [--category C] [--status S]
  (no arguments) run self-test
"""
import csv, datetime, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data.csv")
LOG = os.path.join(ROOT, "log.csv")
COLUMNS = ["id", "title", "category", "physics", "loop_sec", "technique",
           "status", "last_proven", "first_seen", "file", "notes"]
STATUSES = ("verified", "unverified", "degraded", "dead")
DEFAULT_COLS = ["id", "category", "loop_sec", "technique", "status", "file"]


def today():
    return datetime.date.today().isoformat()


def load():
    with open(DATA, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        if None in r or any(v is None for v in r.values()):
            raise SystemExit(f"error: malformed data.csv row {r!r}")
    return rows


def save(rows):
    tmp = DATA + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLUMNS); w.writeheader(); w.writerows(rows)
    os.replace(tmp, DATA)


def append_log(action, subject, note):
    tmp = LOG + ".tmp"
    exists = os.path.exists(LOG)
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["timestamp", "action", "subject", "note"])
        if exists:
            with open(LOG, newline="", encoding="utf-8") as src:
                rd = csv.reader(src); next(rd, None)
                for row in rd: w.writerow(row)
        w.writerow([datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), action, subject, note.replace('"', "'")])
    os.replace(tmp, LOG)


def find(rows, id_):
    hits = [r for r in rows if r["id"] == id_]
    if not hits:
        print(f"error: no row {id_!r}"); raise SystemExit(2)
    return hits[0]


def fmt(row, cols):
    return " | ".join(f"{c}={(row.get(c, '') or '-')[:48]}" for c in cols)


def filtered(rows, args):
    out = rows
    for field in ("category", "status"):
        v = getattr(args, field, None)
        if v: out = [r for r in out if r[field].lower() == v.lower()]
    return out


def cmd_list(args):
    rows = filtered(load(), args)
    cols = args.cols.split(",") if args.cols else DEFAULT_COLS
    for r in rows: print(fmt(r, cols))
    print(f"-- {len(rows)} row(s)")
    return 0


def cmd_get(args):
    rows = load()
    print(json.dumps([find(rows, i) for i in args.ids], indent=2))
    return 0


def cmd_search(args):
    q = args.text.lower()
    hits = [r for r in load() if any(q in (v or "").lower() for v in r.values())]
    for r in hits: print(fmt(r, DEFAULT_COLS))
    print(f"-- {len(hits)} match(es)")
    return 1 if not hits else 0


def cmd_stats(args):
    rows = load()
    cats, st = {}, {}
    for r in rows:
        cats[r["category"]] = cats.get(r["category"], 0) + 1
        st[r["status"]] = st.get(r["status"], 0) + 1
    print(f"rows: {len(rows)} | categories: {cats} | status: {st}")
    return 0


def cmd_stamp(args):
    rows = load()
    for id_ in args.ids:
        r = find(rows, id_); r["last_proven"] = today()
        append_log("CONFIRM", id_, "last_proven stamped")
    save(rows); print("stamped:", ", ".join(args.ids))
    return 0


def cmd_set(args):
    rows = load(); r = find(rows, args.id); ch = []
    for kv in args.fields:
        k, v = kv.split("=", 1)
        if k not in COLUMNS: raise SystemExit(f"unknown column {k!r}")
        if k == "status" and v not in STATUSES: raise SystemExit(f"invalid status {v!r}")
        ch.append(f"{k}: {r[k][:24]} -> {v[:24]}"); r[k] = v
    if args.note:
        r["notes"] = (r["notes"] + " | " if r["notes"] not in ("", "-") else "") + args.note
    append_log("DOWNGRADE" if any(c.startswith("status") for c in ch) else "UPDATE", args.id, "; ".join(ch))
    save(rows); print("; ".join(ch) or "nothing changed")
    return 0


def cmd_add(args):
    rows = load()
    if any(r["id"] == args.id for r in rows):
        raise SystemExit(f"error: id {args.id!r} already exists")
    row = {c: getattr(args, c, None) or "-" for c in COLUMNS}
    row["first_seen"] = today()
    if row["status"] == "verified" and row["last_proven"] == "-":
        row["last_proven"] = today()
    rows.append(row); save(rows)
    append_log("ADD", args.id, (row["notes"] if row["notes"] != "-" else row["physics"])[:120])
    print(f"added {args.id} ({args.status})")
    return 0


def cmd_export(args):
    rows = filtered(load(), args)
    if args.format == "json":
        print(json.dumps(rows, indent=2)); return 0
    print("| id | title | category | loop_sec | technique | status |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['id']} | {r['title']} | {r['category']} | {r['loop_sec']}s | {r['technique']} | {r['status']} |")
    return 0


def selftest():
    import shutil, subprocess, tempfile
    script = os.path.abspath(__file__)
    bad = 0
    for argv, exp in [(["list"], 0), (["stats"], 0), (["search", "orbit"], 0), (["get", "no-such"], 2), (["search", "zzz-none"], 1)]:
        p = subprocess.run([sys.executable, script] + argv, capture_output=True, text=True)
        ok = p.returncode == exp
        print(f"{'cmd ' + ' '.join(argv):34s} {'PASS' if ok else 'FAIL'}")
        bad += 0 if ok else 1
    tmp = tempfile.mkdtemp(prefix="loaders-cat-")
    try:
        for f in ("data.csv", "log.csv"): shutil.copy(os.path.join(ROOT, f), tmp)
        os.makedirs(os.path.join(tmp, "scripts")); shutil.copy(script, os.path.join(tmp, "scripts"))
        ts = os.path.join(tmp, "scripts", "catalog.py")
        p1 = subprocess.run([sys.executable, ts, "add", "--id", "t-99", "--title", "Test", "--category", "test", "--physics", "p", "--status", "unverified"], capture_output=True, text=True)
        p2 = subprocess.run([sys.executable, ts, "stamp", "t-99"], capture_output=True, text=True)
        p3 = subprocess.run([sys.executable, ts, "set", "t-99", "status=dead", "--note", "st"], capture_output=True, text=True)
        ok = p1.returncode == 0 and p2.returncode == 0 and p3.returncode == 0
        print(f"{'add/stamp/set round-trip':34s} {'PASS' if ok else 'FAIL'}")
        bad += 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {bad} problems")
    return 0 if bad == 0 else 1


def main(argv):
    import argparse
    if not argv: return selftest()
    ap = argparse.ArgumentParser(prog="catalog.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    def flt(sp, cols=True):
        sp.add_argument("--category"); sp.add_argument("--status")
        if cols: sp.add_argument("--cols")
        return sp
    flt(sub.add_parser("list")).set_defaults(func=cmd_list)
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    sp = sub.add_parser("get"); sp.add_argument("ids", nargs="+"); sp.set_defaults(func=cmd_get)
    sp = sub.add_parser("search"); sp.add_argument("text"); sp.set_defaults(func=cmd_search)
    sp = sub.add_parser("stamp"); sp.add_argument("ids", nargs="+"); sp.set_defaults(func=cmd_stamp)
    sp = sub.add_parser("set"); sp.add_argument("id"); sp.add_argument("fields", nargs="*"); sp.add_argument("--note"); sp.set_defaults(func=cmd_set)
    sp = sub.add_parser("add")
    for c in COLUMNS:
        if c not in ("id", "status", "last_proven", "first_seen"):
            sp.add_argument("--" + c.replace("_", "-"), dest=c)
    sp.add_argument("--id", required=True); sp.add_argument("--status", required=True)
    sp.set_defaults(func=cmd_add)
    flt(sub.add_parser("export"), cols=False).add_argument("--format", default="md", choices=("md", "json"))
    sub.choices["export"].set_defaults(func=cmd_export)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

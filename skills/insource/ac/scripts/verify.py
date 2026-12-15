#!/usr/bin/env python3
"""
ac verify: prove an Abstraction-Concrete refactoring broke nothing.

  verify.py baseline --out FILE [--cmd "<test command>" --cmd "<build / lint / type-check command>" ...] [--docs DIR ...] [--inventory DIR ...] [--no-anchors] [--timeout 900]
  verify.py compare  --baseline FILE [--strict] [--timeout 900]
  verify.py refs     --owner FILE [--owner FILE ...] --scope DIR [DIR ...] [--warn-only]

baseline  records, BEFORE you change anything:
  * the exit code (and output tail) of each project command (tests, build, lint, type-check)
  * every broken relative markdown link / heading anchor under each --docs DIR (anchors follow the common
    "lowercase, hyphenated heading" slug rule; pass --no-anchors if your docs system slugs headings differently)
  * a literal inventory under each --inventory DIR (numbers with units, strings, colors, URLs, `code` tokens)
compare   re-runs the same checks AFTER the change and reports:
  * REGRESSION  a command that passed now fails; a link/anchor that worked is now broken
  * LOST        a literal that existed before and exists nowhere now. In a correct AC refactoring a literal MOVES
                (into its owner); it should not vanish. Each lost literal must be explained or restored.
  * ADDED       a literal that did not exist before (new content or a new name). Explain each one.
refs      TRACEABILITY check for docs. A concrete must say where its definitions come from. For each owner file it
          collects the identifiers the owner defines (backticked ids in a table's first column, identifier-like headings,
          bold definition terms), then reports every file in --scope that USES one of them without linking to the owner.
          (In code the reference is the import / inheritance / call itself, and the compiler or type-checker enforces it.)
Exit code 1 on any REGRESSION (and, with --strict, on any LOST literal). No third-party dependencies.
"""
import argparse, json, os, re, subprocess, sys, time

EXT = (".py .js .jsx .mjs .cjs .ts .tsx .go .rs .java .kt .rb .php .cs .c .cc .cpp .h .hpp .swift .scala .sh .vue .svelte "
       ".json .jsonc .json5 .yaml .yml .toml .ini .cfg .env .xml .properties .css .scss .less .styl .html .htm .jinja .j2 .tpl .twig .erb .hbs .sql .md .mdx .rst .txt .adoc .org .tex "
       ".fs .vb .zsh .bash .ps1 .m .mm .ex .exs .erl .hrl .clj .cljs .hs .ml .jl .r .pl .pm .zig .nim .groovy .gradle .cr .tf .hcl .proto .graphql .gql").split()
SKIP_DIRS = {"node_modules", "dist", "build", "out", "target", "vendor", "venv", "__pycache__", "coverage", ".git"}
STR = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'')
NUMU = re.compile(r"(?<![\w.#/\-:])(\d+(?:\.\d+)?)(\s?(?:%|ms|s|px|em|rem|h|hrs?|hours?|days?|d|min|mins?|MB|KB|GB|x|×|cycles?|units?|items?|rows?|samples?|points?|weeks?|months?))?(?![\w.])")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
URL = re.compile(r"https?://[^\s)\"'<>\]]+")
BTICK = re.compile(r"`([^`\n]{2,40})`")
LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def walk(root):
    if os.path.isfile(root):
        yield root
        return
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS and not d.startswith("."))
        for f in sorted(fn):
            if f.endswith(tuple(EXT)) and not f.endswith((".min.js", ".min.css", "-lock.json")):
                yield os.path.join(dp, f)


def inventory(roots):
    inv = {"number": set(), "string": set(), "color": set(), "url": set(), "token": set()}
    for r in roots:
        for p in walk(r):
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            doc = p.endswith((".md", ".mdx", ".rst", ".txt", ".adoc"))
            for l in text.splitlines():
                for m in URL.finditer(l):
                    inv["url"].add(m.group(0).rstrip(".,;"))
                for m in HEX.finditer(l):
                    inv["color"].add(m.group(0).lower())
                probe = URL.sub(" ", l)
                for m in NUMU.finditer(probe):
                    v, u = m.group(1), (m.group(2) or "").strip()
                    if u or "." in v or float(v) >= 10:
                        inv["number"].add((v + u).replace(" ", "").lower())
                for m in STR.finditer(probe):
                    s = m.group(0)[1:-1].strip()
                    if 4 <= len(s) <= 120 and re.search(r"[A-Za-z]", s) and "${" not in s:
                        inv["string"].add(s)
                if doc:
                    for m in BTICK.finditer(l):
                        inv["token"].add(m.group(1))
    return {k: sorted(v) for k, v in inv.items()}


def slug(h):
    h = re.sub(r"[`*_~]|<[^>]+>", "", h.strip().lower())
    h = re.sub(r"[^\w\- ]", "", h, flags=re.U)
    return h.replace(" ", "-")


def broken_links(root, anchors_on=True):
    files = [p for p in walk(root) if p.endswith((".md", ".mdx"))]
    anchors = {}
    for p in files:
        a, fence = set(), False
        for l in open(p, encoding="utf-8", errors="replace"):
            if l.strip().startswith("```"):
                fence = not fence
            if not fence:
                m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", l)
                if m:
                    a.add(slug(m.group(1)))
                    ex = re.search(r"\{#([\w\-]+)\}", m.group(1))
                    if ex:
                        a.add(ex.group(1))
                for m in re.finditer(r'<a\s+(?:name|id)="([^"]+)"', l):
                    a.add(m.group(1))
        anchors[os.path.abspath(p)] = a
    out = []
    for p in files:
        fence = False
        for n, l in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if l.strip().startswith("```"):
                fence = not fence
            if fence:
                continue
            for m in LINK.finditer(l):
                t = m.group(1)
                if re.match(r"^(https?:|mailto:|tel:|data:|#?$)", t) and not t.startswith("#"):
                    continue
                path, _, anc = t.partition("#")
                tgt = os.path.abspath(os.path.join(os.path.dirname(p), path)) if path else os.path.abspath(p)
                if not os.path.exists(tgt):
                    out.append(f"{os.path.relpath(p)}:{n}: missing file {t}")
                elif anchors_on and anc and tgt in anchors and slug(anc) not in anchors[tgt] and anc not in anchors[tgt]:
                    out.append(f"{os.path.relpath(p)}:{n}: missing anchor {t}")
    return sorted(set(out))


GENERIC_OWNED = {"states", "state", "thresholds", "parameters", "vocabulary", "slots", "defaults", "exceptions", "scope", "contents",
                 "treatment", "treatments", "name", "value", "type", "note", "notes", "example", "examples", "used", "none", "true", "false"}
DOC_EXT = (".md", ".mdx", ".rst", ".txt", ".adoc")


def owned_tokens(owner):
    toks, fence = set(), False
    for l in open(owner, encoding="utf-8", errors="replace"):
        s = l.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and not re.match(r"^[:\-\s]+$", cells[0]):
                toks.update(m.group(1) for m in BTICK.finditer(cells[0]))
        m = re.match(r"^#{2,6}\s+`?([A-Za-z][\w\-./]{2,40})`?\s*$", s)
        if m:
            toks.add(m.group(1))
        m = re.match(r"^[-*]\s+\*\*([^*]{2,40})\*\*\s*[:\u2014\u2013-]", s)
        if m:
            toks.add(m.group(1).strip())
    return {t for t in toks if len(t) >= 3 and t.lower() not in GENERIC_OWNED}


def uses_token(text, tok):
    if re.search(r"`" + re.escape(tok) + r"`", text):
        return True
    if ("_" in tok or (tok.isupper() and len(tok) >= 4)) and re.search(r"(?<![\w-])" + re.escape(tok) + r"(?![\w-])", text):
        return True
    return False


def check_refs(owners, scopes):
    owners_abs = {os.path.abspath(o): o for o in owners}
    tokens = {oa: owned_tokens(oa) for oa in owners_abs}
    definers = {}                                   # token -> owners that define it
    for oa, toks in tokens.items():
        for tk in toks:
            definers.setdefault(tk, set()).add(oa)
    problems = []
    for sc in scopes:
        for p in walk(sc):
            if not p.endswith(DOC_EXT) or os.path.abspath(p) in owners_abs:
                continue
            text = open(p, encoding="utf-8", errors="replace").read()
            linked = set()
            for m in LINK.finditer(text):
                tgt = m.group(1).split("#")[0]
                if tgt and not re.match(r"^(https?:|mailto:)", tgt):
                    linked.add(os.path.abspath(os.path.join(os.path.dirname(p), tgt)))
            missing = {}                            # owner -> tokens used whose every defining owner is unlinked
            for tk, defs in definers.items():
                if uses_token(text, tk) and not (defs & linked):
                    for oa in sorted(defs)[:1]:
                        missing.setdefault(oa, []).append(tk)
            for oa, used in missing.items():
                used.sort()
                problems.append(f"{os.path.relpath(p)}: uses {', '.join(used[:5])}{' …' if len(used) > 5 else ''} from {os.path.relpath(oa)} but never links to it")
    return sorted(problems)

def run(cmd, timeout):
    t0 = time.time()
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        tail = (r.stdout + r.stderr).strip().splitlines()[-12:]
        return {"cmd": cmd, "code": r.returncode, "tail": tail, "seconds": round(time.time() - t0, 1)}
    except subprocess.TimeoutExpired:
        return {"cmd": cmd, "code": 124, "tail": ["timeout"], "seconds": timeout}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    b = sub.add_parser("baseline")
    b.add_argument("--out", required=True)
    b.add_argument("--cmd", action="append", default=[])
    b.add_argument("--docs", action="extend", nargs="+", default=[])
    b.add_argument("--inventory", action="extend", nargs="+", default=[])
    b.add_argument("--no-anchors", action="store_true")
    b.add_argument("--timeout", type=int, default=900)
    c = sub.add_parser("compare")
    c.add_argument("--baseline", required=True)
    c.add_argument("--strict", action="store_true")
    c.add_argument("--timeout", type=int, default=900)
    r = sub.add_parser("refs")
    r.add_argument("--owner", action="append", required=True)
    r.add_argument("--scope", action="extend", nargs="+", required=True)
    r.add_argument("--warn-only", action="store_true")
    a = ap.parse_args()

    if a.mode == "refs":
        bad = check_refs(a.owner, a.scope)
        for x in bad:
            print("MISSING REFERENCE  " + x)
        print(f"RESULT: {len(bad)} concrete file(s) use an owner's identifiers without referencing the owner" if bad else "RESULT: every concrete that uses an owner's identifiers links to it")
        return 0 if (not bad or a.warn_only) else 1

    if a.mode == "baseline":
        data = {"cmds": [run(x, a.timeout) for x in a.cmd], "docs": {d: broken_links(d, not a.no_anchors) for d in a.docs}, "no_anchors": a.no_anchors,
                "inventory_roots": a.inventory, "inventory": inventory(a.inventory) if a.inventory else {}}
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(data, open(a.out, "w"), indent=1)
        print(f"baseline written to {a.out}")
        for r in data["cmds"]:
            print(f"  cmd {'OK ' if r['code'] == 0 else 'FAIL'} ({r['code']}) {r['cmd']}")
        for d, v in data["docs"].items():
            print(f"  docs {d}: {len(v)} broken link(s) already present")
        if data["inventory"]:
            print("  inventory: " + ", ".join(f"{k} {len(v)}" for k, v in data["inventory"].items()))
        return 0

    base = json.load(open(a.baseline))
    bad = 0
    for r0 in base["cmds"]:
        r1 = run(r0["cmd"], a.timeout)
        if r0["code"] == 0 and r1["code"] != 0:
            bad += 1
            print(f"REGRESSION  command now fails ({r1['code']}): {r0['cmd']}")
            print("    " + "\n    ".join(r1["tail"][-8:]))
        elif r0["code"] != 0 and r1["code"] == 0:
            print(f"improved    command now passes: {r0['cmd']}")
        else:
            print(f"same        {r0['cmd']} -> exit {r1['code']}")
    for d, before in base["docs"].items():
        new = sorted(set(broken_links(d, not base.get("no_anchors", False))) - set(before))
        if new:
            bad += len(new)
        print(f"{'REGRESSION' if new else 'same      '}  docs {d}: {len(new)} new broken link(s)")
        for x in new[:20]:
            print("    " + x)
    lost_total = 0
    if base.get("inventory"):
        now = inventory(base["inventory_roots"])
        for k, before in base["inventory"].items():
            lost, added = sorted(set(before) - set(now[k])), sorted(set(now[k]) - set(before))
            lost_total += len(lost)
            print(f"literals/{k}: lost {len(lost)}, added {len(added)}")
            for x in lost[:25]:
                print(f"    LOST  {x[:110]}")
            for x in added[:25]:
                print(f"    ADDED {x[:110]}")
        if lost_total or any(now[k] != base['inventory'][k] for k in now):
            print("A correct refactoring MOVES literals to their owner. Explain every LOST and ADDED item above or restore it.")
    if bad or (a.strict and lost_total):
        print("RESULT: not safe (see REGRESSION / LOST above)")
        return 1
    print("RESULT: no regressions detected")
    return 0


if __name__ == "__main__":
    sys.exit(main())

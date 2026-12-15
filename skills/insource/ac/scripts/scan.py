#!/usr/bin/env python3
"""
ac scan: find Abstraction-Concrete opportunities in docs and source code.

Heuristic evidence, not verdicts: every candidate still needs judgment (see references/judging.md).
Detects: duplicate regions (exact, and "same shape, different literals"), repeated literals
(numbers, strings, colors, URLs), repeated vocabularies (the same set of options used in several
places), repeated sentences / sentence templates (docs), the same term defined in several places,
repeated table schemas, near-duplicate files, and (if git is present) files that change together.

Usage:
  <python3> scan.py PATH [PATH ...] [--top 40] [--format md|json] [--out FILE]
                  [--kinds doc,code,config,style,markup,sql] [--exclude GLOB ...]
                  [--min-occ 3] [--no-git]
No third-party dependencies. Language coverage: see EXT_KIND; the line-level heuristics (comments, imports, string literals,
match/case/when arms) cover the common syntax families. Where a language is not covered, use references/manual-scan.md.
"""
import argparse, collections, fnmatch, json, os, re, subprocess, sys
from difflib import SequenceMatcher

EXCLUDE_DIRS = {"node_modules", "dist", "build", "out", "target", "vendor", "venv", "env", "__pycache__",
                "coverage", "third_party", "bower_components", "Pods", "site-packages", "bin", "obj"}
EXT_KIND = {}
for k, exts in {
    "doc": ".md .mdx .rst .txt .adoc .org .tex",
    "code": ".py .js .jsx .mjs .cjs .ts .tsx .go .rs .java .kt .kts .rb .php .cs .fs .vb .c .cc .cpp .cxx .h .hpp .m .mm .swift .scala .sh .bash .zsh .ps1 .lua .dart .vue .svelte .ex .exs .erl .hrl .clj .cljs .cljc .hs .ml .mli .jl .r .pl .pm .zig .nim .groovy .gradle .cr .tf .hcl .proto .graphql .gql .sv .v .vhd",
    "config": ".json .jsonc .json5 .yaml .yml .toml .ini .cfg .env .xml .properties .plist .tfvars",
    "style": ".css .scss .sass .less .styl",
    "markup": ".html .htm .xhtml .hbs .ejs .njk .jinja .j2 .tpl .twig .erb .haml .pug .liquid .mustache",
    "sql": ".sql",
}.items():
    for e in exts.split():
        EXT_KIND[e] = k
MAX_BYTES = 1_000_000

TRIVIAL = re.compile(r"^[\s{}()\[\];,:<>/\\*#\-=|`~.+_]*$")
IMPORTLIKE = re.compile(r"^(import |from \S+ import |using |use |open |alias |namespace |require\b|require_once|require_relative|include\b|include_once|extern crate|mod \w+;|#include|#import|#pragma|package |export \* from|@import|@use|@require|%include)")
COMMENTLIKE = re.compile(r"^(//|#|\*|/\*|\*/|--|<!--|-->|;|%|\(\*|\*\))")
BULLET = re.compile(r"^([-*+]|\d+\.)\s+")
STR = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'')
STR_ANY = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\\n]|\\.)*`|“[^”\n]*”')
NUM = re.compile(r"(?<![\w.#/-])-?\d+(?:\.\d+)?%?(?![\w])")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
LIT = re.compile(r'#[0-9a-fA-F]{3,8}\b|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\\n]|\\.)*`|(?<![\w.#/-])-?\d+(?:\.\d+)?%?(?![\w])')
NUMU = re.compile(r"(?<![\w.#/\-:])(\d+(?:\.\d+)?)(\s?(?:%|ms|s|px|em|rem|h|hrs?|hours?|days?|d|min|mins?|MB|KB|GB|kB|x|×|cycles?|units?|items?|rows?|requests?|retries|attempts|samples?|points?|weeks?|months?|years?|listings?|users?))?(?![\w.])")
URL = re.compile(r"https?://[^\s)\"'<>\]]+")
BTICK = re.compile(r"`([A-Za-z_][\w\-./:<>]{2,30})`")
DISC = re.compile(r"""(?:==|===|!=|!==|\bcase|\bwhen|\bis|\bin|\.equals\(|\.get\(|\beq\()\s*\(?\s*[\[(]?\s*(["'])([A-Za-z][\w \-./]{0,38})\1|(["'])([A-Za-z][\w \-./]{0,38})\3\s*(?:=>|->)""")
NOISE_STR = {"use strict", "utf-8", "utf8", "application/json", "text/plain", "text/html", "content-type", "true", "false", "null", "undefined"}
NATURAL = {"24", "60", "100", "1000", "12", "365", "24h", "24hours", "24hrs", "100%", "7days", "60s", "60min", "1000ms", "12months"}
GENERIC_TERMS = {"input", "inputs", "output", "outputs", "example", "examples", "note", "notes", "why", "status", "default",
                 "type", "name", "value", "description", "returns", "usage", "see", "when", "how", "what", "basis", "fills"}
OWNER_HINT = re.compile(r"(const|config|setting|token|theme|enum|schema|registry|catalog|glossary|_states|_conventions|_interactions|_helpers|_context)", re.I)


def iter_files(paths, kinds, excludes):
    seen = set()
    for root in paths:
        if os.path.isfile(root):
            ext = os.path.splitext(root)[1].lower()
            k = EXT_KIND.get(ext)
            if k in kinds:
                yield root, k
            continue
        for dp, dn, fn in os.walk(root):
            dn[:] = sorted(d for d in dn if d not in EXCLUDE_DIRS and not d.startswith("."))
            for f in sorted(fn):
                p = os.path.join(dp, f)
                k = EXT_KIND.get(os.path.splitext(f)[1].lower())
                if not k or k not in kinds or p in seen:
                    continue
                if f.endswith((".min.js", ".min.css", ".lock", "-lock.json", ".map")):
                    continue
                if any(fnmatch.fnmatch(p, g) for g in excludes):
                    continue
                try:
                    if os.path.getsize(p) > MAX_BYTES:
                        continue
                except OSError:
                    continue
                seen.add(p)
                yield p, k


def read_lines(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def prep(lines, kind):
    """-> [(lineno, normalized text)] with trivial, import and comment-only lines dropped."""
    out, fence = [], False
    for i, l in enumerate(lines, 1):
        s = " ".join(l.strip().split())
        if kind == "doc":
            if s.startswith("```"):
                fence = not fence
            s = BULLET.sub("", s)
        if len(s) < 4 or TRIVIAL.match(s):
            continue
        if kind in ("code", "style", "sql", "markup") and (IMPORTLIKE.match(s) or COMMENTLIKE.match(s)):
            continue
        out.append((i, s))
    return out


def shape(s):
    s = HEX.sub("C", s)
    s = STR_ANY.sub("S", s)
    return NUM.sub("N", s)


def find_regions(db, key, K, minL):
    keyed = {f: [key(t) for _, t in rows] for f, rows in db.items()}
    groups = collections.defaultdict(list)
    for f, ks in keyed.items():
        for i in range(len(ks) - K + 1):
            groups[hash(tuple(ks[i:i + K]))].append((f, i))
    covered, regions = set(), []
    for f in sorted(keyed):
        ks = keyed[f]
        for i in range(len(ks) - K + 1):
            if (f, i) in covered:
                continue
            occs = groups[hash(tuple(ks[i:i + K]))]
            if len(occs) < 2:
                continue
            ok = []
            for g, j in occs:
                if keyed[g][j:j + K] != ks[i:i + K]:
                    continue
                if any(g == h and abs(j - m) < K for h, m in ok):
                    continue
                ok.append((g, j))
            if len(ok) < 2:
                continue
            L = K
            while True:
                nxt = [keyed[g][j + L] if j + L < len(keyed[g]) else None for g, j in ok]
                if None in nxt or len(set(nxt)) != 1:
                    break
                L += 1
            for g, j in ok:
                for t in range(j, j + L - K + 1):
                    covered.add((g, t))
            if L < minL or any(g == h and 0 < abs(j - m) < L for a, (g, j) in enumerate(ok) for h, m in ok[a + 1:]):
                continue
            regions.append({"occs": [(g, j, L) for g, j in ok], "L": L})
    return regions


def loc(db, g, j, L):
    rows = db[g]
    return (g, rows[j][0], rows[j + L - 1][0])


def co_changes(files, root_hint):
    """pairwise co-change counts among files from recent git history (best effort)."""
    try:
        top = subprocess.run(["git", "-C", root_hint, "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=10).stdout.strip()
        if not top:
            return None
        out = subprocess.run(["git", "-C", top, "log", "--name-only", "--pretty=format:@@", "-n", "400"], capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return None
    commits, cur = [], set()
    for ln in out.splitlines():
        if ln == "@@":
            if cur:
                commits.append(cur)
            cur = set()
        elif ln.strip():
            cur.add(os.path.realpath(os.path.join(top, ln.strip())))
    if cur:
        commits.append(cur)
    want = {os.path.realpath(f) for f in files}
    pairs = collections.Counter()
    for c in commits:
        w = sorted(c & want)
        for a in range(len(w)):
            for b in range(a + 1, len(w)):
                pairs[(w[a], w[b])] += 1
    return pairs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--out")
    ap.add_argument("--kinds", default="doc,code,config,style,markup,sql")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--min-occ", type=int, default=3)
    ap.add_argument("--no-git", action="store_true")
    a = ap.parse_args()
    kinds = set(a.kinds.split(","))

    files = list(iter_files(a.paths, kinds, a.exclude))
    kind_of = dict(files)
    raw = {f: read_lines(f) for f, _ in files}
    db = {f: prep(raw[f], k) for f, k in files}
    cands = []

    def add(type_, ac, title, score, locs, evidence, extra=None):
        c = {"type": type_, "ac": ac, "title": title, "score": round(score, 1), "locations": locs, "evidence": evidence}
        if extra:
            c.update(extra)
        files_ = {l[0] for l in locs}
        hints = [f for f in files_ if OWNER_HINT.search(os.path.basename(f))]
        if hints:
            c["existing_owner_hint"] = sorted(hints)
        cands.append(c)

    # ---------- duplicate regions: exact and same-shape ----------
    for kindset, K, minL in (({"doc", "config"}, 3, 3), ({"code", "style", "sql", "markup"}, 4, 5)):
        sub = {f: r for f, r in db.items() if kind_of[f] in kindset}
        exact_cov = set()
        for r in find_regions(sub, lambda t: t, K, minL):
            locs = [loc(sub, g, j, L) for g, j, L in r["occs"]]
            for g, j, L in r["occs"]:
                exact_cov.update((g, t) for t in range(j, j + L))
            sample = [t for _, t in sub[r["occs"][0][0]][r["occs"][0][1]:r["occs"][0][1] + min(r["L"], 8)]]
            n = len(locs)
            add("duplicate-region", "AC-1" if kindset == {"doc", "config"} else "AC-4",
                f"{r['L']} identical lines in {n} places", r["L"] * (n - 1), locs, sample)
        for r in find_regions(sub, shape, K, minL):
            texts = [[t for _, t in sub[g][j:j + L]] for g, j, L in r["occs"]]
            if all(t == texts[0] for t in texts):
                continue
            lits = [[LIT.findall(x) for x in tx] for tx in texts]
            slots = []
            for ln in range(r["L"]):
                for p in range(len(lits[0][ln])):
                    vals = [lits[o][ln][p] if p < len(lits[o][ln]) else None for o in range(len(texts))]
                    if len(set(vals)) > 1:
                        slots.append(vals)
            if not slots:
                continue
            locs = [loc(sub, g, j, L) for g, j, L in r["occs"]]
            n = len(locs)
            sample = texts[0][:6]
            add("shape-duplicate", "AC-4", f"{r['L']} lines repeated {n}x, differing only in {len(slots)} literal slot(s)",
                r["L"] * (n - 1) * 0.8, locs, sample, {"slots": [s[:6] for s in slots[:10]]})

    # ---------- repeated literals ----------
    lits = collections.defaultdict(lambda: collections.defaultdict(list))   # class -> key -> [(file,line,text)]
    for f, k in files:
        fence = False
        for i, l in enumerate(raw[f], 1):
            s = l.strip()
            if k == "doc" and s.startswith("```"):
                fence = not fence
            if not s or (k in ("code", "style", "sql", "markup") and (IMPORTLIKE.match(s))):
                continue
            body = BULLET.sub("", s) if k == "doc" else s
            body = re.sub(r"^#{1,6}\s*\d+(\.\d+)*\.?\s", "", body)
            def ctx_of(pos):
                return " ".join(re.findall(r"[A-Za-z_]+", body[:pos])[-2:]).lower()
            for m in URL.finditer(body):
                lits["url"][m.group(0).rstrip(".,;")].append((f, i, s[:100], ctx_of(m.start())))
            for m in HEX.finditer(body):
                lits["color"][m.group(0).lower()].append((f, i, s[:100], ctx_of(m.start())))
            probe = URL.sub(" ", body)
            for m in NUMU.finditer(probe):
                val, unit = m.group(1), (m.group(2) or "").strip()
                try:
                    x = float(val)
                except ValueError:
                    continue
                if not unit and "." not in val and x < 10:
                    continue
                if not unit and "." not in val and 1900 <= x <= 2100:
                    continue
                if k == "doc" and not unit and "." not in val and x < 20:
                    continue
                key_ = (val + unit).replace(" ", "").lower()
                if key_ in NATURAL:
                    continue
                lits["number"][key_].append((f, i, s[:100], ctx_of(m.start())))
            for m in (STR_ANY if k == "doc" else STR).finditer(probe):
                v = m.group(0)[1:-1].strip()
                if k == "doc" and not (m.group(0)[0] in '"“' and " " in v):
                    continue
                if k == "doc" and fence:
                    continue
                if 4 <= len(v) <= 80 and v.lower() not in NOISE_STR and re.search(r"[A-Za-z]", v) and "${" not in v:
                    lits["string"][v].append((f, i, s[:100], ctx_of(m.start())))
    lit_ac = {"number": "AC-2", "color": "AC-2", "string": "AC-8", "url": "AC-9"}
    for cls, table in lits.items():
        for key, occs in table.items():
            uniq = sorted({(f, i): (f, i, tx, cx) for f, i, tx, cx in occs}.values())
            nfiles = len({f for f, _, _, _ in uniq})
            need = 2 if cls in ("color", "url") else a.min_occ
            if len(uniq) < need or (nfiles < 2 and len(uniq) < 5):
                continue
            ctxs = collections.Counter(cx for _, _, _, cx in uniq if cx)
            share = (ctxs.most_common(1)[0][1] / len(uniq)) if ctxs else 0.0
            w = {"number": 3, "color": 3, "string": 2, "url": 2}[cls]
            base = (len(uniq) - 1) * w + nfiles
            score = base * (0.4 + share) if cls in ("number", "string") else base
            add("repeated-literal", lit_ac[cls], f"{cls} {key!r} appears {len(uniq)}x in {nfiles} file(s)", score,
                [(f, i, i) for f, i, _, _ in uniq[:12]], [tx for _, _, tx, _ in uniq[:4]],
                {"literal": key, "class": cls, "contexts": [f"{c!r} x{n}" for c, n in ctxs.most_common(3)], "same_context_share": round(share, 2)})

    # ---------- repeated vocabularies (the same set of options used in several places) ----------
    clusters = []   # (file, startline, endline, frozenset)
    def add_cluster(f, s, e, st, need):
        if len(st) >= need:
            clusters.append((f, s, e, frozenset(st)))
    for f, k in files:
        rows = raw[f]
        if k == "doc":
            specs = [(1, 4, lambda l: {m.group(1) for m in BTICK.finditer(l)})]
        elif k in ("code", "markup"):
            def disc(l):
                out = set()
                for m in DISC.finditer(l):
                    out.add(m.group(2) or m.group(4))
                return out
            def lst(l):
                v = {m.group(0)[1:-1] for m in STR.finditer(l) if re.fullmatch(r"[A-Za-z][\w \-./]{1,38}", m.group(0)[1:-1])}
                return v if len(v) >= 3 else set()
            specs = [(6, 3, disc), (1, 3, lst)]
        else:
            continue
        for gap, need, ex in specs:
            cur, start, last = set(), None, -99
            for i, l in enumerate(rows, 1):
                vals = ex(l)
                if vals:
                    if i - last > gap:
                        add_cluster(f, start, last, cur, need)
                        cur, start = set(), i
                    cur |= vals
                    last = i
            add_cluster(f, start, last, cur, need)
    used, vocab_members = set(), set()
    for x in range(len(clusters)):
        if x in used:
            continue
        grp = [x]
        for y in range(x + 1, len(clusters)):
            if y in used:
                continue
            A, B = clusters[x][3], clusters[y][3]
            if len(A & B) / len(A | B) >= 0.75:
                grp.append(y)
        locs_ = [(clusters[g][0], clusters[g][1], clusters[g][2]) for g in grp]
        if len(grp) >= 2 and len({(l[0], l[1]) for l in locs_}) >= 2:
            used.update(grp)
            vocab = sorted(set.intersection(*[set(clusters[g][3]) for g in grp]) or clusters[grp[0]][3])
            vocab_members.update(vocab)
            add("repeated-vocabulary", "AC-3", f"the same {len(vocab)} options are branched on / listed in {len(grp)} places",
                len(vocab) * 3 * (len(grp) - 1), locs_, [", ".join(vocab[:14])], {"vocabulary": vocab})
    # drop literal candidates that are just members of a detected vocabulary, or sit inside duplicate regions
    dup_cov = {(l[0], n) for c in cands if c["type"] in ("duplicate-region", "shape-duplicate") for l in c["locations"] for n in range(l[1], l[2] + 1)}
    keep = []
    for c in cands:
        if c["type"] == "repeated-literal":
            if c["class"] == "string" and c["literal"] in vocab_members:
                continue
            inside = sum(1 for l in c["locations"] if (l[0], l[1]) in dup_cov)
            if c["locations"] and inside / len(c["locations"]) >= 0.8:
                continue
        keep.append(c)
    cands[:] = keep

    # ---------- docs: repeated sentences, term definitions, table schemas ----------
    sent = collections.defaultdict(list)
    shapes = collections.defaultdict(list)
    terms = collections.defaultdict(list)
    tables = collections.defaultdict(list)
    for f, k in files:
        if k != "doc":
            continue
        fence = False
        rows = raw[f]
        for i, l in enumerate(rows, 1):
            s = l.strip()
            if s.startswith("```"):
                fence = not fence
                continue
            if fence or not s:
                continue
            if s.startswith("|") and i < len(rows) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", rows[i]):
                cols = [c.strip().lower() for c in s.strip("|").split("|")]
                if len(cols) >= 3:
                    tables[tuple(cols)].append((f, i, i))
            if s.startswith("|") or s.startswith("#"):
                continue
            body = BULLET.sub("", s)
            for m in re.finditer(r"^\*\*([^*]{2,40})\*\*\s*[:—–-]\s*(.{15,})$", body):
                terms[m.group(1).strip().lower()].append((f, i, m.group(2)))
            for m in re.finditer(r"^`([^`]{2,40})`\s*[:—–-]\s+(.{15,})$", body):
                terms[m.group(1).strip().lower()].append((f, i, m.group(2)))
            for part in re.split(r"(?<=[.!?])\s+", body):
                t = re.sub(r"[*_`]", "", part).strip().lower()
                if len(t) >= 50 and len(t.split()) >= 8:
                    sent[t].append((f, i, part))
                    shapes[re.sub(r"\d+(\.\d+)?", "N", shape(part).lower())].append((f, i, part))
    region_cov = {(l[0], n) for c in cands if c["type"] in ("duplicate-region", "shape-duplicate") for l in c["locations"] for n in range(l[1], l[2] + 1)}
    seen_sent_lines = set()
    for t, occs in sent.items():
        occs = [o for o in occs if (o[0], o[1]) not in region_cov]
        if len(occs) >= 2 and len({o[0] for o in occs}) >= 1 and len({(o[0], o[1]) for o in occs}) >= 2:
            seen_sent_lines.update((o[0], o[1]) for o in occs)
            add("repeated-sentence", "AC-1", f"the same sentence appears {len(occs)}x", (len(occs) - 1) * len(t) / 30,
                [(o[0], o[1], o[1]) for o in occs], [occs[0][2][:160]])
    for t, occs in shapes.items():
        occs = [o for o in occs if (o[0], o[1]) not in region_cov and (o[0], o[1]) not in seen_sent_lines]
        if len(occs) >= 3 and len({o[2] for o in occs}) > 1:
            add("sentence-template", "AC-1", f"one sentence pattern repeated {len(occs)}x with different values",
                (len(occs) - 1) * len(t) / 40, [(o[0], o[1], o[1]) for o in occs[:12]], [o[2][:140] for o in occs[:3]])
    for term, occs in terms.items():
        if term in GENERIC_TERMS or len({o[0] for o in occs}) < 2:
            continue
        defs = [o[2] for o in occs]
        sims = [SequenceMatcher(None, defs[x], defs[y]).ratio() for x in range(len(defs)) for y in range(x + 1, len(defs))]
        lo = min(sims) if sims else 1
        add("term-definition", "AC-12", f"term {term!r} is defined in {len({o[0] for o in occs})} files ({'identical' if lo > 0.97 else 'diverged'}, min similarity {lo:.2f})",
            3 + (1 - lo) * 6, [(o[0], o[1], o[1]) for o in occs[:8]], [d[:120] for d in defs[:3]])
    for cols, occs in tables.items():
        files_ = {o[0] for o in occs}
        if len(files_) >= 3:
            add("table-schema", "AC-11", f"the same table schema {list(cols)} appears in {len(files_)} files", len(files_) * 0.5, occs[:10],
                [" | ".join(cols)], {"note": "usually the slot structure of one abstraction: fine if an owner defines the schema"})

    # ---------- near-duplicate files ----------
    sh = {}
    for f, rows in db.items():
        ks = [t for _, t in rows]
        sh[f] = {hash(tuple(ks[i:i + 3])) for i in range(len(ks) - 2)}
    inv = collections.defaultdict(list)
    for f, s in sh.items():
        for h in s:
            inv[h].append(f)
    pair = collections.Counter()
    for h, fs in inv.items():
        if 1 < len(fs) <= 12:
            for x in range(len(fs)):
                for y in range(x + 1, len(fs)):
                    pair[(fs[x], fs[y])] += 1
    for (x, y), n in pair.items():
        if len(sh[x]) < 15 or len(sh[y]) < 15 or kind_of[x] != kind_of[y]:
            continue
        j = n / (len(sh[x]) + len(sh[y]) - n)
        if j >= 0.5:
            add("similar-files", "AC-4/AC-6/AC-7", f"files are {int(j * 100)}% similar", j * min(len(sh[x]), len(sh[y])) / 4,
                [(x, 1, len(db[x])), (y, 1, len(db[y]))], [f"{os.path.basename(x)} ~ {os.path.basename(y)}"], {"similarity": round(j, 2)})

    # ---------- co-change evidence ----------
    if not a.no_git:
        involved = {l[0] for c in cands for l in c["locations"]}
        cc = co_changes(involved, os.path.dirname(os.path.abspath(a.paths[0])) if os.path.isfile(a.paths[0]) else a.paths[0]) if involved else None
        if cc:
            for c in cands:
                fs = sorted({os.path.realpath(l[0]) for l in c["locations"]})
                best = max((cc.get((fs[x], fs[y]), 0) for x in range(len(fs)) for y in range(x + 1, len(fs))), default=0)
                if best:
                    c["co_changed_commits"] = best
                    c["score"] = round(c["score"] + min(best, 10) * 1.5, 1)

    cands.sort(key=lambda c: -c["score"])
    for n, c in enumerate(cands, 1):
        c["id"] = f"C{n:02d}"
    counts = collections.Counter(c["type"] for c in cands)
    summary = {"files_scanned": len(files), "candidates": len(cands), "by_type": dict(counts)}
    shown = cands[:a.top]

    if a.format == "json":
        text = json.dumps({"summary": summary, "candidates": shown}, indent=1, ensure_ascii=False)
    else:
        L = [f"# ac scan\n", f"Files scanned: {summary['files_scanned']} · candidates: {summary['candidates']} (showing top {len(shown)})",
             "By type: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
             "_Heuristic evidence. Judge each with references/judging.md before changing anything._", ""]
        for c in shown:
            L.append(f"## {c['id']} · {c['type']} · {c['ac']} · score {c['score']}")
            L.append(c["title"])
            if c.get("existing_owner_hint"):
                L.append(f"- existing owner hint: {', '.join(c['existing_owner_hint'])}")
            if c.get("co_changed_commits"):
                L.append(f"- changed together in {c['co_changed_commits']} recent commits")
            if c.get("note"):
                L.append(f"- note: {c['note']}")
            if c.get("contexts"):
                L.append(f"- seen after: {', '.join(c['contexts'])} (same-context share {c['same_context_share']}; high = one shared concept, low = coincidence)")
            L.append("- where: " + "; ".join(f"{os.path.relpath(l[0])}:{l[1]}-{l[2]}" for l in c["locations"][:6]) + (" …" if len(c["locations"]) > 6 else ""))
            if c.get("slots"):
                L.append("- varying slots (values per occurrence): " + " | ".join(str(s) for s in c["slots"][:4]))
            if c["evidence"]:
                L.append("```")
                L.extend(e[:160] for e in c["evidence"][:6])
                L.append("```")
            L.append("")
        text = "\n".join(L)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {a.out}: {summary}")
    else:
        try:
            print(text)
        except BrokenPipeError:
            pass


if __name__ == "__main__":
    sys.exit(main())

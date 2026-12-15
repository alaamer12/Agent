# Scanning and verifying without the scripts

The scripts are accelerators, not requirements. They need a Python 3 interpreter; if it is missing, or the project uses a
language or format the scripts cover poorly, do the same checks with whatever search and diff tools exist. The tool names
below are **examples** (`[ripgrep]`, `[grep]`, `[git]`, an editor's search, an IDE's "find duplicates"); any equivalent works,
and a hybrid of them is equally valid.

## Contents
- Finding opportunities · Judging cheaply · Verifying a change

## Finding opportunities (per signal)

| signal | idea | example commands (adapt the pattern to the language) |
|---|---|---|
| repeated numbers (AC-2) | list numeric literals with units, count, sort | `[rg -o --no-filename '\b[0-9]+(\.[0-9]+)?\s?(%\|ms\|s\|px\|h\|days?)?\b' \| sort \| uniq -c \| sort -rn \| head -50]`, then `[rg -n '<value>']` to see the contexts |
| repeated strings (AC-8, AC-9) | list quoted literals of useful length, count | `[rg -o --no-filename '"[^"]{4,80}"' \| sort \| uniq -c \| sort -rn \| awk '$1>=3']` (use `'` or backticks for languages that quote that way) |
| repeated colors (AC-2, AC-7) | list color literals | `[rg -o -i '#[0-9a-f]{3,8}\b' \| sort \| uniq -c \| sort -rn]` |
| parallel branches (AC-3) | list the option literals used in comparisons and match arms, then see which sets recur | `[rg -n 'case "|== "|"[A-Za-z_]+" *(=>|->)|when "']` and compare the sets by eye |
| duplicate blocks (AC-4) | a clone detector if the ecosystem has one, else pairwise diff of suspicious files | `[jscpd]`, `[PMD CPD]`, `[dupl]`, an IDE's duplicate inspection, `[git diff --no-index a b]` |
| repeated sentences (AC-1, docs) | extract long sentences, report duplicates | `[rg -N -o '[A-Z][^.]{50,}\.' docs \| sort \| uniq -d]` |
| term defined twice (AC-12) | list definition-shaped lines, group by term | `[rg -n '^\s*[-*]?\s*\*\*[^*]+\*\*\s*[:—-]']` |
| repeated tables (AC-11) | list table header rows, group | `[rg -n '^\|.*\|\s*$' -A1 docs]` and look for equal header rows |
| similar files (AC-4/6/7) | compare sizes and names of per-case files, then diff pairs | `[diff -u a b \| wc -l]` |
| changed together | files that appear in the same commits | `[git log --name-only --pretty=format:@@ -n 400]`, then count co-occurrence |

Then do the **read-through** (`judging.md`, lens questions); it is needed with or without scripts.

## Verifying a change

| check | without `verify.py` |
|---|---|
| project commands | run the tests, build, lint and type-check before and after; save both outputs |
| literals preserved | run the literal listings above on the scope before and after and `[diff]` them: a value that disappeared must be explained |
| docs references to owners | list files that use an owner's ids, then those that lack a link to it: `[rg -l 'LOW_HISTORY' docs]` versus `[rg -L '_states.md' <those files>]` |
| docs links | a link checker of the docs system, such as `[lychee]` or `[markdown-link-check]`, or the docs build's own broken-link report |
| docs anchors | the docs build's warnings; or search for the old heading id |
| rendered output | compare screenshots, generated HTML or the resolved configuration before and after |

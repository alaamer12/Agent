---
name: document
version: 2.0.1
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
lint-accept:
  single-language: "labeled fences are shell invocations of local preview/lint commands; the skill is language-agnostic."
description: 'Markdown documents: five jobs, the default entry whenever a task produces, restructures, shortens or rewords a document - self-invoked. WRITE a new document (normal/comprehensive/concise) to the user''s purpose and evidence rules. REORGANIZE a messy doc set into one-concern-per-file with a README per directory as the map. SEPARATE the subject the user names into its own readable document. SUMMARIZE without losing meaning (normal/extreme): TL;DR, executive summary, digest, recap. REPHRASE sentence by sentence - improve grammar, flow and word choice inside each sentence; structure, claims and voice preserved; return the reworded text alone. Triggers: ''write a report about X'', ''refactor these docs'', ''summarize this'', ''rephrase this'', ''what went wrong''. Each job loads only its own method. Restructuring pair: separate first, then reorganize. POSTMORTEM, incident report, RCA, bug write-up: the `postmortem` method owns them; job A writes prose. Not for code, slides, or spreadsheets.'
when_to_use: Any task that produces, restructures, shortens or rewords a Markdown document — writing one, reorganizing a doc set, giving a named subject its own document, summarizing/condensing a source, rephrasing sentences without touching structure, or writing a postmortem / incident report / RCA through its postmortem method — whether or not the user names this skill.
argument-hint: "[what to write, the docs to reorganize, the seam to cut, the source to summarize, the incident to write up, or the text to rephrase]"
---

# Document

Five jobs on Markdown documents. Use this skill on your own whenever a task produces, restructures,
shortens or rewords a document — the user rarely names the job.

## Which job

| The request looks like | Job | Load |
|---|---|---|
| "write a document/report about X", "give me a transcript of what we did", "document this investigation" | **A — write** | `references/write.md` |
| "refactor these docs", "reorganize the docs folder", "these files are a mess", "our docs keep repeating the same stuff", "give this folder a proper structure" | **B — reorganize a set** | `references/reorganize.md` + `references/restructuring-rules.md` |
| "separate the state machine from the architecture doc", "give X its own document", "X shouldn't live inside Y's doc", "this file documents two things" | **C — separate the named seam** | `references/separate.md` + `references/restructuring-rules.md` |
| "summarize this", "condense", "distill", "TL;DR", "executive summary", "digest", "recap", "shorten this" | **D — summarize** | `references/summarize.md` |
| "rephrase this", "word these sentences better", "fix the awkward phrasing" — same length, same structure, better sentences | **E — rephrase** | `references/rephrase.md` |
| "write a postmortem", "incident report", "RCA", "what went wrong", "bug write-up" | **A + method** | [`postmortem/method.md`](postmortem/method.md) (prose via `references/write.md`) |
| "split this doc up", no subject named | One question: **which subject must stand alone?** Named → C. Only "it's too big / unfocused" → B. | |
| Both restructuring complaints at once | **C first, then B** — reorganizing first moves content around a seam you then cut again | both |
| Removing AI-flavored writing specifically | **E** with the Anti-AI Gate (`references/anti-ai-gate.md`) applied to strip tells, em-dashes, and filler while keeping sentence boundaries | `references/rephrase.md` + `references/anti-ai-gate.md` |

The line between B and C: in **B you find the boundaries** by reading the whole set; in **C the user has already named the boundary** and your work is to cut exactly there. Inventing a seam in C is a failure even when the result is tidier.

The line between D and E: **D makes it smaller** (selects what survives, may restructure); **E keeps everything** and improves only inside each sentence — never merges, splits, or trims. "Rephrase" is not a euphemism for "summarize".

## Translation is not a job

Agents translate natively - no method file, nothing to load. When a request is "translate this document", just do it, under four general rules:

- the source's Markdown skeleton survives exactly as job E preserves it: same headings, lists, blocks, order, and sentence boundaries where the target language allows them;
- code, commands, paths, numbers, ids and quoted literals stay **verbatim** - they are not prose;
- a term the project's glossary defines translates **as that term** consistently (see `glossary-md`); an undefined contested term is asked once, not improvised per occurrence;
- the output is the translated text alone - same discipline as E: no preface, no commentary, no change log.

## Load exactly one job

The five jobs share nothing operational. The table above names one job file per job; load that file and nothing else.

- A summarize request never reads the writing, reorganizing, separation or rephrasing material, and a write request never reads the restructuring rules. Each job file is self-sufficient. A rephrase job reads nothing about compression or structure changes — its whole discipline is staying inside the sentence.
- Modes belong to their job and are named in the request. **Write:** normal (default), comprehensive, concise. **Summarize:** normal (default) or extreme, plus reserved vs. custom output structure. A mode selects a reference *inside* that job's file — it never pulls in another job.
- Only the two restructuring jobs share one file (`references/restructuring-rules.md`), and only they load it.
- A **genre method** is not a sixth job: it is job A plus that genre's own structure, evidence rules and artifacts. A postmortem request loads `references/write.md` **and** `postmortem/method.md`, and nothing else.

## The jobs, one line each

### A — write · `references/write.md`

Produces a document that does not exist yet, matching the user's purpose, audience, scope and detail; never invents evidence; loads one style reference (normal, comprehensive, concise).

### B — reorganize a set · `references/reorganize.md`

Turns a messy set of existing docs into one concern per file with a README per directory as the local map. Read everything, map concerns, design the tree, get the plan approved, then migrate. Its full procedure — including when to load the structuring conventions, the plan template and the self-check — is in the file.

### C — separate the named seam · `references/separate.md`

Gives the subject the user named its own independently readable document while the real relationship survives as accurate cross-references. Full procedure, independence bar and ownership rules are in the file.

### D — summarize · `references/summarize.md`

Reduces a longer source without losing the meaning the reader needs: read for the point, select per mode, compress ideas rather than sentences, verify against the source. Its reference set, templates, examples and the size-report script are all listed in the file.

### E — rephrase · `references/rephrase.md`

Improves the saying, never the said: sentence-by-sentence work on grammar, naturalness, word choice, flow and concision, with structure, sentence boundaries, claims, certainty and the author's voice preserved. Passes through the Anti-AI Gate (`references/anti-ai-gate.md`) whenever the audience is external or human-facing (stripping em-dashes, filler, buzzwords, and synthetic cadence), followed by a final skeleton pass that restores any drift back toward the source. Output is the rephrased text and nothing else.

### Genre method — postmortem · `postmortem/method.md`

Blameless incident documents (postmortem, incident report, RCA, bug write-up) in **file** or **folder** mode:
the 18-section template, V0–V5 evidence levels, the checksummed artifact package and `pm_check.py` live in the
method. It owns structure and evidence; the prose is job A's, reached through it. No separate `/postmortem`
command exists — `/document` is the entry.

## What this skill is not

| Not this | Go instead |
|---|---|
| Code, scripts, implementation artifacts | the project's own conventions |
| Slides, spreadsheets, PDF or Word output | the dedicated format skills |
| A new project's README | `repo-files` (readme method) |
| Reorganizing code, modules, or source file layout | `senior-refactor` |
| Deciding what a system *should* be | `detailsup`, `dtb` |
| Prose review for AI-sounding writing | `humanizer` (job E rewords within the author's own voice; removing AI tells is a different goal) |

## Layout

```
document/
├── SKILL.md                              this file — job choice, the genre method, and the one-file loading rule
├── references/
│   ├── write.md                          job A procedure + mode table
│   ├── guidelines.md                     write mode: normal
│   ├── comprehensive.md                  write mode: comprehensive
│   ├── concise.md                        write mode: concise
│   ├── reorganize.md                     job B procedure
│   ├── separate.md                       job C procedure
│   ├── restructuring-rules.md            the rules binding B and C only
│   ├── structuring-conventions.md        job B structure and naming principles
│   ├── example-readme.md                 job B worked README and opening contract
│   ├── summarize.md                      job D procedure + reference/template index
│   ├── rephrase.md                       job E procedure + preserve list + skeleton check
│   ├── anti-ai-gate.md                   job E anti-AI gate: 20 rules against synthetic style, tells & filler
│   └── 01-…07-*.md                       job D detail, loaded from summarize.md
├── postmortem/                           genre method: incident reports / RCA → method.md (no SKILL.md)
│   ├── method.md                         18 sections, file vs folder mode, evidence discipline
│   ├── assets/                           postmortem-template.md + the bundled index.html reader
│   ├── references/                       00 evidence levels … 06 review and publish
│   └── scripts/pm_check.py               folder sanitizer + document/folder validator
├── templates/                            B: plan + self-check; D: tldr, executive summary, digest, recap, extreme, conversation
├── examples/                             B: concern-mixing cases; D: normal-vs-extreme, reserved-vs-custom
└── scripts/                              D: size_report.py + fallback
```

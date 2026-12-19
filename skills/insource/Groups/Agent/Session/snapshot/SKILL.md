---
name: snapshot
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: 'Session continuity, one skill two modes over one file set. Flash persists working state before session end, handoff, environment change, loss or context overflow: CONTEXT.md, PLAN.md, SNAPSHOT.md, STATUS.md + append-only SESSIONS.md journal — one job per note, compression never transcript; kebab-case session name + sequence in every note header; Unknown stays Unknown; cross-note consistency checked. Context rebuilds a reliable mental model from docs, source, config, git (5-commit default), these notes and visuals before any work — light (default, read-only) or utter (active verification); docs unverified, conflicts by priority (current state > source > docs > git > notes > history). Shared contract: same filenames, project-root location, session naming, state vocabulary — flash writes what context reads. Triggers: snapshot, flush, save state, hand off, load context, get oriented.'
argument-hint: "[flash|context] [what to capture or reconstruct]"
---

# snapshot — capture and reconstruct working state across sessions

One skill, two modes, one contract. The conversation holds more than the
project's files can recover; **flash** compresses that working context into
persistent notes, and **context** rebuilds a reliable mental model from the
project plus those notes. They are two ends of the same pipe — never let
them drift apart.

## The shared contract (both modes obey it)

- **Files:** `CONTEXT.md`, `PLAN.md`, `SNAPSHOT.md`, `STATUS.md` (the four
  current-state notes) and `SESSIONS.md` (the append-only journal) — at the
  project root, or the project's chosen location for these files.
- **Session identity:** every flash names its session — a kebab-case name
  (2–4 words, what the work actually was) plus a sequence number taken from
  the journal's length. Every note header carries
  `Session: <name> #<n> · <date>`; the journal row carries the same.
- **State vocabulary:** `Completed · In Progress · Partial · Blocked ·
  Not Started · Unknown` — used identically in notes, journal and reports.
  An Unknown stays Unknown; nothing is promoted to fact for tidiness.
- **Journal:** `SESSIONS.md` is append-only — one entry per flash, newest
  last; past entries are never rewritten (corrections are appended as
  amendments). Old note *content* lives in the project's version control —
  the journal is the index, not an archive.
- **Division of labor:** flash captures, context observes. Neither mode
  continues the task itself.

## Modes

| | **flash** | **context** |
|---|---|---|
| Job | Persist working state for the next session/agent | Reconstruct a reliable mental model before work |
| Writes | The four notes + one journal entry | Nothing (see its own mode table) |
| Trigger | Before session end, handoff, environment change, milestone, context loss | Session start, before nontrivial tasks, after compaction |
| Method | [`references/flash.md`](references/flash.md) | [`references/context.md`](references/context.md) |

- No mode given → infer from the request: persisting/handoff language means
  `flash`; orienting/understanding language means `context`. If genuinely
  ambiguous, ask once.
- `context` has its own inner modes — `light` (default, read-only) and
  `utter` (active verification) — detailed in its reference.

## Reference index

| File | Load when |
|---|---|
| `references/flash.md` | Running flash mode: freshness, preservation rules, session identity, handoff goal |
| `references/context.md` | Running context mode: sources, reading order, evidence/confidence, completion criteria |
| `references/note-responsibilities.md` | Writing any note: its include list, exclusions, governing rule |
| `references/consistency-checks.md` | Finishing a flash: cross-note consistency + final validation |
| `assets/note-templates.md` | The copyable skeleton of each note and of the `SESSIONS.md` journal |

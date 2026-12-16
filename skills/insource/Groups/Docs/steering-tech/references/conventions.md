# Conventions & Authoring Gate (`steering-tech`)

> Authoring standards and mandatory per-directory interview gate for `{docs-root}/steering-tech/`. See [`index.md`](index.md).

## 1. Authoring Rules

1. **One fact, one file:** Never duplicate a rule across `shared/` and `<area>/`, or between `steering-tech/` and `steering-perception/` / Specialist Lenses.
2. **Graduation Rule enforcement:** Keep `doctrine/` concise (<1 page per topic) and graduate any topic adopted by a Specialist Lens immediately, leaving one pointer line only.
3. **Upward link direction:** `steering-tech/` links *up* to `steering-perception/`; `steering-perception/` never links down here.
4. **Terminology rule for `function/`:** Always write **steering function folder** in prose, headings, indexes, and commit messages; bare `function/` appears only in paths.
5. **Describe behavior, not fragile syntax:** State invariants clearly without baking fragile dialect snippets unless genuinely mandated.
6. **Living truth without tombstones:** Replace outdated prose directly; never leave `Moved to`, `retired`, or silent `Assumption` labels.

---

## 2. Drafting Open-Topic Lifecycle

When an engineering gap cannot be answered yet during Draft `[DR]`:
1. Disclose immediately what is unknown and what it blocks; ask whether to settle now or defer explicitly (`close-topics` for multiple topics).
2. Mark explicit deferrals only with:
   ```text
   Pending (Drafting) — {question}. Blocks: {claims or paths}. Discovered: {step}. Close before: Draft [DR] completion.
   ```
3. Close every marker (and update `.viber/memory.md` / `.viber/settled.md` if Viber is active) before declaring Draft `[DR]` complete.

---

## 3. Mandatory Tech Directory Interview and Authoring Gate

Apply this gate to **every existing or planned** `{area}/stack/`, steering function folder (`function/`), `doctrine/`, and `playbook/` directory:

1. **Gather evidence first** from manifests, configs, code, and docs. Label every claim `Observed`, `User-stated`, `Proposed`, `Unknown`, or `Conflicting`.
2. **Interview one directory at a time** (`stack/` → steering function folder → `doctrine/` → `playbook/`) using its reference questions plus evidence-driven forks (`grill-me` choices with pros/cons + recommendation). Existing code or lint never waives the interview.
3. **Record the Tech Directory Decision Ledger:**
   `Directory | Scope | Evidence | Decisions & rationale | User confirmation | Open items | Status`
   Statuses: `Pending interview` | `Awaiting user` | `Blocked` | `Settled` | `Not applicable`.
4. **Enforce the gate:** Never author speculative design or steering files for an unsettled directory. Only explicit user confirmation (or explicit delegation) marks a directory **Settled**. Reopen if new evidence contradicts a settled call.

# Reopening a closed feature

The whole point of the dossier is this moment: months later, the surrounding code has moved, the people have changed, and someone says "bring the export feature back". The dossier says *what the feature is, why it was closed, which places it touches, and what to do at each place*. Your job is to reconcile that intent with today's code — not to replay an old diff.

## Contents
- Overview
- Step 0: find the dossier (or rebuild it)
- Step 1: read it fully and check the reason for closing
- Multi-platform check (before step 2)
- Step 2: measure the drift
- Step 3: plan the reconciliation
- Step 4: reopen from the inside out
- Step 5: verify ON
- Step 6: roll out
- Step 7: update the dossier
- Using git: reference, not recipe
- Rebuilding a missing dossier (git archaeology)
- Closing it again

## Overview

```
dossier → decision check → drift report → reconcile plan → inside-out reopen → verify → ramp → update dossier
```

Why not just `git revert` the closing commit? Sometimes it works when little has changed, and it's worth trying in a scratch branch as a drift detector (conflicts show you where the code moved). But a blind revert also reverts unrelated changes bundled in that commit, restores code written against APIs and schemas that may have changed, and gives you no judgment about what is still wanted. Treat git as a reference, never as the recipe.

## Step 0: find the dossier (or rebuild it)

Look in `docs/feature-flags/<key>/index.md` and the registry `docs/feature-flags/README.md`. If the user names the feature loosely, search the registry titles and `grep -ri` the dossier folder. If there is no dossier, jump to *Rebuilding a missing dossier* below, write one from what you find, and only then continue. Do not reopen from memory.

## Step 1: read it fully and check the reason for closing

Read every section, not just the steps. Then answer, before touching code:

- **Why was it closed?** (Decision record.) Has that been resolved? If the conditions to reopen aren't met (e.g. a redesign ticket is still open), tell the user and stop — reopening into the same problem is how incidents repeat.
- **Is the status what the registry says?** Check `status`, `last_state_change`, `review_by`.
- **What are the known risks and ordering constraints?** (e.g. "don't share a worker pool", "deploy worker config before the API".)
- **What has changed in the world?** Dependencies, auth model, data volume, compliance requirements, other features that now overlap.

Summarize this to the user in a few lines; if anything blocks, ask before proceeding.

### Multi-platform check (before step 2)

If the dossier has a Platform matrix, read it now. For each platform: do the **shipped builds still contain the code**? If yes (flag-closed, or code removed only on the server), reopening there is a flag/endpoint change and needs no release. If the code was removed from that platform's builds, you must restore it and ship a release (store review, notarization, updater channel) *before* any rule can be turned on. Restore the server first, then clients in the order the dossier gives. Old builds in the field may still be showing UI that was dead-ended when the feature closed; verify they behave sensibly once it returns.

## Step 2: measure the drift

```bash
python <skill-dir>/scripts/ff_check.py --dir docs/feature-flags --only <key> --drift
```

For each row you get one of:

- `OK` — location and anchor still exist; the row is probably still accurate.
- `INFO ... absent as expected` — a removed file is still absent; you'll recreate it (or restore it from the git ref).
- `WARN DRIFT` — the file is gone/moved, or the anchor was renamed/removed. These rows need reconciling.

For each drifted row and each `OK` row you aren't sure about, ask git what changed since the closing:

```bash
git log --oneline <change_ref>..HEAD -- <location>
git diff <change_ref>..HEAD -- <location>         # for a specific file
git log -S'<anchor>' --oneline <change_ref>..HEAD   # when an anchor was renamed or moved
```

`ff_check` only proves that anchors still exist; it can't tell you the *meaning* of the surrounding code is unchanged. Also check the things no row names: has the auth dependency signature changed? Is there a new layer (API gateway, new router, new permission system) in front of where the feature plugs in?

## Step 3: plan the reconciliation

Classify every inventory row:

| Class | Meaning | Action |
|---|---|---|
| **Applies** | Location and intent unchanged | Perform the reopen action as written |
| **Adapt** | Same intent, different location/shape (file moved, function renamed, new framework) | Find the new place, perform the intent, note it |
| **Obsolete** | The thing the row describes no longer exists or no longer matters | Verify, note why, skip |
| **New** | Something has appeared since (a new surface the feature now touches) | Add a row, decide the reopen action |

Check for **new surfaces** deliberately: new routers/gateways, new job systems, new analytics, new roles, new docs generators, a renamed table. Rerun the discovery heuristics from `disable-surface-checklist.md` on the *current* code.

Present the plan to the user when it involves judgment (adapted or obsolete rows, or any behavior change).

## Step 4: reopen from the inside out

Reverse of closing. Follow the dossier's own order when it's specific; otherwise:

1. **Data layer** — schema compatibility, purge/mark stale rows, backfills.
2. **Permissions** — restore grants (so nothing is reachable by accident before it works... then granted when ready; follow the dossier's ordering).
3. **Backend internals** — services, handlers; adapt to current signatures.
4. **Background work** — queue/worker config first, then consumers, then schedulers; producers last.
5. **API exposure** — router registration, schema/docs.
6. **UI and entry points last** — components, routes, nav, buttons.

Why inside out: when the entry point appears, everything behind it already works, and nothing is half-exposed. Keep the closing order's reverse in mind for any ordering constraints in the dossier (e.g. "worker before API").

If the target mode changes (e.g. it was hard-off and should return as a **soft-gate** with a rollout), say so and design it that way: register the flag with a safe default of off, put a single toggle point at the boundary, and ramp. A reopen is a good time to improve the mechanism; record the mode change in the dossier front matter and Drift log.

## Step 5: verify ON

- Un-park the original tests (`_dormant/`, skip markers), delete the tombstone, run them; fix what drifted.
- Run the dossier's *Prove ON* steps.
- Run the full suite and the flag-state matrix (OFF, production, ON).
- If soft-gate: also verify the OFF state again (flag off must still look like nothing exists).
- Run `ff_check.py --drift` again: after reopening, every row should be `OK` or intentionally changed.

## Step 6: roll out

For soft-gate or anything risky: dark (deployed, off) → internal users → small percentage (sticky) → ramp, watching variant-tagged metrics and the abort conditions from the dossier at each step. For a hard-off reopen of a low-risk feature, a direct release may be fine, but say what you chose and why.

## Step 7: update the dossier

The dossier must be true after your change; an outdated dossier is worse than none.

- `status`, `last_state_change`, `change_ref` (once committed), new `review_by`.
- Correct every reopen step that was wrong or incomplete — you just learned what was missing.
- Fix inventory rows (locations, anchors, actions), add new rows.
- **Drift log** entry: date, what had drifted, how you reconciled it, lessons.
- Update the registry (`ff_check.py --write-registry`).
- If the feature is now stable and permanently on: plan retirement (see lifecycle reference).

## Using git: reference, not recipe

Helpful, in this order of usefulness:

```bash
git diff <base_ref> <change_ref>                     # exactly what the closing change did
git log --oneline <change_ref>..HEAD -- <path>        # what changed around a location since
git revert --no-commit <change_ref>                   # in a scratch branch: conflict map = drift map. Then abandon the branch.
git show <base_ref>:<old/path/File.ext>               # read a deleted file as it was
git log --diff-filter=D --name-only --oneline -- <dir>   # find deleted files by directory
```

The dossier records `base_ref` and `change_ref` so these commands are one copy-paste away. Never let them substitute for the written steps: refs can be lost to history rewrites, squash merges, or repository migrations, and the diff can't tell you which parts mattered.

## Rebuilding a missing dossier (git archaeology)

If a feature was closed (or flagged) without a dossier:

1. **Find the closing change.** `git log -S'<feature identifier>' --oneline`, `git log --diff-filter=D`, search PR titles/ticket references, `git log --grep='<feature name>'`. Look for the commit(s) where routes/consumers/nav entries disappeared.
2. **Read the diff** and list every place it touched. Add "what the code removed used to do" from `git show <base>:<path>`.
3. **Run the discovery heuristics** on the *current* code for leftovers (unreferenced components, orphaned tables, stale config, unused scopes) the closing change did not remove.
4. **Create the dossier** with `ff_new.py`, fill the inventory from steps 2–3 (mark uncertain rows clearly), write close/reopen steps, set `status` to reflect today's reality, and put what you could not determine in the Decision record ("reason unknown — ask <person>").
5. Tell the user what is inferred vs. confirmed, and ask for the missing decision context.
6. Then continue with Step 1.

## Closing it again

The same procedure, mirrored: use the dossier's *How to close* steps as a starting point, outside in, update the inventory for any new surfaces, add/refresh the tombstone test, update `status` and `last_state_change`, and log the second closing in the Drift log. Repeated close/reopen cycles are exactly what the dossier is for; each cycle should leave it more accurate.

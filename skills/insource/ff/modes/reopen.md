# Mode: reopen — bring back a closed feature

**When:** "re-enable / bring back / reopen the feature we closed", or turning a hard-off feature on again.

Full procedure: `references/reenable-playbook.md`. The skeleton:

1. **Find the dossier** (`docs/feature-flags/<key>/index.md`, or search the registry). **None? Rebuild one first** from git (the playbook's archaeology section), then continue. Never reopen from memory.
2. **Read all of it and check the reason for closing.** Are the conditions to reopen met? If not, tell the user and stop before touching code.
3. **Multi-platform?** Read the Platform matrix: platforms whose shipped builds still contain the code need only a flag/endpoint change; platforms where it was removed need a release first.
4. **Measure drift:** `python <skill-dir>/scripts/ff_check.py --dir docs/feature-flags --only <key> --drift`, plus `git log <change_ref>..HEAD -- <path>` for rows that moved. Look for new surfaces too.
5. **Classify each inventory row:** applies / adapt / obsolete / new. Ask the user about judgment calls.
6. **Reopen from the inside out:** data → permissions → backend → jobs/workers (config before consumers, producers last) → API exposure → UI and entry points last. If it should return as a soft-gate with a rollout, design it that way.
7. **Verify ON:** un-park the original tests, delete the tombstone, run them and the dossier's *Prove ON*; check OFF still looks nonexistent if soft-gated.
8. **Roll out:** dark → internal → small percentage → ramp (soft-gate); say what you chose and why for a direct release.
9. **Update the dossier:** status, `last_state_change`, `change_ref`, corrected steps and inventory rows, a dated **Drift log** entry, new `review_by`; `ff_check.py --write-registry`.

## Tier gates
| | lite | standard | scale |
|---|---|---|---|
| Dossier update | short form: fix steps/rows | full | full + registry row, cleanup ticket if it re-enters rollout |
| Drift check | manual grep of anchors is fine | `ff_check.py --drift` | `ff_check.py --drift --strict` |

# Mode: audit — tame existing flag sprawl

**When:** "we have too many flags", "what does this flag do / is it safe to delete", "clean up our flags", "add structure to our 50–100 flags", or after `init` detects a large codebase. Standard and scale tiers (in a lite project, just delete the dead ones).

**Principle:** inventory first, then fix **one module at a time**. Never mass-rename or mass-delete. Each deletion is its own small change.

## Steps

1. **Tier.** Read `ff.config.json` or run init. A project with dozens of flags is probably standard moving to scale; say so.
2. **Inventory.** `python <skill-dir>/scripts/ff_audit.py --age --out docs/feature-flags/audit-<date>.md`
   - Add `--pattern '<regex with one capture group>'` for the project's own call sites, `--code-root` to limit the scan, `--exclude 'tests/*'` to skip noise.
   - If the project has a flag platform, ask the user for an export (key, rollout %, last evaluated, owner) to merge with this list. The script can only see code.
3. **Read the report with the user.** It gives, per flag: references, files, a *guessed* type and action, whether it's registered, and a by-domain table. Treat guesses as hypotheses; do not delete on them.
4. **Pick one domain for the pilot** (the one with the most pain, e.g. `funds`). For every flag in it, confirm the real state, then decide:

   | Decision | When |
   |---|---|
   | **Delete now** | 100% on/off for 30+ days, not a deliberate kill switch → **retire** mode |
   | **Migrate** | really a permission/entitlement → move to RBAC/billing, then delete the flag |
   | **Keep & rename** | genuine kill switch or active release → register, set type/owner/parent/review date, rename to the convention |
   | **Investigate** | unclear → owner + a date |

   Write the decisions into the audit file (a table per domain). Ask the user to confirm before executing any deletion.
5. **Execute the pilot in small changes.**
   - Deletions: one flag per change via `modes/retire.md`.
   - Survivors: `ff_new.py <new-key> --type … --owner … [--parent …] [--cleanup-ticket …]` to register; rename in code when touching it (keep the old key readable from the registry as a note until the flag service is updated).
   - scale: define the module hierarchy (master switch, sections, leaves), the typed registry file and the domain facade (`references/taxonomy-and-naming.md`).
6. **Review the pilot** with the user: what was awkward? Adjust `ff.config.json` (e.g. naming pattern, review days) before scaling out.
7. **Repeat per domain**, starting with the domains with the most delete candidates.
8. **Automate** (`references/governance.md`): `ff_check.py` in CI, scheduled `ff_audit.py`, PR checklist, monthly review.
9. **Report:** flags found, decisions by category, what changed, what's left, next domain.

## Don'ts
- Don't delete or rename a flag based only on the audit's guess; confirm rollout state.
- Don't rename every key in one commit (it breaks flag-service targeting and cached clients).
- Don't create a dossier for every legacy flag. Registry rows suffice; dossiers are for hard-off, multi-platform or high-impact features.

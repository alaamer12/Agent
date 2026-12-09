# Governance: keeping many flags healthy

Mostly for the **standard** and **scale** tiers. Lite projects need only the first rule (every temporary flag has a remove-by date) and the PR questions that fit one line.

## Contents
- Policies
- PR checklist
- CI checks
- Review cadence
- Ownership
- The audit program for existing sprawl
- Metrics that tell you it's working

## Policies

1. **No flag without an end.** Release and experiment flags get a `review_by` date at creation (the script fills a default: release 60 days, experiment 45).
2. **Cleanup ticket rule (scale; recommended in standard).** A release or experiment flag cannot be created without its cleanup ticket, scheduled one or two sprints after the target release. `ff_new.py --cleanup-ticket PAY-412` records it; `ff_check.py` fails the scale tier without it.
3. **Permissions don't live in the release-flag tool.** If a "flag" is really "enterprise customers get X", move it to RBAC/billing and delete the flag.
4. **Closing by removing code requires a dossier in the same change.**
5. **Rename as you touch.** Apply the naming convention to new flags and to old ones when you modify them. No big-bang renames.
6. **One decision per flag; one decision point per feature.**
7. **Never reuse a retired key.**

## PR checklist

Copy `assets/templates/pr-checklist.md` into the PR template. Short form:

- [ ] Does this really need a flag, or is it a permission or a plain change?
- [ ] Name follows the project convention; type is right (release / ops / experiment / permission)
- [ ] Registered (row, and typed code entry) with owner, description, safe default
- [ ] Release/experiment: `review_by` date and cleanup ticket
- [ ] Decision made in one place; enforced server-side; OFF looks like "doesn't exist"
- [ ] Tested ON, OFF, and provider failure
- [ ] Hard-off or multi-platform: dossier included and `ff_check.py` passes

## CI checks

```yaml
# .github/workflows/flags.yml (sketch — adapt to your CI)
name: flags
on: [pull_request]
jobs:
  ff-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: python <ff-skill>/scripts/ff_check.py --dir docs/feature-flags --strict
```

- **Every PR:** `ff_check.py --strict` (scale) or plain `ff_check.py` (standard). It validates the registry (types, owners, dates, parents, cycles, naming, cleanup tickets) and dossiers, and fails on overdue `review_by`.
- **Weekly/monthly (scale):** `ff_audit.py --out docs/feature-flags/audit-$(date +%F).md` to catch flags used in code but not registered, registry rows with no code reference, and rows past their date. Post the summary to the team channel.
- **Drift (any dossier-bearing project):** `ff_check.py --drift` monthly, so renamed anchors are fixed while they are cheap.
- If you use a flag platform, also enable its stale-flag alerts (for example, a release flag evaluated 100% one way for 14+ days).

## Review cadence

- **Monthly (scale) / quarterly (standard):** go through flags past `review_by` and decide each: keep (new date and a reason), reopen, or retire. Owners attend.
- **Per release:** confirm each release flag that reached 100% has its cleanup ticket scheduled.
- **After incidents:** drill the relevant kill switch and record the measured propagation time in its dossier.

## Ownership

Every flag has an owning **team** (not only a person; people leave). Where the repo uses CODEOWNERS, point the flag registry and dossier folders at the owning team. Flags with no resolvable owner are reviewed first.

## The audit program for existing sprawl

For a codebase that already has 50–100 unstructured flags. Do **not** fix everything at once.

1. **Inventory** — `python <skill-dir>/scripts/ff_audit.py --age --out docs/feature-flags/audit-<date>.md`. Use `--pattern` for project-specific call sites. The report lists every flag key found, where it is used, a guessed type and action, and a by-domain table.
2. **Confirm state** — for each flag, get the real rollout state from the flag service or its owner (the script cannot know it): 100% on? 100% off? evaluated recently? read by other repos or apps?
3. **Decide per flag** in a table (one per module):

   | Decision | When | What happens |
   |---|---|---|
   | **Delete now** | 100% rolled out or permanently off for 30+ days, not a deliberate kill switch | Retire mode: keep winning branch, delete the rest and tests |
   | **Migrate** | Actually a user permission/entitlement | Move to RBAC/billing, then delete the flag |
   | **Keep & rename** | Legitimate kill switch or active release | Add to the registry with type, owner, parent, review date; rename to the convention |
   | **Investigate** | No clear signal | Ask the owner; set a date to decide |

4. **Pilot on one module** (the one with the most pain, for example Funds). Apply the hierarchy, central registry, and domain facade there.
5. **Review the pilot** — what was awkward? Adjust the conventions and the config.
6. **Roll out module by module.** Each deletion is its own small change with tests; each rename happens when the code is touched.
7. **Automate** — turn on the CI checks above so the registry can't rot again.

Typical result of a first audit: about half the flags are expired release flags, a quarter to a third are permissions, and a handful are real kill switches or active rollouts. A 10-flag page often becomes 3–4 clean, documented flags.

## Metrics that tell you it's working

- Count of live flags by type (release flags should trend down after each launch)
- Share of release/experiment flags past `review_by` (target: ~0)
- Median age of release flags
- Unregistered flags found by the audit (target: 0)
- "What does this flag do?" questions in review (should disappear)

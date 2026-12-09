# Flag types, lifecycle, and retirement

Every flag is conditional code: it adds complexity the moment it exists, and the longer it stays, the more it costs. Plan its end when you create it. How much of this applies depends on the tier (`tiers.md`); naming, hierarchy and the audit program are in `taxonomy-and-naming.md` and `governance.md`.

## Contents
- Flag types and how long they live
- Required metadata
- Lifecycle stages
- When NOT to use a flag
- Deciding a flag is stale
- Retiring a flag that is permanently ON
- Retiring a feature that is permanently OFF
- Flags that legitimately stay
- Order of operations when removing
- Keeping the dossier after retirement

## Flag types and how long they live

| Type | Purpose | Typical life | Dynamism | Notes |
|---|---|---|---|---|
| **release** | Merge unfinished/risky work, enable per cohort, ramp | days to weeks | Per release or per request | Short-lived; the default case. Treat as a last resort for hiding unfinished work when trunk-based alternatives (small safe steps, branch by abstraction) work. |
| **experiment** | A/B or multivariate test | weeks | Per request, sticky per user | End when a winner is picked; the loser's code is deleted. |
| **ops** | Kill switch / circuit breaker / degrade under load | long-lived, a few permanent | Runtime, instant | Safe default usually *on*. Must be drilled. |
| **permission** | Entitlements, tiers, beta groups | long-lived | Per user/tenant | Needs a robust design (not scattered `if`s); belongs in the permission model, not the release-flag tool. |

Longer-lived types deserve better implementation (strategy/factory, central policy) because their conditionals will live a long time.

## Required metadata

Every flag, in the registry/flag system *and* the dossier front matter:

- `key` (unique, never reused), `type`, `owner` (a team, not only a person; optional in lite), `created`
- `review_by` — the date someone must decide: keep (with reason and new date), reopen, or retire. Defaults from `ff_new.py`: release 60 days, experiment 45, ops/permission 180.
- `safe_default` and why
- `cleanup ticket` (create it when the flag is created; required for release/experiment in the scale tier, recommended in standard)

An expiry without an owner and enforcement is documentation, not cleanup: make the date visible to a check (`ff_check.py` warns when overdue; wire it to CI or a scheduled job).

## Lifecycle stages

```
draft → dark (deployed, off) → internal → rolling-out (sticky %) → on (100%)
      → ready for code removal → code removed → flag archived/deleted → dossier retired
      (or) → off (closed; hard-off or flag at 0%) → reopen … or → cancelled → code removed → retired
```

The dossier `status` field: `draft`, `rolling-out`, `on`, `off`, `retired`. Update it (and `last_state_change`) at each transition.

## When NOT to use a flag

- A trivial or obviously safe change that is easy to revert normally.
- A change that cannot meaningfully be half-on (a data format change with no compatibility path) — use expand/contract or a staged migration instead.
- When the flag would gate two unrelated things — split it or don't flag.
- Flags that exist only to avoid a decision. Decide the end state first.

## Deciding a flag is stale

Don't archive or remove based on status alone. Check all of:

1. **Fully rolled one way:** 100% ON (treatment) or 100% OFF/rolled back (control) in *all* environments, for the review period.
2. **No evaluations** of the other path in recent history, if the flag system reports that.
3. **Not a deliberate permanent flag** (kill switch, permission) — check the type and the dossier.
4. **Code references** (in every platform's tree, and the oldest supported app version for client flags): find them (`grep` the key and the registry/enum constant, plus helper functions that wrap it — wrappers are easy to miss).
5. **The owner** (or their team) agrees, since the person who wrote the flag may have left.

## Retiring a flag that is permanently ON

Goal: hard-code the winning behavior, remove the flag, the dead branch, and the dead branch's tests.

1. Confirm staleness (above) and that the ON path is the one you want forever.
2. Find all references: registry/enum entry, every toggle point, wrappers, test overrides/annotations, config files, docs.
3. At each toggle point **keep the ON branch, delete the OFF branch**. With strategy/factory: delete the losing class and the factory branch, keep one implementation.
4. Delete tests that assert the OFF behavior or the flag mechanics; keep tests of the ON behavior (un-parameterized).
5. Delete now-unreachable helpers, imports, config keys, i18n strings, metrics tags that only existed for the comparison.
6. Run the full test suite and the `--drift` check; fix any dossier rows that no longer apply.
7. Deploy the code removal, then remove/archive the flag in the flag system (see order below).
8. Update the dossier to `retired` with a short summary of the outcome.

Automated tools can do the mechanical edit (e.g. AST-based refactoring that takes the flag name, the winning value and the owner and produces a reviewable diff). Even then a human reviews: helper functions, tests with manual flag manipulation, and nested flags are the cases automation gets wrong.

## Retiring a feature that is permanently OFF

Cancelled feature: delete the feature code the flag was guarding (the OFF branch stays, the ON branch goes), its data-write paths, tests and docs. Data and schema: remove in a separate, deliberate contract step with a backup and sign-off — not as part of flag cleanup. Mark the dossier `retired` and write *why it was cancelled*: the next person to propose it will want to know.

## Retiring a flag that mobile or desktop clients evaluate

Installed builds keep evaluating the flag after you remove it from your code, for as long as they stay in use. So:

1. Remove the flag check from client code in a **new release** per platform (keep the winning behavior).
2. **Keep the flag definition in the flag service**, at its final value, until the minimum supported version of every platform is a build that no longer evaluates it (or evaluation counts per app version show none). Deleting earlier makes old builds fall back to their compiled-in default and can flip behavior for part of the user base.
3. Keep the server-side contract for old clients until they are out of support, then remove it.
4. Only then archive the flag and mark the dossier `retired`.

See `platform-targeting.md`.

## Flags that legitimately stay

- **Kill switches** on non-critical or risky functionality: keep, drill periodically, document the safe default. Most features sit under other features, so intentional kill switches are not the common end state — don't keep one by default.
- **Permission/entitlement flags**: keep, but move to the permission model if they've become de-facto authorization.
- **Config-like ops flags** (load shedding, regional behavior).

Test permanent flags' fallback values periodically so they still deliver a valid state. Give them `review_by` too (180 days); the review can simply renew with a reason.

## Order of operations when removing

1. Deploy the code that no longer reads the flag.
2. Only then delete/archive the flag in the flag system. If you delete the flag first, older instances still evaluating it fall back to the safe default and may flip behavior mid-rollout.
3. If a removed flag still shows evaluations, some instance still runs old code: find it before concluding the cleanup is done.
4. Never reuse the retired key.

## Keeping the dossier after retirement

Retired dossiers stay in `docs/feature-flags/` as history (status `retired`). Trim them: keep What it is, the decision record and outcome, and a short "what was removed" summary. They answer the question "did we ever try this, and why did it go away?" and they stop retired keys from being reused.

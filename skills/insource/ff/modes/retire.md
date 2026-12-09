# Mode: retire — remove a flag that has finished its job

**When:** a flag is 100% on (keep the feature) or permanently off (cancel the feature), a release/experiment flag is past its date, "clean up old flags".

Detail and rules: `references/lifecycle-and-cleanup.md`.

## Steps

1. **Confirm it's stale** — all of: 100% one way for the review period in **every** environment; not a deliberate kill switch or permission; no evaluations of the other path recently; the owner agrees. (The code can't tell you the rollout state; check the flag service or ask.)
2. **Find every reference:** the definition, every call site, wrappers/helpers, test overrides, config, docs; in every platform's tree. Client-evaluated flag? See the rule below.
3. **Permanently ON:** keep the ON branch, delete the OFF branch, its helpers, config, strings, metric tags and the tests that assert OFF/flag mechanics; keep tests of the surviving behavior (un-parameterized). With strategy/factory: delete the losing class and the factory branch.
   **Permanently OFF (cancelled):** delete the feature code the flag guarded and its write paths. Data/schema removal is a separate, reviewed contract step.
4. **Run the full suite**, then `ff_check.py --drift`.
5. **Deploy the code removal first, then delete the flag in the flag service.** (Deleting first makes older instances fall back to their default.)
   - **Mobile/desktop clients:** remove the check in a **new release**, but keep the flag definition in the service at its final value until the minimum supported app version no longer evaluates it (or evaluation counts show none).
6. **Update the records.** Dossier → `status: retired` with a short outcome summary (trim it to what it was, the decision, and what was removed); registry row → remove it or set `retired`; never reuse the key.

## Tier gates
| | lite | standard | scale |
|---|---|---|---|
| Record | delete the comment/constant | dossier (if any) → `retired`; remove the registry row | + close the cleanup ticket; re-parent or retire child flags; update the domain facade; run `ff_check.py --strict` |
| Batching | one by one | one flag per change | one flag per change, grouped by module, never a mass delete |

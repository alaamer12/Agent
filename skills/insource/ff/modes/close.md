# Mode: close — close a feature by removing or neutralizing code (hard-off)

**When:** "shut the feature down / pull it / remove it but we may need it later"; security, compliance or size reasons; a feature that must not exist in some builds. A runtime kill switch is **new** mode (soft-gate). Close is for when the code itself is cut.

**A dossier is mandatory at every tier.** What changes is its form: lite = short form, standard/scale = full form (`ff_new.py` picks it from the tier).

## Steps

1. **Recon & tier.** Read `ff.config.json`. Identify the feature's identifiers (routes, components, jobs, queues, tables, events, scopes, env vars, i18n keys, analytics). Platforms involved? If more than one, read `references/platform-targeting.md` first: installed apps and desktop builds can't be recalled.
2. **Map the surface before editing.** Walk `references/disable-surface-checklist.md` layer by layer. List every place the feature touches, including "checked, nothing to do" rows.
3. **Create the dossier.** `python <skill-dir>/scripts/ff_new.py <key> --mode hard-off --status off --owner <team> --title "…" [--platforms …]`. It also adds the registry row. Fill the Surface inventory *as you edit*.
4. **Cut from the outside in.**
   1. Entry points: routes/handlers, nav/menu, scheduler and consumer registration, webhooks, schema/OpenAPI exposure, default permission grants.
   2. Residual effects: jobs, events, emails, analytics, caches.
   3. Internals only if required (security, license, real size/build cost). Prefer leaving a clearly named, unregistered module; allowlist it for dead-code tooling with a comment naming the key.
   - Never drop tables/columns or delete data. Stop the writes; schema changes are a separate expand/contract step.
   - OFF must look like "never existed": same 404 as an unknown route; remove from public schema/docs.
   - Multi-platform: close the **server** first, let shipped clients degrade gracefully (no crash on 404/410), remove client code in each platform's **next** release, and record per platform which builds still contain it.
   - For every removal add or update an inventory row now: location, **anchor** (symbol/string to grep; the neighboring symbol where code was removed), state when OFF, close action, **reopen action** (intent, not a diff).
5. **Tests.** Replace the functional tests with a **tombstone test** asserting absence (`test_<key>_unreachable_when_off`: 404 on every entry point, consumer not registered, scope not in default roles). **Park** the originals (skip marker or `_dormant/`); don't delete them.
6. **Finish the dossier.** What it is; decision record (why closed, conditions to reopen); design notes; how to close **as executed**; how to reopen (ordered, inside-out, with preconditions); data & migrations; verification (prove OFF / prove ON). Record `base_ref` (commit before the change); leave `change_ref` as `TBD` until the user commits. Don't commit, tag or push unless asked.
7. **Check.** `python <skill-dir>/scripts/ff_check.py --dir docs/feature-flags --drift`. Fix errors and any drift rows.
8. **Report.** Scope (full/partial), what changed by inventory row, how it was verified (and what wasn't), where the dossier is, how to reopen in one sentence, review date, any residual leak risk.

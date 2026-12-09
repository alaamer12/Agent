---
key: {{key}}
title: {{title}}
status: {{status}}
mode: {{mode}}
type: {{type}}
scope: full
platforms: {{platforms}}
owner: {{owner}}
created: {{today}}
last_state_change: {{today}}
review_by: {{review_by}}
base_ref: {{base_ref}}
change_ref: TBD
cleanup_ticket: {{cleanup_ticket}}
parent: {{parent}}
flag_source: <where the switch lives: config key / constant / flag-service name / "none (hard-off)">
safe_default: off
---

# {{title}}

> **Quick card.** State: `{{status}}` · Mode: `{{mode}}` · Owner: {{owner}} · Review by: {{review_by}}
> **Close:** <one sentence>. **Reopen:** <one sentence>. Full steps below.

## What it is

<What this feature does, in user terms. Which capabilities, which screens/endpoints/jobs, which users. Boundaries: what is NOT part of it.>

## Why it is flagged / closed (decision record)

- **Date and decider:** <YYYY-MM-DD, who>
- **Reason:** <rollout safety / incident / cost / legal / unfinished / cancelled …>
- **Conditions to reopen:** <what must be true or fixed first; link ticket if any>
- **Known risks or blockers:** <…>

## Design notes

<The moving parts a future engineer must understand: modules, data model, contracts with other services, third-party dependencies, anything non-obvious or fragile. Keep it to what you would want to read before touching this again.>

## Current state and scope

<full | partial. If partial: exactly which capabilities remain, for whom, and what happens to in-flight data/sessions when the state flips.>

{{platform_section}}## Surface inventory

One row per place the feature touches. This table is what makes the feature reopenable — fill it while you edit, not afterwards.

- **Kind:** `ui` `route` `api` `job` `event` `webhook` `db` `config` `perm` `i18n` `docs` `analytics` `notify` `search` `cache` `infra` `test` `other`
- **Location:** file or directory path (relative to repo root). For a removed whole file, the old path. Multi-platform features: one row per platform implementation (the path carries the platform, e.g. `ios/…`, `android/…`, `web/…`) and include manifests, entitlements, store metadata and updater/installer config.
- **Anchor:** a symbol or literal string you can grep for in Location (or the neighboring symbol where removed code must be re-inserted). Use `-` if none; for a wholly removed file/dir, `-` tells the drift check that absence is expected.
- **State when OFF:** `gated` (code present, behind the flag) · `removed` (code deleted) · `stubbed` (replaced with no-op/placeholder) · `added` (new code added only to keep it off) · `unchanged` (checked, nothing to do)
- **Close action / Reopen action:** short intent statements, not diffs.

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | route | `<path>` | `<symbol>` | removed | <what you did> | <what to do to restore, and where> |

## How to close (as executed)

1. <Step, in the order actually performed. Reference rows: "(rows 1, 2)".>
2. <…>

## How to reopen

Preconditions: <conditions from the decision record are met; dependent APIs/schemas re-checked; owner informed>.

1. <Start from the inside out: data/schema → backend logic → jobs/API → UI → entry points last. Reference rows.>
2. <…>
3. Run `ff_check.py --drift` first; reconcile any row whose anchor moved (log it under Drift log).
4. Verify ON (see Verification). Ramp gradually if the mode is soft-gate: dark → internal → small % → full.
5. Update this dossier: status, `last_state_change`, Drift log, any corrected steps; update the registry.

## Data and migrations

<What data exists because of this feature; what stays when it's off; what needs backfilling or cleanup on reopen; migrations involved and whether they are reversible.>

## Verification

- **Prove OFF:** <commands/tests/manual checks: entry points return 404, job not scheduled, no events, nothing in client payload/bundle>
- **Prove ON:** <end-to-end checks, test names>
- **Invariant tests:** <test names that pin the contract>

## Drift log

Dated notes about how surrounding code changed since this was written and how the steps above were adjusted. Newest first.

- {{today}} — Dossier created.

## References

- Base ref (state before the change): `{{base_ref}}`
- Change ref (commit/PR that closed or gated it): `TBD`
- Tickets / PRs / dashboards: <links>

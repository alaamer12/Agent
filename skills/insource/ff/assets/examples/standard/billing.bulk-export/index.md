---
key: billing.bulk-export
title: Bulk CSV export for reports
status: off
mode: hard-off
type: release
scope: full
owner: team-billing
created: 2026-02-10
last_state_change: 2026-02-10
review_by: 2027-02-10
base_ref: a1b2c3d
change_ref: 7f3e9aa
flag_source: none (hard-off: entry points removed, no runtime switch)
safe_default: off
---

# Bulk CSV export for reports

> **Quick card.** State: `off` · Mode: `hard-off` · Owner: team-billing · Review by: 2027-02-10
> **Close:** entry points (UI button, `/reports/exports` page, `/v1/exports` router, export worker) were unregistered; internals and data kept.
> **Reopen:** re-register the 8 entry points in the order under *How to reopen*; no data migration needed. Full steps below.

## What it is

Lets an analyst select up to 50 reports and download them as one zipped CSV bundle. Built asynchronously: the API creates an `exports` row, a worker (`export_build` queue) assembles the bundle into object storage, an email ("export ready") links to a signed URL, and a nightly job purges bundles older than 7 days.

Not part of it: single-report CSV download (`/v1/reports/{id}/csv`) — that stays on and is unrelated.

## Why it is flagged / closed (decision record)

- **Date and decider:** 2026-02-10, Mariam (eng lead) with product.
- **Reason:** export workers caused memory spikes that OOM-killed the shared worker pool during month-end close. A redesign (streaming instead of in-memory assembly) is planned but not scheduled. Closed fully rather than gated because the worker queue itself was the problem.
- **Conditions to reopen:** streaming assembly implemented (ticket BILL-2210), worker memory limit raised or queue isolated onto its own pool.
- **Known risks or blockers:** the `export_build` consumer must **not** share a worker pool with `invoice_run`. Signed URL TTL (24 h) was agreed with security; do not extend.

## Design notes

- Request path: `POST /v1/exports` → validates ≤ 50 report ids and `exports:write` scope → inserts `exports(status='queued')` → enqueues `export_build`.
- Worker `export_build` loads reports one by one, writes CSVs to a temp dir, zips, uploads to storage, sets `status='ready'`, enqueues the `export_ready` email.
- Nightly `export_cleanup` deletes storage objects and marks rows `expired`.
- Fragile point: assembly holds all CSVs in memory before zipping; that is the OOM cause.
- Auth: `exports:write` scope, granted by default to `analyst` and `admin` roles.

## Current state and scope

Full. No entry point is reachable. `POST/GET /v1/exports*` returns 404, the web UI has no button, page, or nav item, and no export job is scheduled or consumed. Existing `exports` rows and storage objects were left in place (they expire naturally; see Data).

## Surface inventory

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | ui | `web/src/components/ReportToolbar.tsx` | `PrintButton` | removed | Removed `<BulkExportButton />` and its import from the toolbar | Re-import `BulkExportButton` and render it immediately after `<PrintButton />` |
| 2 | ui | `web/src/components/BulkExportButton.tsx` | `BulkExportButton` | unchanged | Left in place, now unreferenced (added to the unused-exports allowlist in `web/.eslintrc.cjs`) | Remove from the allowlist; check props still match the API client types |
| 3 | route | `web/src/router.tsx` | `/reports/:id` | removed | Removed the `/reports/exports` route entry | Re-add the route entry right after the `/reports/:id` entry, pointing to `ExportsPage` |
| 4 | ui | `web/src/nav/items.ts` | `reports` | removed | Removed the "Exports" item from the Reports nav group | Re-add `{ label: t('nav.exports'), to: '/reports/exports' }` as the last item of the Reports group |
| 5 | api | `api/routes/__init__.py` | `register_report_routes` | removed | Removed `app.include_router(exports.router)` | Re-add the include right after `register_report_routes(app)` |
| 6 | api | `api/routes/exports.py` | `router = APIRouter` | unchanged | File kept intact but unregistered, so every `/v1/exports*` path 404s | Verify handlers still match the current auth dependency signature (`require_scope`) |
| 7 | job | `api/jobs/scheduler.py` | `schedule_nightly_jobs` | removed | Removed the `export_cleanup` nightly registration and the `export_build` consumer registration | Re-register both after `report_digest`; consumer name must match the queue name in row 8 |
| 8 | infra | `deploy/worker.yaml` | `invoice_run` | removed | Removed the `export_build` queue (concurrency 2) from worker config | Re-add the queue on an **isolated pool** (see decision record), concurrency 2 |
| 9 | db | `migrations/0042_create_exports.py` | `exports` | unchanged | Table `exports` and column `reports.last_export_at` preserved; no writes while off | Check table still matches the model; rows from before closing are expired, purge on first cleanup run |
| 10 | perm | `api/auth/roles.py` | `ROLE_DEFAULTS` | removed | Removed `exports:write` from the `analyst` and `admin` defaults (scope definition in `api/auth/scopes.py` kept) | Re-add `exports:write` to both roles; custom roles never had it, nothing to migrate |
| 11 | docs | `docs/openapi-overrides.yaml` | `tags` | removed | Removed the `exports` tag so the public OpenAPI no longer advertises the endpoints | Re-add the tag, then run `make openapi` to regenerate `openapi.json` |
| 12 | notify | `api/emails/templates/export_ready.html` | - | unchanged | Template kept; nothing sends it because the job is gone | none |
| 13 | analytics | `web/src/analytics/events.ts` | `export_started` | unchanged | Event definitions kept; nothing fires | none |
| 14 | test | `tests/api/test_exports.py` | `test_exports_unreachable_when_off` | added | Replaced happy-path tests with a tombstone test asserting 404 on `/v1/exports` and `/v1/exports/{id}`; originals moved to `tests/api/_dormant/test_exports_on.py` | Delete the tombstone test; move the dormant tests back and re-run them |

## How to close (as executed)

1. Removed the UI entry points: toolbar button, `/reports/exports` route, nav item (rows 1, 3, 4). Left the components themselves (row 2).
2. Unregistered the API router so every path under `/v1/exports` 404s, identical to a path that never existed (row 5). Left the handlers (row 6).
3. Removed the scheduler registrations for the worker consumer and the nightly cleanup, and the queue from the worker deploy config (rows 7, 8).
4. Stopped granting the scope by default (row 10) so no new role can call the API even if the router is re-enabled by mistake.
5. Removed the OpenAPI tag so the endpoints are not advertised (row 11).
6. Replaced the functional tests with a tombstone test and parked the originals (row 14).
7. Kept all data and schema (row 9). Verified OFF (see Verification).

## How to reopen

Preconditions: BILL-2210 (streaming assembly) is merged; an isolated worker pool exists for `export_build`; security re-confirmed the 24 h signed-URL TTL.

1. Check the schema: row 9. Compare the `exports` table and model; purge expired rows if present.
2. Restore permissions: re-add `exports:write` to the `analyst` and `admin` defaults (row 10).
3. Restore the worker side: add the `export_build` queue on the isolated pool (row 8), then re-register the consumer and the nightly cleanup (row 7). Deploy worker config **before** the API so nothing queues into a void.
4. Restore the API: re-add the router include (row 5), check handlers against the current auth dependency (row 6), restore the OpenAPI tag and regenerate (row 11).
5. Restore the UI last: route, nav item, toolbar button (rows 3, 4, 1; check row 2 props).
6. Run `python scripts/ff_check.py --dir docs/feature-flags --drift` before starting; reconcile any row that moved and log it below.
7. Move the dormant tests back (row 14), delete the tombstone test, run the suite.
8. Roll out gradually: internal analysts first (use the `analyst-beta` role), then all analysts after one month-end close with no memory alarms.
9. Update this dossier: `status`, `last_state_change`, Drift log, corrected steps, registry; set a new `review_by` and plan retiring the dossier into `retired` once stable.

## Data and migrations

- `exports` table and `reports.last_export_at` were not touched. No migration needed to close or reopen.
- Rows in `status='ready'` at closing time were left; their storage objects were purged by the final `export_cleanup` run before the job was removed (checked 2026-02-17: bucket `exports/` empty).
- On reopen, any `queued` rows older than a day should be marked `failed` before enabling the worker, or the first run will try to process stale requests.

## Verification

- **Prove OFF:** `pytest tests/api/test_exports.py -k unreachable` (404 on every `/v1/exports*` path); `curl -i https://<host>/v1/exports` returns the same 404 body as `/v1/this-never-existed`; `grep -r "bulk\|export_build" web/dist` finds nothing from the feature after a production build; queue `export_build` has no consumer.
- **Prove ON:** `pytest tests/api/_dormant/test_exports_on.py` after moving it back; manual: select 3 reports, request export, receive email, download zip, verify CSV contents; check worker memory stays under 70% of limit with a 50-report export.
- **Invariant tests:** `test_exports_unreachable_when_off` (closed state), `test_export_scope_not_in_default_roles` (row 10).

## Drift log

- 2026-08-20 — Quarterly review. Ran `ff_check.py --drift`: row 7 anchor was renamed from `schedule_jobs` to `schedule_nightly_jobs` (PR #1893); row updated. No other drift. Next review 2027-02-10.
- 2026-02-10 — Dossier created at closing.

## References

- Base ref (state before the change): `a1b2c3d`
- Change ref (commit/PR that closed it): `7f3e9aa` (PR #1741)
- Incident: INC-882 (month-end OOM). Redesign: BILL-2210.
- To see what closing changed, for reference only: `git diff a1b2c3d 7f3e9aa`

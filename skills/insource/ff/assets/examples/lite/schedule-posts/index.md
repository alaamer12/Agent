---
key: schedule-posts
title: Scheduled posts
status: off
mode: hard-off
type: release
scope: full
platforms: all
owner:
created: 2026-11-03
last_state_change: 2026-11-03
review_by: 2027-03-03
base_ref: 3c9f1ab
change_ref: 5d20e7c
cleanup_ticket:
parent:
flag_source: none (hard-off)
safe_default: off
---

# Scheduled posts

> **Close:** removed the "Schedule" button and the scheduler job; handlers and table kept. **Reopen:** re-add the button and the job registration. State: `off` · Mode: `hard-off`.

## What it is

Lets a user pick a future time for a post; a cron job publishes due posts every minute. Not part of it: immediate publishing.

## Why it is flagged / closed (decision record)

- **Reason:** double-posting bug under load (job ran twice when two workers overlapped); no time to fix before launch.
- **Conditions to reopen:** job gets a lock or idempotency key (ticket #58).

## Surface inventory

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | ui | `web/src/PostForm.tsx` | `PublishButton` | removed | Removed `<ScheduleButton />` and its import | Re-import and render it next to `<PublishButton />` |
| 2 | route | `server/routes.js` | `app.post('/posts'` | removed | Removed `app.post('/posts/schedule', …)` | Re-add the route after `/posts`; handler is intact in `server/schedule.js` |
| 3 | job | `server/cron.js` | `cleanupDrafts` | removed | Removed `cron.schedule('* * * * *', publishDue)` | Re-add after `cleanupDrafts`; add the lock first (ticket #58) |
| 4 | db | `server/db/schema.sql` | `scheduled_at` | unchanged | Column and index kept; nothing writes to them | Check no stale rows are `pending` before enabling the job |
| 5 | test | `server/test/schedule.test.js` | `unreachable when off` | added | Replaced with a test asserting 404 on `/posts/schedule`; original in `server/test/_dormant/` | Delete the 404 test; move the original back |

## How to close (as executed)

1. Removed the button (row 1), the route (row 2) and the cron registration (row 3). Left the handler and schema (rows 2, 4).
2. Swapped the test for a 404 test and parked the original (row 5).

## How to reopen

1. Add the lock/idempotency to `publishDue` and make sure no `pending` rows are stale (rows 3, 4).
2. Re-register the job, then the route, then the UI button (rows 3, 2, 1).
3. Move the original test back, delete the 404 test, run the suite (row 5).
4. Update this file.

## Verification

- **Prove OFF:** `bun run test -- schedule` (404 on `/posts/schedule`); `grep -r publishDue server/cron.js` finds nothing.
- **Prove ON:** run the original test after moving it back; schedule a post two minutes ahead and see it publish once.

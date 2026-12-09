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
flag_source: <where the switch lives, or "none (hard-off)">
safe_default: off
---

# {{title}}

> **Close:** <one sentence>. **Reopen:** <one sentence>. State: `{{status}}` · Mode: `{{mode}}`.

## What it is

<What the feature does in user terms, and what is NOT part of it.>

## Why it is flagged / closed (decision record)

- **Reason:** <why now>
- **Conditions to reopen:** <what must be true first>

{{platform_section}}## Surface inventory

One row per place the feature touches. **Kind:** `ui` `route` `api` `job` `event` `webhook` `db` `config` `perm` `i18n` `docs` `analytics` `notify` `search` `cache` `infra` `test` `other`. **State when OFF:** `gated` · `removed` · `stubbed` · `added` · `unchanged`. **Anchor:** a symbol/string to grep in Location (`-` for a wholly removed file).

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | route | `<path>` | `<symbol>` | removed | <what you did> | <how to restore it, and where> |

## How to close (as executed)

1. <Step, in the order performed; reference rows.>

## How to reopen

1. <Inside out: data → backend → jobs/API → UI → entry points last. Reference rows.>
2. Run `ff_check.py --drift` first and reconcile any row that moved; verify ON; update this dossier.

## Verification

- **Prove OFF:** <how to show every entry point is unreachable>
- **Prove ON:** <how to show it works>

## Data and migrations

<None, or what exists and what to do on reopen.>

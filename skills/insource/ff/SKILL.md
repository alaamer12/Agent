---
name: ff
state: stable
last_updated_at: 2026/12/17
description: Feature flags done right, sized to the project. Add, close, reopen, retire or audit feature flags/toggles/kill switches with no leaks, ON/OFF tests, per-platform targeting (web, iOS/Android, desktop), and a Flag Dossier so a closed feature can be reopened months later without git archaeology. Scales from a solo project (lite) to 100+ flags across teams (scale - naming hierarchy, parent/child, registry, cleanup tickets, CI). Use whenever the user mentions feature flag/toggle, kill switch, dark launch, percentage rollout, canary, "turn off/hide/close/pull a feature", "bring back/re-enable the feature we disabled", "clean up old flags", "too many flags", flag naming/registry, or per-platform on/off, even without the word "flag". Also when about to strip or comment out large code for a feature that may return. Arabic triggers include فيتشر فلاج, قفل فيتشر, FF.
specialized: none
argument-hint: "[init|new|close|reopen|retire|audit] [flag or scope]"

---

# FF — Feature flags done right, sized to the project

A feature flag is a **reversible decision**. Teams fail at it two ways, and FF exists to prevent both:

1. **Leaks.** "Hidden" is not "disabled": the button is gone but the API answers, the job runs, the bundle ships the code, the payload names the flag.
2. **No way back.** A feature is closed by cutting code, and months later nobody knows which pieces — except by git archaeology. Git says *what* changed, not *why*, *which parts matter*, or *how to undo it after the code has moved on*.

Every job has two deliverables: **a feature that is genuinely on/off/ramping, proven by tests**, and **a record proportionate to the risk** (from a one-line comment to a full Flag Dossier) that lets someone else reopen or retire it later.

## Two dials: tier × mode

**Tier** sets *how much is recorded and enforced*. **Mode** sets *what job you're doing*. Don't build more process than the tier calls for; never drop the non-negotiables below.

### Step 0 — find the tier (every session)

1. Read `docs/feature-flags/ff.config.json`. Present → use that tier; don't re-litigate.
2. Absent → `python <skill-dir>/scripts/ff_init.py --detect`. Clear result → say it in one line and go. Borderline or unspecified → ask the user **one** question. Record with `ff_init.py --tier <t>`. The user can override any time ("keep it simple", "use scale").
3. State the tier and what you will and won't create, in one line.

| Tier | Fits | Simple flag needs | Dossier for | Extras |
|---|---|---|---|---|
| **lite** | Solo/small, ≲10 flags, no flag service | A typed constant + comment `owner · type · remove-by` | hard-off, multi-platform (short form) | none |
| **standard** | A team, ~10–40 flags | One registry row + typed entry | hard-off, multi-platform, data impact (full form) | `ff_check.py` in CI, review dates |
| **scale** | 40+ flags, many teams/platforms | Row with all fields + typed registry entry | same | Enforced hierarchical names, parent/child, cleanup tickets, domain facade, strict CI, audit program |

Details, escalation triggers and proportionality rules: `references/tiers.md`.

### Pick the mode

Infer from the request (users may also say "ff audit", "ff close …"). Then **read that mode file and follow it**.

| Mode | Use when | File |
|---|---|---|
| **init** | First use in a repo; "set up FF"; unsure how heavy to go | `modes/init.md` |
| **new** | Add a flag: rollout, canary, A/B, kill switch, "ship behind a switch" | `modes/new.md` |
| **close** | Close a feature by removing/neutralizing code; "pull it, may need it later" | `modes/close.md` |
| **reopen** | Bring a closed feature back | `modes/reopen.md` |
| **retire** | A flag finished its job; "clean up old flags" | `modes/retire.md` |
| **audit** | "Too many flags", unclear what flags control, sprawl | `modes/audit.md` |

If the project already has a flag system (LaunchDarkly, Unleash, OpenFeature, in-house, env vars), use it. FF adds discipline on top; it doesn't replace tooling.

## Non-negotiables (every tier, every mode)

- **Fully off means fully off, enforced on the server.** UI hiding is cosmetic. Every entry point (routes, API, GraphQL, jobs, webhooks, deep links, admin paths) refuses; OFF looks like "never existed" (404, not 403). Checklist: `references/disable-surface-checklist.md`.
- **Cut at chokepoints; one decision, one place.** Few toggle points at boundaries, one decision function, evaluated once per request and passed down. Patterns: `references/implementation-patterns.md`.
- **Safe default, chosen on purpose** (unfinished feature: off; kill switch on healthy functionality: on). Positive names.
- **Both states are products.** Test ON, OFF (absence, not invisibility) and provider failure. `references/testing.md`.
- **Data is never what you turn off.** No dropped tables/columns/data to close a feature; schema changes are separate expand/contract steps.
- **Write the record while you work**, not afterwards. Document **intent and anchors, not line patches** (code drifts); git refs are a backup pointer only.
- **Platforms are not equally reversible.** Installed apps and desktop builds can't be recalled: ship the kill switch in the same build as the feature, compile in the safe default, close the server first, remove client code only in the next release. Platform is a context attribute, not a forked key; client-supplied platform/version is never authorization. `references/platform-targeting.md`.
- **Every flag has an end:** a type, an owner (optional in lite), a review/remove-by date, and an exit plan. One flag, one decision; never reuse a retired key.
- **Don't commit, tag or push** unless asked. Say plainly what you could not verify.

## Records

- **Simple flag record** — comment (lite) or registry row (standard/scale) in `docs/feature-flags/README.md`.
- **Flag Dossier** — `docs/feature-flags/<key>/index.md`: what it is, why flagged/closed, **Surface inventory** (every place it touches, with an anchor to grep, state when OFF, close and reopen actions), how it was closed, how to reopen (inside out), data/migrations, verification, drift log; plus a **Platform matrix** when more than one platform. Forms: lite (short) and full. Templates in `assets/templates/`, examples in `assets/examples/`.

## Scripts (Python 3 stdlib; `<skill-dir>/scripts/`)

| Script | Does |
|---|---|
| `ff_init.py` | `--detect` recommends a tier; `--tier` writes `ff.config.json` (+ registry) |
| `ff_new.py` | Creates the right record for the tier: nothing / registry row / dossier (+ `--parent`, `--cleanup-ticket`, `--platforms`) |
| `ff_check.py` | Validates registry and dossiers per tier; `--drift` checks inventory anchors still exist in code; `--write-registry`; `--strict` for CI |
| `ff_audit.py` | Inventories flags used in code, guesses type/action, reconciles with the registry, groups by domain |

## Files

| File | Read when |
|---|---|
| `references/tiers.md` | Choosing or changing the tier; proportionality |
| `references/taxonomy-and-naming.md` | Types, naming, parent/child, registry, consolidation, domain facade (scale) |
| `references/governance.md` | Cleanup tickets, PR checklist, CI, review cadence, the audit program |
| `references/disable-surface-checklist.md` | Mapping everything a feature touches; leak checks |
| `references/implementation-patterns.md` | Toggle points, safe defaults, hard-off cuts, expand/contract, ordering |
| `references/testing.md` | ON/OFF/leak/failure tests, platforms, CI matrix |
| `references/platform-targeting.md` | Web vs mobile vs desktop, app versions, store releases, per-OS |
| `references/reenable-playbook.md` | Reopening, drift, or rebuilding a missing dossier |
| `references/lifecycle-and-cleanup.md` | Types, lifecycle, retirement rules (incl. client flags) |
| `references/sources.md` | Where the practices come from |

## Anti-patterns to refuse or fix

Flag checked only in the frontend · returning all flags to the browser · 403/"feature disabled" for something that should look nonexistent · closing a feature by deleting code with no dossier · dropping data "because it's off" · negative names, no owner/date · one flag wrapping two behaviors · permissions living in the release-flag tool (scale) · flags left at 100% past their review date · kill-switch check added to a client in a later release than the feature · deleting a flag from the service while old app versions still evaluate it · using client-sent `platform`/`app_version` to authorize · encoding an OS limitation as a release flag · **building a heavier process than the tier needs**.

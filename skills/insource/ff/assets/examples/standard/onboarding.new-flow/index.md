---
key: onboarding.new-flow
title: New onboarding flow
status: rolling-out
mode: soft-gate
type: release
scope: partial
platforms: web, ios, android, macos
owner: team-growth
created: 2026-10-20
last_state_change: 2026-11-20
review_by: 2027-01-20
base_ref: 91d4e7b
change_ref: e20a6c3
flag_source: flag service (OpenFeature), key `onboarding.new-flow`; per-platform rules, one key
safe_default: off
---

# New onboarding flow

> **Quick card.** State: `rolling-out` · Mode: `soft-gate` · Owner: team-growth · Review by: 2027-01-20
> **Close:** set `onboarding.new-flow` to 0% on all platforms in the flag service. **Reopen:** restore the per-platform rules in *Current state*. macOS is dark by design until its 3.8 release is out.

## What it is

A three-step onboarding (account goals, import, first project) that replaces the single long form. Same endpoints plus one new server call `POST /v1/onboarding/goals`. Not part of it: the sign-up form itself, which is unchanged.

## Why it is flagged / closed (decision record)

- **Date and decider:** 2026-10-20, growth lead with product.
- **Reason:** conversion impact must be measured on real traffic; mobile cannot be rolled back, so the new flow ships dark inside the app builds and is switched on remotely.
- **Conditions to reach 100%:** activation rate neutral-or-better for two weeks on each platform; no rise in sign-up abandonment; crash-free rate unchanged on mobile.
- **Known risks:** builds before iOS 6.12 / Android 6.12 don't contain the flag check and always show the old flow; that is intended, but means the old flow and its endpoints must stay until those builds are out of support.

## Design notes

- Server decides eligibility (capability + flag + rule) and returns `flow: "v1" | "v2"` in the onboarding bootstrap response; clients render what they are told. A client that doesn't know `v2` falls back to `v1` (capability `onboarding_v2` is declared in the request).
- Sticky bucketing by user id once signed in; anonymous sign-up visitors bucket by a persisted device id.
- Compiled-in default on every client is `v1` (off).

## Current state and scope

Partial, per platform (rules live in the flag service):

| Platform | Rule |
|---|---|
| web | 50% of new sign-ups |
| ios (>= 6.12.0, stable channel) | 25% of new sign-ups |
| android (>= 6.12.0) | 0% (dark; Android review pending) |
| macos (>= 3.8.0) | 0% (build not released yet) |

Internal staff: 100% on every platform where the code exists.

## Platform matrix

| Platform | Shipped builds contain the code? | Min version / channel | How it is closed | Propagation / latency | Reopen needs a release? |
|----------|----------------------------------|-----------------------|------------------|-----------------------|-------------------------|
| web | yes, since the 2026-10-27 deploy | n/a (server-delivered) | Flag to 0%; server keeps returning `v1` | seconds; long-lived tabs finish their current flow | no |
| ios | yes, from 6.12.0 (dark) | >= 6.12.0, stable | Flag to 0%; client falls back to `v1` | seconds if connected (measured 8 s with silent push); otherwise next launch or foreground | no |
| android | yes, from 6.12.0 (dark, in review) | >= 6.12.0 | Flag already 0%; nothing to close | n/a while dark | no |
| macos | no (code merged for 3.8.0, not released) | >= 3.8.0 | Code not shipped; flag 0% | n/a | yes (3.8.0 must ship first) |

## Surface inventory

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | config | `shared/flags/registry.ts` | `onboarding.new-flow` | gated | Registry entry: safe default false, owner, review date | Keep; change targeting in the flag service only |
| 2 | api | `api/onboarding/bootstrap.py` | `choose_flow` | gated | One decision per request from capability + flag; returns `v1` when off or capability missing | none |
| 3 | api | `api/onboarding/goals.py` | `router = APIRouter` | gated | Endpoint refuses with 404 when the decision is not `v2` | none |
| 4 | ui | `web/src/onboarding/FlowSwitch.tsx` | `FlowSwitch` | gated | Renders from the server-provided `flow`; no client-side flag read | none |
| 5 | ui | `ios/App/Onboarding/OnboardingCoordinator.swift` | `flowVersion` | gated | Uses server `flow`; unknown value falls back to `v1` | none |
| 6 | ui | `android/app/src/main/java/app/onboarding/OnboardingActivity.kt` | `flowVersion` | gated | Same as iOS | none |
| 7 | ui | `desktop/mac/Sources/Onboarding/FlowRouter.swift` | `FlowRouter` | gated | Same; included only in the 3.8.0 build | Ship 3.8.0, then raise the macos rule |
| 8 | config | `ios/App/Info.plist` | `NSContactsUsageDescription` | gated | Permission string needed by the import step is present because the build contains the code | If the feature is cancelled, remove it in the next release (store privacy disclosure) |
| 9 | docs | `docs/store/ios-privacy-labels.md` | `Contacts` | gated | Label already declares contact import | Update with the next store submission if scope changes |
| 10 | analytics | `shared/analytics/events.ts` | `onboarding_flow_variant` | gated | Variant tag on every onboarding event, all platforms | Keep until retirement |
| 11 | test | `tests/onboarding/test_flow_flag.py` | `test_old_client_gets_v1` | added | ON, OFF, provider failure, and old-client (no capability) cases | Keep until retirement |

## How to close (as executed)

Closing is a flag change: set the `onboarding.new-flow` rules to 0% on all platforms. Verified: variant metric `v2` falls to zero on web in under a minute, on iOS within about 10 s for connected devices (drill on 2026-11-12). Offline devices pick it up at next launch.

## How to reopen

1. Restore the per-platform rules in *Current state and scope*, one platform at a time, web first.
2. For macOS, ship 3.8.0 first (row 7), then add the rule.
3. Confirm `ff_check.py --drift` shows no moved anchors.
4. Watch the variant-tagged activation, abandonment and (mobile) crash-free metrics for 24 h at each step.
5. Ramp plan: 25% → 50% → 100% per platform, at least 3 days per step. Android last, after its review clears.
6. Update this dossier, the registry, and the Drift log.

## Data and migrations

New table `onboarding_goals`, additive; rows are written only when `v2` is served. Nothing is dropped when the flag is off.

## Verification

- **Prove OFF:** `pytest tests/onboarding -k "off or old_client"` (bootstrap returns `v1`, `/v1/onboarding/goals` 404s); on a physical iOS device with the flag at 0%, the old flow shows after a foreground refresh.
- **Prove ON:** `pytest tests/onboarding -k on`; manual: each platform in its enabled rule shows the 3-step flow.
- **Invariant tests:** `test_old_client_gets_v1` (no capability → v1 even if flag is on), `test_flag_provider_failure_uses_v1`.

## Retirement plan

At 100% on every platform: keep `v2`, delete `v1` UI and the old long form in each client in a **new release per platform**. Keep the flag definition in the service at 100% until the minimum supported iOS/Android/macOS versions are all builds that no longer evaluate it (check evaluations per app version first). Then remove the flag, mark this dossier `retired`.

## Drift log

- 2026-11-20 — iOS ramped 10% → 25%; no code drift.
- 2026-10-20 — Dossier created.

## References

- Base ref: `91d4e7b` · Change ref: `e20a6c3` (PR #3122)
- Dashboard: onboarding-activation · Ticket: GROW-512

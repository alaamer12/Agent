---
key: search.new-ranking
title: New search ranking model
status: rolling-out
mode: soft-gate
type: release
scope: partial
owner: team-search
created: 2026-10-12
last_state_change: 2026-11-18
review_by: 2027-01-12
base_ref: 4be90c1
change_ref: c58d2f0
flag_source: flag service (OpenFeature provider `flagd`), key `search.new-ranking`
safe_default: off
---

# New search ranking model

> **Quick card.** State: `rolling-out` (25% of signed-in users) · Mode: `soft-gate` · Owner: team-search · Review by: 2027-01-12
> **Close:** set `search.new-ranking` to `off` in the flag service (takes effect within ~30 s, no deploy). **Reopen:** set the targeting back to the ramp plan below.

## What it is

Replaces the keyword-weighted ranker with a learned ranker for the product search results page. Same query API, same response shape, different ordering and a new `score_debug` field available to internal users only.

Not part of it: autocomplete suggestions (separate ranker, not flagged).

## Why it is flagged / closed (decision record)

- **Date and decider:** 2026-10-12, team-search lead with product.
- **Reason:** ranking quality can only be judged on real traffic; the old ranker must remain a one-click fallback during the ramp.
- **Conditions to reach 100%:** conversion at least neutral vs. control for two weeks; p95 latency within +10% of control; no rise in zero-result rate.
- **Known risks:** the new ranker calls the embedding service; if it is down the code falls back to the old ranker (row 3), but that fallback is also what a flag failure yields, so both paths must stay healthy until retirement.

## Design notes

- Single decision function `use_new_ranking(ctx)` in `search/flags.py` evaluated **once per request** in the request middleware and stored on the request context; ranking code reads the stored result, never the flag service directly.
- Both rankers implement `Ranker.rank(query, candidates)`; a small factory picks one from the decision (no `if` inside ranking logic).
- `score_debug` is a separate permission flag concern: it is returned only if the caller has the `search:debug` scope, independent of this flag.

## Current state and scope

Partial: 25% of signed-in users (sticky by user id hash), 100% of internal staff. Anonymous traffic is excluded on purpose (no stable bucket id). Flipping the flag off sends everyone back to the old ranker on the next request; no in-flight state exists.

## Surface inventory

| # | Kind | Location | Anchor | State when OFF | Close action | Reopen action |
|---|------|----------|--------|----------------|--------------|---------------|
| 1 | config | `search/flags.py` | `use_new_ranking` | gated | Registry entry with `safe_default=False`, owner, review date | Keep; update targeting in the flag service, not in code |
| 2 | api | `search/middleware.py` | `request.ctx.ranking` | gated | Decision evaluated once per request and stored | none |
| 3 | api | `search/ranking/factory.py` | `RankerFactory` | gated | Factory returns `LegacyRanker` unless decision is true; embedding-service failure also returns `LegacyRanker` | none |
| 4 | api | `search/ranking/learned.py` | `LearnedRanker` | gated | Module present, only reachable via the factory | none |
| 5 | analytics | `search/metrics.py` | `ranking_variant` | gated | Variant tag (`legacy`/`learned`) on latency, zero-result and conversion metrics | Keep tags until retirement so the comparison stays valid |
| 6 | infra | `deploy/search-api.yaml` | `EMBEDDING_URL` | unchanged | Env var stays configured in all environments | none |
| 7 | test | `tests/search/test_ranking_flag.py` | `test_flag_provider_failure_uses_legacy` | added | Tests for ON, OFF, provider failure, and embedding-service failure | Keep until retirement |

## How to close (as executed)

Closing is a flag change, not a code change: set `search.new-ranking` to `off` for all contexts in the flag service. Verified by the OFF test and by the `ranking_variant=learned` metric dropping to zero within one minute.

## How to reopen

1. Set targeting: internal staff 100%, signed-in users 25% sticky by user id hash.
2. Confirm the embedding service is healthy and its dashboard is open.
3. Watch `ranking_variant`-tagged conversion, p95 latency and zero-result rate for 24 h before any increase.
4. Ramp plan if healthy: 25% → 50% → 100%, at least 3 days per step.
5. Update this dossier: status, `last_state_change`, Drift log, registry.

## Data and migrations

None. No data is written differently by the two rankers; the learned ranker reads the existing embeddings index.

## Verification

- **Prove OFF:** `pytest tests/search/test_ranking_flag.py -k off` (legacy ranker used, `score_debug` absent); metric `ranking_variant=learned` is zero.
- **Prove ON:** `pytest tests/search/test_ranking_flag.py -k on`; manual: internal staff sees learned ordering and `score_debug`.
- **Invariant tests:** `test_flag_provider_failure_uses_legacy` (safe default), `test_embedding_failure_falls_back_to_legacy`.

## Retirement plan

At 100% for the review period: keep `LearnedRanker`, delete `LegacyRanker`, the factory branch, the flag registry entry, and the legacy-path tests; remove the flag from the flag service **after** that code has deployed; set this dossier to `retired`.

## Drift log

- 2026-11-18 — Ramped from 10% to 25%; no code drift.
- 2026-10-12 — Dossier created.

## References

- Base ref: `4be90c1` · Change ref: `c58d2f0` (PR #2210)
- Dashboard: search-ranking-ab · Ticket: SRCH-731

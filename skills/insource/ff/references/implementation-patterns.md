# Implementation patterns

Language-agnostic ideas first, then short samples in TypeScript and Python (pick the project's language). Adapt to the project's existing flag mechanism; do not impose a new framework for a single flag.

## Contents
- Vocabulary: toggle point, toggle router, configuration, context
- Soft-gate: the minimal good implementation
- Keeping the `if` out of business logic
- Safe defaults and failure behavior
- Naming and metadata
- Server-side enforcement and 404-when-off
- Client-side concerns
- Platform context
- Build-time vs runtime
- Hard-off: cutting at chokepoints
- Database: expand / contract
- Mixed-version deploys and ordering

## Vocabulary

- **Toggle point** — the place in code where behavior forks.
- **Toggle router** — the logic that decides which way to go (reads configuration, user context, percentage).
- **Toggle configuration** — the source of truth for the decision (file, env, flag service). Environment-specific, ideally changeable at runtime for ops and rollout flags.
- **Context** — the facts the decision may use (user id, tenant, role, region). Stable bucketing keys make rollouts sticky.

Keep toggle points few and at boundaries; keep routing logic in one place.

## Soft-gate: the minimal good implementation

A typed registry with a safe default and metadata, one decision function, evaluation once per request.

```ts
// flags.ts — one registry, typed, with metadata the cleanup tooling can read
export const FLAGS = {
  "billing.bulk-export": {
    type: "release",
    owner: "team-billing",
    reviewBy: "2027-02-10",
    safeDefault: false,           // value used if the provider fails or the key is missing
  },
} as const;
export type FlagKey = keyof typeof FLAGS;

export async function isEnabled(key: FlagKey, ctx: FlagContext): Promise<boolean> {
  try {
    return await provider.getBoolean(key, FLAGS[key].safeDefault, ctx);
  } catch {
    return FLAGS[key].safeDefault;   // never throw into request handling because the flag system is down
  }
}
```

```python
# flags.py
FLAGS = {
    "billing.bulk-export": Flag(type="release", owner="team-billing",
                                review_by="2027-02-10", safe_default=False),
}

def is_enabled(key: str, ctx: FlagContext) -> bool:
    flag = FLAGS[key]                      # KeyError at import/startup for unregistered keys, by design
    try:
        return provider.get_bool(key, default=flag.safe_default, ctx=ctx)
    except Exception:
        log.warning("flag provider failed", extra={"flag": key})
        return flag.safe_default
```

Registering keys centrally gives you a compile-time/startup failure for typos (a typo'd key silently returning the default is a classic bug) and a single list for cleanup tooling.

Vendor-neutral option: OpenFeature gives a standard evaluation API where every call requires a default, and abnormal evaluation returns that default. Use it if the project has or wants a provider abstraction; otherwise a plain registry is fine.

## Keeping the `if` out of business logic

Scattered conditionals are the main reason flags are painful to remove and reopen. Three levels, in increasing quality:

1. **Inline `if`** at the toggle point. Acceptable for one short-lived flag in one place.
2. **Inversion of decision** — the code asks a decision object (`featureDecisions.useNewRanking()`), not the flag system. The meaning ("which flags make this true") lives in one place, and the decision is injectable in tests.
3. **Strategy / factory at the edge** — pick an implementation once, near the boundary, and let the rest of the code be flag-free:

```ts
const ranker: Ranker = (await isEnabled("search.new-ranking", ctx))
  ? new LearnedRanker(deps)
  : new LegacyRanker(deps);
// everything downstream just calls ranker.rank(...)
```

Retirement then means deleting one class and one line, not hunting conditionals.

In the **scale** tier, parent/child prerequisites are resolved in this one helper and UI code reads capabilities from a per-domain facade (`taxonomy-and-naming.md`).

**Evaluate once per request.** Compute the decision at the entry of the request, attach it to the request context, and pass it down. Two evaluations in one request can disagree (a rollout changed between them) and produce impossible states.

## Safe defaults and failure behavior

The default is an active failure decision, so choose it deliberately per flag:

| Flag purpose | Safe default | Why |
|---|---|---|
| Unfinished / release flag | off | A provider outage must not expose unfinished work |
| Kill switch on healthy functionality | on | A provider outage must not take the feature down |
| Permission / entitlement | off (deny) | Fail closed |
| Experiment | control | Keep the baseline |

Write the chosen default and reason in the dossier. Prefer positive names (`export.enabled`) because `disable_x = false` forces double negatives and makes the safe value unclear. Startup must not depend on the flag provider being reachable.

## Naming and metadata

- Key: lowercase, unique across the organization, never reused after retirement (reuse of an old key can re-enable long-dead code on instances that still carry it). The pattern depends on the tier: lite = free but positive and readable; standard = `<area>.<feature>[.<aspect>]`; scale = enforced `<type>.<domain>.<sub_feature>[.<scope>]`. See `taxonomy-and-naming.md`.
- Describe the *feature*, not the ticket or the person (`FF123_do_not_delete_this_72` is a cry for help).
- Metadata beside the definition: `type`, `owner`, `created`, `review_by`, `removal_ticket`, `safe_default`. If the flag system supports metadata/tags, put it there too and mirror it in the dossier.
- One flag, one decision. Split flags that control two independent behaviors.

## Server-side enforcement and 404-when-off

Every entry point checks the decision **before doing any work**, and when OFF responds identically to a nonexistent route.

```ts
// middleware applied to all /v1/exports routes
export async function requireExportEnabled(req, res, next) {
  if (!(await isEnabled("billing.bulk-export", req.flagCtx))) return notFound(req, res); // same as unknown route
  next();
}
```

```python
def require_export_enabled(request):
    if not is_enabled("billing.bulk-export", request.flag_ctx):
        raise NotFound()      # the same handler that serves unknown paths — not 403, not "feature disabled"
```

Apply it at the router/group level, not per-handler, so a new handler added later is covered automatically. Background jobs and webhooks do the same check at their entry points. A flag that gates visibility but not execution is a leak.

Permissions remain the source of truth for *who* may use the feature when it is ON. The flag decides *whether the feature exists*; the permission model decides *who may use it*. Compose them:

```
available = backend capability AND release flag AND authorization/entitlement
```

## Client-side concerns

- The client flag value is for presentation only. Do not treat it as authority.
- Do not ship the full flag list. Return only the flags relevant to that session/page, evaluated server-side, and never include off flags that name unreleased work.
- If the feature's code must not reach unentitled clients (leak risk, competitive secrecy, security), exclude it at build time or load it as a separately delivered chunk only for entitled sessions. Obfuscation and opaque flag names reduce exposure but do not remove it.
- Client flag reads that happen at render time will cause flicker if they load asynchronously; use a bootstrapped value from the server for first paint.

## Platform context

For features on several platforms, pass `platform`, `app_version`, `channel`, `os_version` in the evaluation context and keep one flag key with per-platform rules; the full model (capability negotiation, native clients, desktop, old versions) is in `platform-targeting.md`.

## Build-time vs runtime

| Need | Choose |
|---|---|
| Gradual rollout, canary, A/B, kill switch, per-user targeting | Runtime flag |
| Code/strings must never ship to some builds (client leak, size, licensing) | Build-time exclusion (compile-time constant, conditional build, tree-shaken module) |
| Feature closed for a long period, no need for instant toggling | Hard-off (see below) |

Build-time gates can't be flipped in an incident; don't use them as the only kill switch for risky functionality.

## Hard-off: cutting at chokepoints

When the feature is closed by changing code rather than flipping a runtime switch:

1. **Cut at entry points**, outside in: route registration, nav/menu entries, scheduler and consumer registration, webhook receivers, schema/OpenAPI exposure, default permission grants.
2. **Leave internals** (handlers, components, services, models, templates) in place when they are harmless unreferenced code. A dormant module is trivially reopened: re-register it. If lint/dead-code tooling complains, allowlist it with a comment naming the flag key.
3. **Delete internals only if required** (security exposure, license, real bundle-size or build-time cost, compile errors). When you delete, the inventory's reopen action must say *what the deleted piece did, what it depended on, and where it plugged in*, because a deleted file can't be grepped later.
4. **Replace functional tests with an invariant (tombstone) test** that asserts absence; park the originals (marker/skip, or a `_dormant` folder) so they can come back.
5. **Never touch data or schema** as part of closing.
6. **Mark the code** where a chokepoint was cut, with a short comment naming the key and pointing to the dossier, *only* where a future reader would otherwise be puzzled (e.g. `# billing.bulk-export is closed (hard-off); see docs/feature-flags/billing.bulk-export`). Don't sprinkle these everywhere; the dossier is the record.

The ordering principle: **close from the outside in; reopen from the inside out.** Closing the entry points first means nothing new can start; reopening the internals first means nothing is exposed before it works.

## Database: expand / contract

Flag the *code*, not the *schema*. Never couple a flag to a destructive migration.

1. **Expand** — add new columns/tables/indexes additively. Nothing reads or writes them yet, so existing code is unaffected.
2. **Flag-gate the new path** — deploy code that writes both old and new (or reads old only), flag off.
3. **Backfill** existing data.
4. **Ramp** reads/writes to the new path gradually; the flag is an instant fallback.
5. **Contract** — only after the flag is at 100% and stable, remove the old schema in a **separate** follow-up change.

Closing a feature never drops its tables. If a drop is truly intended, it is a separate, reviewed contract step with its own backup and rollback plan.

Parallel runs are only safe around code that doesn't change data; two write paths against production produce duplicate side effects, so use expand/contract for writes.

## Mixed-version deploys and ordering

At any moment during a rollout, some instances run old code and some new, and flag config may arrive before or after code.

- Deploy code that **tolerates both states** before flipping anything.
- Roll out in an order that never exposes a half-installed feature: backend capability before API exposure before UI.
- Verify every instance has the new code before relying on a flag that routes to it; never repurpose an existing flag key for new behavior.
- On reopen: worker/queue config before the API that enqueues into it (otherwise requests queue into a void). On close: stop the producers/entry points before the consumers.

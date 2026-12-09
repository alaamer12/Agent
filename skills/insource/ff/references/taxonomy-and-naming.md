# Taxonomy, naming, and structure for many flags

Sprawl (40, 80, 100+ flags) is rarely about the *number*. It comes from missing **structure** (flat, unrelated flags), **clarity** (nobody knows what a flag controls, who owns it, or how it relates to others), and **lifecycle** (temporary flags that never die). This reference gives the structure. How much of it to apply depends on the tier (`tiers.md`): lite uses almost none, standard uses types and light naming, scale uses all of it.

## Contents
- The four types, and where each belongs
- Naming by tier
- Blast radius: whole module vs part
- Parent/child (prerequisites), resolved in one place
- Central typed registry with metadata
- Consolidating related booleans
- Domain facade: UI code reads capabilities, not flag names
- Single decision point
- Keeping interactions simple

## The four types, and where each belongs

| Type | Prefix | Purpose | Lifespan | Where it belongs |
|---|---|---|---|---|
| **Release** | `rel` | Roll out new work gradually (canary, percentage) | Short: days to weeks. **Delete after full rollout** | Flag system |
| **Ops / kill switch** | `ops` | Switch off a heavy service, integration or module during an incident | Long / permanent | Flag system; drill it |
| **Permission / entitlement** | `perm` | Tiers, roles, enterprise clients, beta groups | Permanent | **Ideally the authorization/RBAC/billing layer, not the flag tool** |
| **Experiment** | `exp` | A/B and multivariate tests | Very short: delete when the result is in | Flag/experiment system |

Treating all flags alike is the main way projects reach 100. In a typical audit of an 80-flag codebase, about half are expired release flags that can simply be deleted and a quarter to a third are really permissions that belong in access control.

## Naming by tier

**lite** — positive, unique, readable: `export_v2`, `beta_banner`. No convention to enforce. Never reuse a retired name.

**standard** — `<area>.<feature>[.<aspect>]`, lowercase, positive, unique across the project, never recycled:
`billing.bulk-export`, `search.new-ranking`.

**scale** — enforced, with the type first and scope last:

```text
<type>.<domain>.<sub_feature>.<action_or_scope>
```

```text
ops.funds.module.enabled                 # whole Funds page (shows a maintenance state)
ops.funds.withdrawals.enabled            # only the Withdrawals section
rel.funds.withdrawals.instant_transfer   # a temporary release flag inside Withdrawals
rel.funds.reports.export_csv_v2          # updated CSV export engine
perm.funds.reports.bulk_export           # entitlement (candidate to move to RBAC)
exp.funds.deposit.cta_variant            # A/B test
```

Reading the name alone must answer: **why it exists** (`ops` vs `rel`), **where it lives** (`funds` → `withdrawals`), and **its blast radius** (`module.enabled` vs a single feature). `ff_new.py` and `ff_check.py` enforce the pattern and that the prefix matches the `type` in the scale tier.

Rules at every tier: positive names (`enabled`, not `disable_x`), a name describes the feature not a ticket or person, one decision per flag.

## Blast radius: whole module vs part

The recurring confusion is "does this flag turn off the whole page or just a piece?". Make it explicit in the name and in the hierarchy:

- **Level 1 — module/page:** `ops.funds.module.enabled` (master switch).
- **Level 2 — section:** `ops.funds.withdrawals.enabled`.
- **Level 3 — leaf feature:** `rel.funds.withdrawals.instant_transfer`.

Depth in the name = how narrow the flag is. A leaf never silently controls more than its name says.

## Parent/child (prerequisites), resolved in one place

If the module is off, everything under it is off. Don't repeat that in every component:

```ts
// ❌ repeated everywhere
if (isEnabled("funds_page") && isEnabled("funds_withdrawals") && isEnabled("funds_instant_transfer")) { … }
```

Give each flag a `parent` and resolve the chain **once**, in the evaluation helper:

```ts
function isEnabled(key: FlagKey, ctx: FlagContext): boolean {
  const def = REGISTRY[key];
  if (def.parent && !isEnabled(def.parent, ctx)) return false;   // child is effective only if the parent is on
  return provider.getBool(key, def.safeDefault, ctx);
}
```

```python
def is_enabled(key: str, ctx) -> bool:
    d = REGISTRY[key]
    if d.parent and not is_enabled(d.parent, ctx):
        return False
    return provider.get_bool(key, default=d.safe_default, ctx=ctx)
```

Rules: a child is only effective when its parent is on; the check lives in one function; the hierarchy is documented next to the definitions; no cycles (`ff_check.py` rejects them); parent and child share a domain; a kill-switch parent's safe default is **on**, a release child's is **off**. Most flag platforms support prerequisites natively; if yours does, configure them there as well as in the registry so they can't diverge.

Think of the effective value as: `enabled = every ancestor on ∧ own targeting says on ∧ client supports it ∧ user is entitled`.

## Central typed registry with metadata

Never scatter raw strings (`isEnabled("funds_flag_3")`). One typed definition per domain, with mandatory metadata:

```ts
// flags/funds.flags.ts
export const FUNDS_FLAGS = {
  moduleEnabled: {
    key: "ops.funds.module.enabled", type: "ops", owner: "core-platform", safeDefault: true,
    description: "Master kill switch for the whole Funds page; shows a maintenance screen when off.",
  },
  withdrawalsEnabled: {
    key: "ops.funds.withdrawals.enabled", type: "ops", parent: "ops.funds.module.enabled",
    owner: "payments", safeDefault: true,
    description: "Disables withdrawals while balances and deposits stay available.",
  },
  instantTransfer: {
    key: "rel.funds.withdrawals.instant_transfer", type: "release", parent: "ops.funds.withdrawals.enabled",
    owner: "payments", safeDefault: false, expiresAt: "2026-12-30", cleanupTicket: "PAY-412",
    description: "Gradual rollout of the instant bank-transfer provider.",
  },
} as const;
```

Benefits: editor hover shows scope, owner and parent; typos fail at compile time; CI can read it. In the **standard** and **scale** tiers the registry table in `docs/feature-flags/README.md` mirrors the same metadata (`ff_check.py` reads the table, so it works in any language). In **lite**, a typed constant and a one-line comment are enough.

## Consolidating related booleans

If a page has several booleans that really describe **one decision** (mutually exclusive layouts, calculation modes, tuning values), make it one multivariate/config flag:

```json
{ "key": "rel.funds.dashboard.layout_config",
  "value": { "tableVersion": "v2", "compactMode": true, "showCharts": false } }
```

Consolidate when flags **always change together** or form a state machine. Do **not** consolidate flags that are independent decisions with different owners, lifetimes or audiences: that just hides separate decisions inside one blob. Ten independent booleans = 1,024 combinations nobody tests; one structured value with validated options is testable.

## Domain facade: UI code reads capabilities, not flag names

Expose a thin layer per domain so components read like business logic and never know flag names or the hierarchy:

```ts
// features/funds/useFundsFeatures.ts
export function useFundsFeatures() {
  return {
    canViewPage:     isEnabled(FUNDS_FLAGS.moduleEnabled.key),
    canWithdraw:     isEnabled(FUNDS_FLAGS.withdrawalsEnabled.key),
    useInstantTransfer: isEnabled(FUNDS_FLAGS.instantTransfer.key),
  };
}
```

When a flag is retired, only the facade (one file) changes. This is **scale-tier** practice; in smaller projects a direct call at the single decision point is fine.

## Single decision point

Evaluate a flag as high in the execution tree as possible (route/page wrapper, API controller, DI layer, middleware), then pass the **resulting behavior** (a component, a strategy, a decision object) down rather than the flag state. Removal then touches one file, not fifteen. Evaluate once per request so one request never sees two answers.

## Keeping interactions simple

- One flag per decision; split flags that control two unrelated things.
- If several flags always change together, merge them.
- Express dependencies as parent/child, not as ad-hoc nested conditions.
- Test a defined set of combinations (see `testing.md`), not all of them.
- Retire promptly: the number of live combinations shrinks the moment a flag is deleted.

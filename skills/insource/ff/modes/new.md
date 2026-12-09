# Mode: new — add a flag (soft-gate)

**When:** rollout, canary, A/B, kill switch, "ship it behind a switch", "add a feature flag for…".
(If the user wants a feature closed by removing code, use **close**. If several platforms are involved, also read `references/platform-targeting.md`.)

## Tier gates

| Step | lite | standard | scale |
|---|---|---|---|
| Name | positive, unique | `<area>.<feature>[.<aspect>]` | `<type>.<domain>.<sub_feature>[.<scope>]` (enforced) |
| Record | comment next to the definition: `owner · type · remove-by` | registry row via `ff_new.py` | row + typed code entry; `--parent`, `--cleanup-ticket` |
| Dossier | no (unless multi-platform) | no (unless multi-platform, data impact, or 3+ surfaces) | same |
| Domain facade | no | optional | yes |
| CI | — | `ff_check.py` | `ff_check.py --strict` |

## Steps

1. **Recon.** Read `ff.config.json` (tier). Find the project's existing flag mechanism and conventions (`grep -ri "feature.flag\|isEnabled\|toggle\|variation\|openfeature"`), the test setup, and the feature's identifiers (routes, components, tables, events, env vars, scopes). Follow what exists; don't introduce a new mechanism.
2. **Define the flag.** Key (per tier), type (release / ops / experiment / permission), owner, safe default and why, review/remove-by date, platforms, and — in scale — the parent (module/section master switch) and cleanup ticket.
   - Is it really a flag? A permission/entitlement belongs in the authorization or billing layer (`references/taxonomy-and-naming.md`).
3. **Create the record.**
   - lite: write the comment; no script needed. (`ff_new.py` just reminds you.)
   - standard/scale: `python <skill-dir>/scripts/ff_new.py <key> --type release --owner <team> --title "…" [--parent <key>] [--cleanup-ticket <id>] [--platforms web,ios,android]`.
   - With more than one platform the script creates a dossier with a **Platform matrix**; fill it (`references/platform-targeting.md`).
4. **Implement.** Patterns and samples: `references/implementation-patterns.md`.
   - Typed definition with safe default; one decision function; evaluated **once per request**; toggle at the boundary, pass the resulting behavior down.
   - Enforce server-side; when OFF respond exactly like a nonexistent route (404, not 403).
   - Runtime flag for rollout/kill switch; build-time exclusion only when code/strings must not ship.
   - Send clients only the flags they need.
   - scale: resolve the parent chain in the one evaluation helper; expose capabilities through the domain facade.
   - Multi-platform: platform in the evaluation context; safe default compiled into each client; kill switch in the **first** build that contains the feature.
5. **Test** (`references/testing.md`): ON works; OFF proves absence (entry points 404, no job, no payload entry); provider failure → safe default; existing suite passes in the production flag configuration. Name one test for the invariant (`test_<key>_unreachable_when_off`). Run them.
6. **Check.** standard/scale: `ff_check.py`. Fix everything it flags.
7. **Report** (short): tier, what the flag controls, where it's decided, how it was verified (and what wasn't), review date, how to turn it off.

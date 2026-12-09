# Tiers: scale the process to the project

FF has three tiers. They change **how much is recorded and enforced**, never whether the safety basics hold. A weekend project does not need a flag governance program; a 100-flag product with five teams cannot live without one.

**Never drop at any tier:** server-side enforcement, a deliberately chosen safe default, ON and OFF tests, no leaks when OFF, honest reporting of what was and wasn't verified, and (for anything closed by removing code, or on several platforms) a dossier that lets someone reopen it.

**Never add at a lower tier:** a flag platform, OpenFeature, a registry service, hierarchies, type-prefixed names, cleanup-ticket policy, CI gates. If the tier doesn't call for it, don't build it, even if it would be "nicer".

## Contents
- What changes by tier
- Picking the tier
- When to go up (and down)
- Proportionality rules

## What changes by tier

| | **lite** | **standard** | **scale** |
|---|---|---|---|
| Fits | Solo or small team, up to ~10 flags, one or two platforms, no flag service | A team (roughly 3–30 devs), ~10–40 flags, maybe a flag service or several platforms | 40+ flags, or many teams/platforms, or governance requirements |
| Record for a **simple flag** | A typed constant/config entry with a comment: `owner · type · remove-by`. Nothing else | One registry row (`README.md` table) + typed entry in code with safe default | Registry row with every field + typed code registry with metadata (type, owner, parent, expiry, description) |
| **Dossier** | Only for hard-off or multi-platform; **lite form** (short) | For hard-off, multi-platform, data/migration impact, or 3+ surfaces; **full form** | Same as standard |
| **Naming** | Positive, unique, readable. No convention enforced | `<area>.<feature>[.<aspect>]`, positive, never reused | **Enforced** `<type>.<domain>.<sub_feature>[.<scope>]`, type ∈ `ops`/`rel`/`exp`/`perm`; depth = blast radius |
| **Parent/child** | None; merge or comment instead | Optional `parent` when a module has a master switch | Required where a module has master/section switches; resolved in **one** helper |
| **Owner** | Optional | Required | Required (team, via CODEOWNERS where possible) |
| **Review/remove-by date** | Required (a date in the comment or row) | Required | Required |
| **Cleanup ticket** | No | Recommended | **Required** for release/experiment, created with the flag |
| **Permission flags** | Fine | Fine, but note they are long-lived | Migrate to RBAC/billing; keep out of the release-flag tool |
| **Tests** | ON, OFF | ON, OFF, provider failure | + old-client contract and combination set |
| **CI** | None (optional `ff_check.py`) | `ff_check.py` on PRs | `ff_check.py --strict` on PRs + scheduled `ff_audit.py` |
| **Audit of existing flags** | n/a | Once at adoption, or when flags pass ~25 | A standing program, module by module |
| **Domain facade** | No | Optional | Yes, one per module (UI code reads `canTransfer`, not flag names) |

`ff.config.json` (in the records directory) holds the tier and its settings; `ff_init.py` writes it. The scripts read it, so `ff_new.py` and `ff_check.py` enforce exactly the rows above.

## Picking the tier

1. **Read `docs/feature-flags/ff.config.json`.** If it exists, use that tier. Do not re-litigate it.
2. Otherwise run `python <skill-dir>/scripts/ff_init.py --detect`. It counts flag keys in code, recent committers, platforms, and flag-service SDKs and recommends a tier.
3. If the recommendation is clear, say it in one line ("This looks like a small project, so I'm using the lite tier: …") and proceed. If it is **borderline**, or the user hasn't said, ask **one** short question. The owner of the project decides.
4. Write it down with `ff_init.py --tier <t>` so the next session and the scripts agree.
5. The user can always override in words: "use scale", "keep it simple", "just a quick flag".

## When to go up (and down)

Go **lite → standard** when: more than ~10 flags, a second team, a flag service appears, or a closed feature turns out to touch many surfaces.

Go **standard → scale** when: 40+ flags, a single module holds ~8+ flags, people keep asking "what does this flag control / is it safe to delete?", flags interact (a master switch and sub-switches), or several platform teams share flags. The audit mode (`modes/audit.md`) is the way in: inventory first, then adopt conventions module by module.

Go **down** rarely: `ff_init.py --tier lite --force`. Existing records stay valid; only enforcement relaxes.

When the tier changes, **don't mass-rewrite old flags**. Apply new conventions to new flags and to old ones as you touch them.

## Proportionality rules

- **The dossier is for what is hard to undo,** not a form for every flag. A flag that lives a week and sits at one `if` is a row (or a comment), not a document.
- **Heavier tier means more recorded decisions, never fewer safety checks.**
- **Don't build infrastructure the tier doesn't need.** A typed constant beats a flag-service integration for one short-lived flag in a small app.
- **Match the project's existing flag mechanism** before inventing anything. If it has one, FF layers discipline on top.
- **State the tier and what you are (not) creating** in one line when you start, so the user can say "more" or "less".

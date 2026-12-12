## Skill state (`state`)

Every independent skill in this registry declares its lifecycle status in a top-level `state:` frontmatter key, next to `name` and `version`:

```yaml
---
name: caution
version: 1.0.3
state: stable
specialized: none
description: ...
---
```

| Value | Meaning |
|---|---|
| `stable` | The default. The skill is meant to be used; expected to work and be maintained. |
| `experimental` | Usable but still being proven; APIs, triggers or rules may change without the usual compatibility care. |
| `deprecated` | Kept for existing users, but new work should prefer another skill. It receives little or no maintenance. |
| `archive` | Retired. Kept for reference only; not part of the active set. Any skill inside an `Archive` folder (`_Archive/`, `Archive/`) must declare this value. |

Rules:

- The four values are closed: no synonyms, no free text, no uppercase variants. Lint reports a missing or invalid `state` as a `state` finding.
- **An Archive folder decides the state.** A skill under `_Archive/` (or any folder named `Archive`/`_Archive`) must be `state: archive`, whatever its old metadata said. Lint checks archived skills too, even though normal lint skips the rest of their metadata.
- **Do not park an active skill in the archive state.** `state: archive` outside an Archive folder is a finding: move the folder under `_Archive/` or use `deprecated` instead. This keeps one source of truth for whether a skill is retired.
- **State is manual.** There is no automatic expiry and no inference from the version number. Change it in the frontmatter in the same change that changes the skill's intent; use `lint-accept` only for a documented exception.
- **Where it applies.** Required on every registry entrypoint: plain skills, Meta-Skill parents, and each Meta-Skill child. Battery modules have no frontmatter and inherit the battery's state. Skills installed in target folders or fetched from remotes are not checked for `state`.

### State is not SemVer

A version number describes **content change**, not whether the skill should be used. The rules are separate:

- `version` answers "what changed, and how big was it?" (`patch`/`minor`/`major`).
- `state` answers "should this skill be used at all?" (`stable`/`experimental`/`deprecated`/`archive`).

Consequences:

- A `1.0.0` skill can be stable; a `4.2.1` skill can be deprecated. Never read maturity from the number.
- Do not add a version bump just to announce a state change. Marking a skill deprecated or archiving it is a lifecycle decision, not a content release.
- The version tracker ignores `state` and `derived` when hashing `SKILL.md`, so changing either key alone never produces an "unbumped change" warning. Editing instructions, references or scripts still does.

### Initialization

`_Scripts/update_skill_states.py` performed the initial migration on 2026-12-11: every active skill received `state: stable`, and every skill under `_Archive/` received `state: archive`. The script is idempotent and preserves an explicit state on active skills; rerunning it only repairs archive-folder mismatches. It is a one-off initializer, not a lifecycle command: use normal frontmatter edits from then on.

Related: [archive.md](archive.md) (the archived set), [lint-accept.md](lint-accept.md) (waiving a finding), [derived.md](derived.md) (provenance, a different axis).

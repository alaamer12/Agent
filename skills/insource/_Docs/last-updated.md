## Last updated (`last_updated_at`)

Every skill in this registry declares the day its content was last touched in a top-level `last_updated_at:` frontmatter key, next to `state` and `version`:

```yaml
---
name: caution
version: 1.0.3
state: stable
last_updated_at: 2026/12/17
description: ...
---
```

Rules:

- The value is a single calendar day in `YYYY/MM/DD` form (four-digit year, two-digit month and day, slash-separated). No time, no timezone, no other separators. Lint reports a missing or malformed value as a `last-updated` finding, and rejects impossible dates such as `2026/02/30`.
- **It records the last content change, not the last lint run.** Bump it in the same edit that changes the skill's instructions, references, scripts, or frontmatter content. Metadata-only churn that lint itself tolerates (a `state` flip, a `derived` fix) still counts as an update if you made it deliberately.
- **It is version-neutral.** The version tracker strips `last_updated_at` (with `state` and `derived`) before hashing `SKILL.md`, so bumping the date alone never produces an "unbumped change" warning. Editing real content still requires a SemVer bump; the two signals stay independent — `version` says *how big* the change was, `last_updated_at` says *when* it last happened.
- **Where it applies.** Required on every registry `SKILL.md`, including skills under `_Archive/` (lint checks archived metadata for `state` and `last_updated_at` even though it skips the rest). Battery modules have no frontmatter and inherit the battery's date. Skills installed in target folders or fetched from remotes are not checked.
- **It is manual.** There is no automation that rewrites the date on commit or sync; set it to the day you actually edited the skill, in the same change.

### Initialization

`_Scripts/update_last_updated.py` performed the initial migration on 2026-12-17: every `SKILL.md` in the registry (170 files, archives included) received `last_updated_at: 2026/12/17`. The script is idempotent, preserves an existing value unless `--force` is passed, and accepts `--date YYYY/MM/DD` for backfills. It is a one-off initializer, not a lifecycle command: use normal frontmatter edits from then on.

Related: [skill-state.md](skill-state.md) (the lifecycle `state` key, also version-neutral), [lint-accept.md](lint-accept.md) (waiving a finding), [derived.md](derived.md) (provenance metadata).

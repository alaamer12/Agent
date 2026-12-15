## Accepting lint findings (`lint-accept`)

Sometimes a skill intentionally breaks a lint rule and should stay that way — for example a genuine hybrid that is part Battery-Skill and part Meta-Skill. Rather than weakening the rule for every skill, mark the exception on that skill with a `lint-accept` frontmatter mapping of **rule id → reason**:

```yaml
---
name: architecture
version: 2.0.0
state: stable
specialized: none
lint-accept:
  mixed-composition: "Intentional hybrid: accessibility/display/plugin are independent pillars; the other five are internal methods. Keep as-is."
description: ...
---
```

The reason is required and non-empty: an acceptance is a recorded decision, not a silent mute. `lint-accept` is a nested mapping, so it needs PyYAML (the same dependency full lint validation already uses).

**Rule ids you can accept:**

| Rule id | Finding it waives |
|---|---|
| `mixed-composition` | Independent sub-skills and internal modules in one parent (the hybrid case) |
| `battery-method` | A battery module folder has no `method.md` entrypoint ([skill-types.md](skill-types.md)) |
| `battery-reference` | A battery module folder is never named in the parent `SKILL.md` body ([skill-types.md](skill-types.md)) |
| `frontmatter` | Missing / unreadable / invalid YAML frontmatter |
| `version` | Missing or invalid `version` on a non-tracked skill |
| `specialized` | Missing, invalid, multi-value, or non-canonical `specialized` |
| `state` | Missing/invalid `state`, an Archive-folder skill not marked `archive`, or `archive` outside an Archive folder ([skill-state.md](skill-state.md)) |
| `derived` | Invalid/unknown/self-referential `derived` source ([derived.md](derived.md)) |
| `name` | Missing or invalid `name` |
| `name-mismatch` | `name` does not match the folder name |
| `duplicate-name` | Another registry skill already uses this `name` |
| `folder-name` | Skill folder is not `^[a-z]+(-[a-z]+)*$`, or a `Groups/<name>` folder is not `^[A-Z][a-z]+$` ([folder-name.md](folder-name.md)) |
| `description` | Missing description |
| `description-multiline` | Description is not a single line |
| `description-markup` | Description contains XML/HTML tags or `<placeholder>` markup; use plain text or `{placeholder}` |
| `description-length` | Description over the character limit |
| `skill-length` | `SKILL.md` at or over 200 lines in a skill that has other files ([skill-length.md](skill-length.md)) |
| `argument-hint` | Skill shows commands/modes by structural evidence yet declares no `argument-hint` ([argument-hint.md](argument-hint.md)) |
| `orphan-file` | A file is not mentioned or referenced anywhere in its owning skill ([orphan-files.md](orphan-files.md)) |
| `absolute-path` | A document names a machine-specific drive, UNC, home, temp or mount path instead of a relative or self-resolving path ([absolute-paths.md](absolute-paths.md)) |
| `single-language` | A `specialized: none` skill's labeled code fences all share one language family ([single-language.md](single-language.md)) |
| `package-manager` | Any file in the skill still uses `npm`/`npx` instead of `bun`/`bunx` ([package-manager.md](package-manager.md)) |
| `portable-scripts` | The skill ships a platform-locked script file (`.sh`, `.ps1`, `.bat`, …) instead of a portable one ([portable-scripts.md](portable-scripts.md)) |

**Behavior:**

- An accepted finding is removed from the skill-warning count and no longer fails `lint --strict`. It is still shown under `--verbose` in an **accepted findings** table with its reason, and counted in the summary, so the waiver stays auditable.
- Acceptance waives only the named rule, only for that skill. Every other rule still applies.
- A malformed acceptance is itself a warning: an unknown rule id, an empty/missing reason, or a `lint-accept` value that is not a mapping. A typo therefore cannot silently mute nothing.
- Scope is the skill-level metadata/structure findings above. Synchronization issues, version-bump suggestions, and README findings are separate subsystems and are not waivable here.
- `report` and `find` still show the skill's real structure and composition issues; acceptance is a lint decision, not a reclassification.

## Disabling rules via environment (`MANAGER_LINT_*`)

`lint-accept` waives a rule for one skill; sometimes you want a rule off for a whole run — e.g. linting a foreign registry where naming conventions legitimately differ. Every rule id has a dedicated environment variable:

```
MANAGER_LINT_<RULE>   where <RULE> = rule id uppercased, '-' -> '_'
```

Set it to an off value — `0`, `false`, `off`, `no`, `disable`, `disabled` (case-insensitive) — and that rule emits no findings for the run:

```powershell
$env:MANAGER_LINT_ORPHAN_FILE = "0"     # PowerShell
set MANAGER_LINT_ORPHAN_FILE=0          # cmd
MANAGER_LINT_ORPHAN_FILE=0 python manager.py lint   # POSIX shells
```

Examples: `MANAGER_LINT_ORPHAN_FILE`, `MANAGER_LINT_FOLDER_NAME`, `MANAGER_LINT_DESCRIPTION_LENGTH`, `MANAGER_LINT_ARGUMENT_HINT`.

**Behavior:**

- Unset, empty, or any non-off value keeps the rule enabled — the default is always "on", so a stray variable cannot silently mute a rule.
- Disabled findings are not warnings and do not fail `lint --strict`; they are counted under **Findings suppressed** in the lint summary, next to **Disabled lint rules**, so the run stays auditable.
- The `version` toggle also skips the version-bump tracker; `state` also covers Archive-folder state findings.
- Scope matches `lint-accept`: skill-level rule findings only — synchronization issues, README findings, and structure reports are unaffected.
- Env vars are per-process: they apply to the command you prefix them on, not permanently.

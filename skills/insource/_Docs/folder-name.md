# Folder names: the on-disk shape of a skill

`manager.py lint` reports a **folder-name** violation when a skill's folder
name, or a `Groups/` category folder, breaks the naming contract. Folder names
are the skill's public address — they appear in paths, install commands and
catalog links — so they stay boring: English letters, one casing rule per
level, nothing else.

```bash
python manager.py lint                  # includes folder-name findings
python manager.py lint --strict         # exit 1 when any finding remains
```

## The contract

| Folder | Rule | Examples |
|---|---|---|
| Skill folder (any directory containing `SKILL.md`) | lowercase english letters and hyphens only: `[a-z]+(-[a-z]+)*` | `snapshot`, `take-a-breath`, `clean-architecture` |
| `Groups/<name>/` category folder | Upper case letters only: `[A-Z][a-z]+` | `Agent`, `Audit`, `Code` |

A skill folder name therefore:

- is **all lowercase** — `MySkill`, `My-Skill` fail;
- contains **english letters only** — accented or non-Latin characters fail;
- has **no digits** — `skill2`, `v3` fail (write `skill-two`, `version-three`
  or restructure instead);
- has **no special characters** — `()`, `/`, `^`, `%`, `$`, `&`, `_`, `.`,
  spaces and everything else fail; the only allowed separator is `-`
  between words;
- cannot start or end with `-`.

The `Groups/` level is the opposite casing on purpose: category folders are
Upper case (`Groups/Agent/`, `Groups/Architecture/`) while everything below
them that is a skill stays lowercase kebab-case.

## What is checked

- Every directory containing `SKILL.md` in the registry — top-level skills,
  `Groups/` skills at any depth (meta children included), and standalone
  repository-root skills.
- The first folder under `Groups/` (`Groups/<name>/`) for every grouped
  skill.

Intermediate organizing folders that hold no `SKILL.md` themselves (battery
`specialized/`, `references/`, and similar support folders) are structure,
not skill names, and are not judged. The check runs on registry source only —
installed target folders and hard copies are deployment artifacts.

## Fixing a finding

Rename the folder (and update the catalog with
`python _Scripts/regen_docs_catalog.py`, then `lint --strict --readme`). The
frontmatter `name:` must match the folder name — the existing `name` and
`name-mismatch` rules already enforce that half.

If a name is intentionally exceptional, record why:

```yaml
lint-accept:
  folder-name: "Imported verbatim from upstream; renaming would break sync."
```

Acceptance is per skill and appears under `lint --verbose` with its reason
([lint-accept.md](lint-accept.md)).

# Collections

Named, user-defined bundles of registry skills, stored as JSONC files under
`_Resources/collections/`. A collection is the "install this whole set into my
project" unit: instead of running `skill` once per skill, `collection install`
deploys every member into one `--into` folder.

Collections always target **local project folders**. `--into` is required for
`install`; global agent targets are never implied.

## Files

Each collection is one file: `_Resources/collections/<name>.jsonc` (plain
`.json` works too; new saves are always `.jsonc`). The format is JSONC —
`//` and `/* */` comments and trailing commas are allowed. Copy
[`_template.jsonc`](../_Resources/collections/_template.jsonc) to start one;
files whose name starts with `_` or `.` are ignored by `collection list`.

```jsonc
{
  "name": "typescript-pack",        // required: lowercase [a-z0-9._-], <=64 chars
  "description": "TS/JS ecosystem skills",
  "skills": ["typing", "test"],     // required: registry skill names
  "ecosystem": "typescript"         // optional: any extra keys are preserved
}
```

`created`/`updated` timestamps are stamped by the tool. Skill names resolve
at install time, so renaming a skill's folder inside the registry does not
break the collection — `collection show` flags members that no longer
resolve.

## Commands

```bash
python manager.py collection                     # same as `collection list`
python manager.py collection list [--json]
python manager.py collection show <name> [--json]
python manager.py collection remove <name> [--dry-run]
```

### Create — three ways

```bash
# 1. Interactive wizard: name -> description -> arrow-key/numbered skill
#    picker -> summary -> [y/N] confirm. Falls back to a numbered prompt
#    when stdin is not a TTY.
python manager.py collection create

# 2. Arguments: name + skill names (+ optional --description)
python manager.py collection create typescript-pack \
    --description "TS/JS ecosystem skills" typing test refactor

# 3. Import JSON/JSONC. Accepts a single object, a {"collections": [...]}
#    wrapper for bulk import, or a {name: skills} mapping. Existing
#    collections are skipped unless --force.
python manager.py collection create --from bundles.jsonc
```

### Install

```bash
python manager.py collection install typescript-pack --into ./my-project
python manager.py collection install typescript-pack --into ./my-project --copy
python manager.py collection install typescript-pack --into ./my-project --dry-run
```

`--into` is **required** — collections are for local projects, not the global
agent targets table. Deployment reuses the `skill --into` machinery: symlinks
(or junctions) by default, `--copy`/`--mode copy` for tracked hard copies with
fingerprints, `--force` to replace real paths, `--dry-run` to preview.
Uninstall members afterwards with `skill --remove <name> --into ./my-project`.

## Validation and errors

The manager validates on every read, so a broken file fails loudly with the
exact problem instead of half-installing:

- **Syntax**: invalid JSON/JSONC reports `line N, column M` of the file.
- **Schema** (`collection_load`, used by `show`/`install`): `name` must match
  `[a-z0-9._-]` (max 64), `description` a string, `skills` a non-empty list of
  non-empty strings with no duplicates — all violations are listed together.
- **Duplicate names**: two files declaring the same `name` produce a warning
  and the first (sorted) file wins; `collection create --from` rejects an
  import file that defines the same name twice.
- **File name vs `name`**: they should match. A mismatch warns, and lookups
  still work through the declared `name` — but rename one side to keep it
  obvious.
- **Unknown skills**: `create` (args and `--from` modes) warns about members
  that do not resolve in the registry yet; the collection is still saved
  because names resolve at install time. `install` reports each unresolvable
  member and fails only if nothing resolves.
- Invalid files are skipped by `collection list` with a warning naming the
  file and every problem found.

## JSONC notes

- Comments (`//`, `/* */`) and trailing commas are stripped before parsing;
  they are for humans — the tool rewrites files with its own header comment
  block on every save, so hand-written `//` comments do not survive a
  `create --force` overwrite. Extra **keys** (e.g. `"ecosystem"`, `"notes"`)
  do survive, because unknown top-level keys are carried over verbatim.
- `collection create --from` accepts the same JSONC, so import files can be
  annotated too.

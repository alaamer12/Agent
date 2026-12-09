# Upstream provenance: where a local skill came from

`manager.py upstream` records the git repository a skill was downloaded from, then answers two
questions later: **did the creator change it?** and **can I pull those changes into my copy?**

It exists for the case `remote` does not cover: the skill is already on disk (cloned by hand,
copied from a gist, exported from another machine) and there is no record of its origin. Linking
adds that record without moving or re-downloading anything.

`upstream` is a top-level command rather than `skill link`/`skill update`: `update` is itself a
skill name, so `manager.py skill update` must keep deploying that skill.

```
python manager.py upstream --link NAME --remote URL [--path SUBPATH] [--ref REF]
python manager.py upstream --status [NAME ...] [--offline] [--json]
python manager.py upstream --update [NAME ... | --all] [--force] [--dry-run]
python manager.py upstream --unlink NAME
python manager.py upstream                     # same as --status
```

## Link an existing skill

```bash
# the repo holds skills/ at its root
python manager.py upstream --link avatar \
  --remote https://github.com/acme/skills --path skills

# point at one specific local copy instead of letting discovery choose
python manager.py upstream --link avatar \
  --remote https://github.com/acme/skills --path skills \
  --into ~/.claude/skills/avatar
```

`--link` does four things:

1. Registers the repository in the same `remotes` table `remote --add` uses (name derived from the
   URL/`--path`, or set with `--name`) and clones it shallow into the manager cache.
2. Finds the skill folder with that name inside the checkout and records its path.
3. Records a SHA-256 fingerprint of the upstream skill and of the local copy.
4. Writes one row in the `upstream` table keyed by the skill's folder name.

Supported URLs match `remote`: `https://`, `ssh://`, `git@host:path`, or an existing absolute local
repo path (handy for tests and local mirrors).

### Which local copy is recorded

Without `--into`, discovery looks in this order and stops at the first hit:

1. target folders from the `targets` table;
2. recorded `--into` installs;
3. the registry.

A real directory (hard copy) wins over a symlink/junction, because `--update` needs a writable copy.
If no copy exists, the provenance is still recorded — `--status` can check the repo — and linking
warns that there is nothing local to update.

The provenance is **metadata only**. Linking never changes the skill's files, never re-downloads it,
and never overwrites a local edit.

## Check for creator changes

```bash
python manager.py upstream --status
python manager.py upstream --status avatar --offline
python manager.py upstream --status --json
```

`--status` fetches each referenced remote (once per repo), compares the current upstream fingerprint
with the one recorded at link time, and inspects the local copy:

| Column | Meaning |
|---|---|
| `Local state` | `clean` (copy matches its recorded fingerprint), `modified` (local edits), `link` (follows the cache), `missing`, `unrecorded` |
| `Upstream state` | `current` (fingerprint unchanged), `changed` (creator edited it), `unknown` (no baseline or checkout missing) |
| `Note` | what to do next: update, `--force`, relink, or record the new head for a link |

`--offline` skips the fetch and reports against the cache that is already on disk. `--json` emits one
object per linked skill with both the stored row and the derived state.

Exit code is `0` when every check ran, `1` when a fetch failed or a named skill is not linked.

## Pull upstream changes

```bash
python manager.py upstream --update avatar
python manager.py upstream --update --all
python manager.py upstream --update avatar --dry-run
```

For a **hard copy**, `--update` replaces the local folder with the upstream skill:

- If the copy's fingerprint no longer matches the recorded one, it is treated as locally modified and
  refused unless `--force` is passed. With `--force`, the current folder is zipped to
  `MANAGER_HOME/upstream-update-backup-<timestamp>.zip` first (skip with `--no-backup`).
- A registry source is refused unless `--force`, because the registry is meant to be versioned by
  its own git history, not silently overwritten from another repo.
- The replacement is tracked like any hard copy, so `skill --remove` and the sync audit keep working.
- The recorded head and fingerprints are refreshed.

For a **link** into the manager cache, `--update` only records the new head and fingerprints: the
link already reflects whatever `remote_fetch` put in the cache. A link that points somewhere else is
skipped and reported rather than rewritten.

`--dry-run` reports what would be copied without touching the skill folders. Exit code is `1` if any
skill was skipped or failed.

## Forget a link

```bash
python manager.py upstream --unlink avatar
```

Removes the provenance row only. The skill, its files, and the remote cache are left alone.

## Where provenance shows up

Once linked, the URL travels with the skill in the read-only views:

```bash
python manager.py targets --inventory     # Upstream column + "upstream" in --json
python manager.py find avatar             # an "upstream: URL" note and a database row
python manager.py report avatar --json    # "upstream" field per skill (and a table column when any skill is linked)
```

## Relationship to `remote`

| | `remote` | `upstream` |
|---|---|---|
| Purpose | manage git-backed skill sources and install from them | record the source of a skill already on disk |
| Creates | cache + `remotes` row | cache + `remotes` row + `upstream` row |
| Updates | `remote --update` refreshes the cache | `upstream --update` refreshes the cache **and** writes into the recorded local copy |
| Best when | installing from a repo the manager fetched | the skill predates the manager or was downloaded manually |

Both share one cache directory and one `remotes` table, so a repo is cloned once even when it backs
both an installed remote skill and a linked local skill.

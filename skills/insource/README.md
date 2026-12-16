# Agent Skills Catalog

The inventory skills system of this workshop — a collection of modular Agent Skills developed by **Amr**. Each skill provides specialized domain instructions, operational workflows, patterns, and best practices for agents; [`manager.py`](manager.py) inventories, lints, versions, and installs them.

Total active skills: **141** — 13 standalone at the repository root and the rest organized under 12 topic groups. 27 archived skills are catalogued in [`_Docs/archive.md`](_Docs/archive.md).

> **Refactored 2026-11-16.** This README used to carry the whole catalog (≈1,400 lines). It has been refactored into a slim entry point, and almost all of its data now lives in [`_Docs/`](_Docs/index.md) as separate files. Nothing was dropped — every section moved; the catalog data (Quick Index, Skill Details, Archive) was regenerated fresh from the skills on disk. `manager.py lint --readme` follows the split layout and checks these files against the registry.

## Where everything lives

Full map: [`_Docs/index.md`](_Docs/index.md).

| Document | About |
|---|---|
| [skill-types.md](_Docs/skill-types.md) | Meta-Skill / Battery-Skill / Skill composition types and how the manager inspects them |
| [specialization.md](_Docs/specialization.md) | The `specialized` frontmatter, naming conventions, adding a specialized skill to a battery |
| [skill-state.md](_Docs/skill-state.md) | The `state` frontmatter: `stable` / `experimental` / `deprecated` / `archive`, Archive-folder consistency, and why state is not SemVer |
| [derived.md](_Docs/derived.md) | The optional `derived` key: record the skill a specialized skill came from (`derived: topology`) |
| [lint-accept.md](_Docs/lint-accept.md) | Waiving an intentional lint finding, and disabling rules per-run via `MANAGER_LINT_<RULE>` env vars |
| [skill-length.md](_Docs/skill-length.md) | `SKILL.md` must stay under 200 lines unless it is the skill's only file; the `report` solo flag |
| [argument-hint.md](_Docs/argument-hint.md) | Skills that present commands or modes must declare `argument-hint`; what the detector counts and ignores |
| [orphan-files.md](_Docs/orphan-files.md) | `orphan-file`: a file no document in its skill mentions, owned by the direct module or child skill |
| [absolute-paths.md](_Docs/absolute-paths.md) | `absolute-path`: a drive, UNC, home, temp or mount path that only resolves on one machine; use a relative or `%VAR%`/`$VAR` path |
| [single-language.md](_Docs/single-language.md) | `single-language`: a `specialized: none` skill whose labeled code fences all share one language family — add polyglot examples or declare the binding |
| [package-manager.md](_Docs/package-manager.md) | `package-manager`: no `npm`/`npx` in any skill file — commands go through `bun`/`bunx` |
| [portable-scripts.md](_Docs/portable-scripts.md) | `portable-scripts`: no `.sh`/`.ps1`/`.bat` script files — port to Python or JavaScript via bun |
| [crossreferences.md](_Docs/crossreferences.md) | `crossreference` (skill mention graph) and `instructions` (instruction deployment) |
| [upstream.md](_Docs/upstream.md) | `upstream`: record the git repo a local skill came from, check for creator changes, and pull them into the copy |
| [quick-index.md](_Docs/quick-index.md) | One bullet per top-level skill, grouped by category |
| [skill-details.md](_Docs/skill-details.md) | Path, description, use-case, usage, parent/sub-skills per skill |
| [archive.md](_Docs/archive.md) | Archived skills under `_Archive/` |

## Daily commands

```bash
python manager.py lint --strict --readme   # registry vs README + _Docs must match
python manager.py lint                    # metadata + state/derived + orphan-file + absolute-path + sync issues
# MANAGER_LINT_<RULE>=0 disables a lint rule for that run, e.g. MANAGER_LINT_ORPHAN_FILE=0
python manager.py report --sort type       # per-skill inventory
python manager.py find <name>              # where a skill exists: inventory, targets, installs
python manager.py skill <name>...           # install one or more skills into the target folders
python manager.py skill --remove <name>...  # uninstall them wherever deployed: links, junctions, tracked copies (target folders or --into)
python manager.py targets                   # list code-agent locations from the targets table (defaults seeded on first use)
python manager.py targets --inventory       # every skill installed in each target folder, with kind and source
python manager.py claim <X> <Y>            # claim X into Y: Y ends with X's skill set (default override: replace shared, add missing, remove Y's managed extras; unmanaged folders are protected unless --force)
python manager.py claim <X> <Y> --append   # only add what Y lacks; existing Y entries are never touched (deduped by name)
python manager.py skill --remote URL <name...>  # install skill(s) fetched from a remote git repo (https/ssh/git@/local repo); registers the remote, clones into the manager cache, deploys from it
python manager.py remote                   # list registered remotes: url, subpath, ref, skill count, last fetch
python manager.py remote --add URL [-n NAME] [-p SUBPATH] [--ref REF]  # register + fetch without installing; conflicts need --force
python manager.py remote --update          # re-fetch all remotes (git fetch --depth 1, reset to the tracked ref); names narrow it
python manager.py remote --remove NAME     # unregister and delete its cache; warns which agent links point into it
python manager.py upstream                 # list skills linked to an upstream repo (same as --status)
python manager.py upstream --link NAME --remote URL [-p SUBPATH] [--ref REF] [--into PATH]  # attach provenance to a skill already on disk and clone the repo into the shared cache
python manager.py upstream --status [NAME] [--offline]  # fetch each repo and say whether the creator changed the skill, and whether the local copy was edited
python manager.py upstream --update [NAME|--all]  # refresh the cache and pull upstream changes into the recorded copy (locally modified copies need --force; backed up first)
python manager.py upstream --unlink NAME   # forget the provenance only; files and cache stay
python manager.py lint --remote          # also lint every skill found in the registered remotes
python manager.py report --remote        # include remote skills in the inventory (their own git state shown)
python manager.py find <name> --remote   # search remotes too: a remote skill resolves even if absent from the registry
python manager.py interactive            # arrow-key multi-select checklist: toggle which skills stay installed (space toggles, typing filters, ctrl-a all, ctrl-i invert, enter plans) - shows the install/uninstall plan and applies nothing until you confirm; --no-tui falls back to a numbered prompt
python manager.py targets --register NAME --skills-dir PATH [--instructions PATH ...]  # register or update a target; conflicting values error unless --force
python manager.py targets --unregister NAME  # unregister a target (a seeded default stays unregistered until re-set)
python manager.py collection                 # list skill bundles (JSONC files in _Resources/collections)
python manager.py collection create          # wizard: name, description, pick skills, confirm - or pass name + skill names, or --from file.jsonc
python manager.py collection install NAME --into ./project  # deploy every member into a local project folder (links by default; --copy for tracked hard copies)
python manager.py targets --alias agv gemini # short name for a target, usable anywhere a target name is (--targets, claim); cannot shadow an existing name
python manager.py instructions --targets qoder  # deploy _Resources/AGENTS.md into the selected targets' instruction files
```

Skill names match by bare folder name at any depth: `python manager.py skill update` reaches `Groups/Code/update`, and a path tail (`Code/update`) works too. The current folder wins over the registry; when two folders share a name the candidates are listed instead of guessed. A single clear typo (`updte`) is corrected with a printed note, and `find`, `report` and `--remove` print a "did you mean" hint when nothing matches.

`find` lookup ignores case and separator style, accepts a registry path tail, and hints over the same names it searched, so internal modules and group folders count (`find seam` finds `seams`). Prefix, suffix, contiguous-substring and per-token typo matches beat fuzzy similarity to a different word (`find search` puts `search-deeply` first; `find deep` and `find serch` still reach it). Archived skills appear with an `archive` label and a retired note. The `skill` command explains a near-miss internal module or group folder instead of suggesting an unrelated skill.

To add or move a skill, regenerate the catalog data in `_Docs/` with `python _Scripts/regen_docs_catalog.py` (rewrites `quick-index.md`, `skill-details.md`, `archive.md` and the README header counts from the skills on disk), then verify with `lint --strict --readme`.

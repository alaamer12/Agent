# _Docs — Documentation Index

The catalog data split out of [README.md](../README.md) on 2026-11-16. The README stays the slim entry point; everything it used to carry lives here. `manager.py lint --readme` checks these files against the skills on disk.

| File | What it holds |
|---|---|
| [skill-types.md](skill-types.md) | The three composition types (Meta-Skill, Battery-Skill, Skill), groups and support folders, how to inspect types. |
| [specialization.md](specialization.md) | The `specialized` frontmatter: meaning, naming conventions, and how to add a specialized skill to a battery. |
| [skill-state.md](skill-state.md) | The `state` frontmatter (`stable`/`experimental`/`deprecated`/`archive`), the Archive-folder rule, and why state is independent from SemVer. |
| [last-updated.md](last-updated.md) | The `last_updated_at` frontmatter (`YYYY/MM/DD`): the last content-change date, version-neutral like `state`, enforced on archives too. |
| [derived.md](derived.md) | The optional `derived` provenance key: naming the source skill, and how it differs from `specialized` and composition. |
| [lint-accept.md](lint-accept.md) | `lint-accept` frontmatter: waiving an intentional lint finding with a recorded reason, rule ids, behavior. |
| [argument-hint.md](argument-hint.md) | The command/mode → `argument-hint` declaration rule: what the detector counts, what it ignores, how to waive a misfire. |
| [folder-name.md](folder-name.md) | The `folder-name` rule: skill folders are lowercase english letters and hyphens only, `Groups/` category folders are Upper case. |
| [orphan-files.md](orphan-files.md) | The `orphan-file` rule: what counts as a reference, how ownership follows Skill/Battery/Meta composition, and what is structurally exempt. |
| [absolute-paths.md](absolute-paths.md) | The `absolute-path` rule: which machine-specific paths are flagged, smart paths that replace them, and the placeholder/shebang/system exemptions. |
| [single-language.md](single-language.md) | The `single-language` rule: a `specialized: none` skill whose labeled code fences all share one language family; what counts, what never counts, and how to waive. |
| [package-manager.md](package-manager.md) | The `package-manager` rule: no `npm`/`npx` anywhere in a skill's files — use `bun`/`bunx`. |
| [portable-scripts.md](portable-scripts.md) | The `portable-scripts` rule: no `.sh`/`.ps1`/`.bat`-style script files — port to Python or JavaScript via bun. |
| [skill-length.md](skill-length.md) | The under-200-lines `SKILL.md` rule, the solo-file exemption, and the `report` solo flag. |
| [crossreferences.md](crossreferences.md) | `manager.py crossreference` (skill-to-skill mention graph) and `manager.py instructions` (deploying `_Resources/AGENTS.md`). |
| [collections.md](collections.md) | `manager.py collection`: user-defined skill bundles as JSONC files, the three create modes, and `install --into` project deploys. |
| [upstream.md](upstream.md) | `upstream`: record the git repo a local skill came from, check for creator changes, and pull them into the copy. |
| [quick-index.md](quick-index.md) | Quick Index: one bullet per top-level skill, grouped by category. |
| [skill-details.md](skill-details.md) | Skill Details: path, description, use-case, usage, parent/sub-skills per skill, nested skills included. |
| [archive.md](archive.md) | Archived skills under `_Archive/`, kept for reference, not linked or synced. |

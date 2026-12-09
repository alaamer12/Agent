# Feature flags

The registry of every flag in this project, plus a **Flag Dossier** (a folder with `index.md`) for the flags that are hard to undo: features closed by removing code, features on several platforms, or anything with data/migration impact. Simple flags are just a row here.

- A flag without an owner and a `Review by` date does not ship (owner is optional in the *lite* tier).
- Closing a feature by removing code requires a dossier **in the same change**.
- When a flag is retired, its row is removed; its dossier (if any) stays with status `retired` as history.
- Strictness depends on the project tier in `ff.config.json` (lite / standard / scale).
- Keep this table in sync with `python <ff-skill>/scripts/ff_check.py --dir docs/feature-flags --write-registry`.

<!-- ff-registry:start -->
| Key | Title | Type | Mode | Status | Parent | Platforms | Owner | Review by | Cleanup ticket | Dossier |
|---|---|---|---|---|---|---|---|---|---|---|
<!-- ff-registry:end -->

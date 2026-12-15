# USAGE.md & INSTALL.md

## Purpose & When to Include
`INSTALL.md` and `USAGE.md` are **baseline files — major priority for any project** alongside `README.md`. They are not overflow valves to be created only when the README gets fat; they are where installation and usage documentation *lives by ownership*, and `README.md` links to them instead of carrying the detail.

- **Always include `INSTALL.md` when:** the project can be installed, built, deployed, or run at all — even a single-command install earns a short honest file (prerequisites, the verified command(s), verification step, upgrade/uninstall where relevant).
- **Always include `USAGE.md` when:** the project can be operated — CLI flags/subcommands, config files, API usage, workflows, input/output formats. Even a small tool's honest usage page beats usage detail buried in a README.
- **Skip only when:** there is literally nothing to install or operate (pure prose/notes repo) — and say so explicitly in the report. Never pad either file to look complete.

## Canonical Names & Placement
- Root (`INSTALL.md`, `USAGE.md`) or `docs/` (`docs/installation.md`, `docs/usage.md`) — follow existing repo doc layout. Always link prominently from `README.md`.

## Best Practices & Standards
1. **Strict ownership — zero overlap across the trio:**
   - `README.md` carries identity, motivation, audience, feature overview, and navigation **only** — never installation procedures, download methods, or usage documentation. Its entire install/usage job is a clear link.
   - `INSTALL.md` covers full prerequisites, platform-specific methods, environment variables, verification steps, upgrade/uninstall instructions, and common install troubleshooting.
   - `USAGE.md` covers full command/config reference, real-world workflows, input/output formats, and edge cases.
   - **Boundary violations found during an audit are fixed, not reported-and-left:** install steps or usage detail discovered inside `README.md` get extracted into the owning file (created if missing); usage found inside `INSTALL.md` or install steps inside `USAGE.md` get moved likewise. Leave a link behind — never keep two copies that can drift.
2. **Zero drift, zero invention:**
   - Every command, flag, env var, config key, and default value must be verified directly against source code, CLI help/argument parser, manifests, or config schemas.
   - Mark every user-supplied placeholder clearly (e.g., `<API_KEY>`, `/path/to/config.yml`).
3. **Include verification steps:** End each installation path with a concrete command that confirms the install actually succeeded (e.g., `<tool> --version` or a minimal smoke command verified in the repo).
4. **Sync cross-links:** When install/usage detail is split out of `README.md`, the README keeps only a link to the owning file — duplicated detail is removed as part of the fix, not left to drift.

## User-Owned Decisions
- Whether to keep deep docs in root (`USAGE.md`/`INSTALL.md`) vs `docs/` vs a dedicated docs site.
- Permission to trim duplicated sections from `README.md` when extracting.

## Anti-Patterns
- Skipping `INSTALL.md`/`USAGE.md` because "it's only a small project" — small earns a small file, not no file.
- Leaving install steps or usage documentation inside `README.md` instead of linking to the owning file.
- Leaving conflicting commands or outdated flags between `README.md`, `INSTALL.md`, and `USAGE.md`.
- Documenting CLI flags or config options that don't exist in the actual code.

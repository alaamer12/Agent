# CONTRIBUTING.md

## Purpose & When to Include
Turns willing newcomers into productive contributors by explaining the real workflow, quality bar, and boundaries of the repository.

- **Include when:** Any open-source library, CLI, app, or multi-developer repository accepting pull requests or issues from outside a single author.
- **Omit when:** Personal throwaway repos or read-only mirrors that explicitly do not accept contributions (in that case, a one-line note in `README.md` suffices).

## Canonical Names & Placement
- Root (`CONTRIBUTING.md`), `.github/CONTRIBUTING.md`, or `docs/CONTRIBUTING.md`.
- GitHub precedence: **`.github/` > root > `docs/`** — check all three before creating. GitHub automatically links this file when someone opens an issue or PR.

## Recommended Structure (Project-Adaptive)
Include only sections grounded in real repo practices:

1. **Ways to contribute:** bug reports, docs fixes, feature proposals, code PRs — plus what is *out of scope* (saves contributors wasted effort).
2. **Before writing code:** when to open an issue/discussion first (e.g., for breaking changes or new features vs small typo/bug PRs).
3. **Local development setup:** exact prerequisites (runtime versions from `.nvmrc`/`pyproject.toml`/`rust-toolchain.toml`), clone, install, build, and run commands — **verified against real scripts**.
4. **Testing, linting, and type-checking:** exact commands that CI actually runs (derived from `.github/workflows/` or project scripts).
5. **Commit, branch, and PR conventions:** branch naming (only if enforced), commit format (e.g., Conventional Commits — only if the repo actually uses it!), PR size expectations, changelog entry rule (if applicable).
6. **Review & merge process:** what happens after opening a PR, who reviews, realistic turnaround expectations.
7. **Links to related conventions:** `CODE_OF_CONDUCT.md`, `SECURITY.md` (do not report vulnerabilities in public PRs/issues), `ARCHITECTURE.md`.

## Best Practices & Standards
- **Every command verified:** Never write `npm test` if the repo uses `pnpm` or `bun`, or `pytest` if tests run via `uv run pytest`. Inspect lockfiles and CI workflows first.
- **Don't duplicate `README.md`:** Keep user installation in `README.md` / `INSTALL.md`; put contributor build-from-source and test harnesses in `CONTRIBUTING.md`.
- **Keep it scannable:** Contributors want to go from clone to passing test suite in under 5 minutes.

## User-Owned Decisions
- Whether large features require a prior issue/RFC before submitting a PR.
- CLA / DCO (`Signed-off-by`) requirements, if any (never invent a DCO/CLA policy the repo doesn't enforce).
- Preferred commit style if none is enforced yet.

## Anti-Patterns
- Generic boilerplate ("Fork the repo, create a feature branch, commit your changes, push, open a PR") that says nothing about how *this* project actually builds and tests.
- Documenting linters, formatters, or commit conventions that are not configured in the repository.
- Hiding critical prerequisites (Docker, env vars, database migrations, system libraries) needed to run tests.

# MAINTAINERS.md / OWNERS.md

## Purpose & When to Include
Provides a human-readable directory of who is currently responsible for maintaining the project or its subsystems (including roles, scope, and emeritus acknowledgments).

- **Include when:** Medium-to-large open-source projects or multi-team repositories where contributors need to know who stewards each area (especially when `CODEOWNERS` uses team slugs that hide individual points of contact).
- **Omit when:** Solo projects (author is already clear from `LICENSE`/repo owner) or small teams where `CODEOWNERS` alone suffices and a second file would just go stale.

## Canonical Names & Placement
- Root (`MAINTAINERS.md`, `MAINTAINERS`, or `OWNERS.md`) or `docs/MAINTAINERS.md`.

## Best Practices & Standards
1. **Include actionable fields:** Name, GitHub handle (`@user`), area/subsystem ownership, and affiliation (optional, useful in multi-vendor OSS).
2. **Separate Active vs Emeritus:** Move inactive maintainers into an **Emeritus** section rather than deleting them (preserves credit) or leaving them listed as active (creates ghost reviewers).
3. **Keep in sync with `CODEOWNERS` and `GOVERNANCE.md`:** Anyone listed as an active area maintainer should actually have review/merge authority for that area.
4. **Don't fabricate from `git shortlog`:** High commit count in the past does not mean someone is a current maintainer — confirm the active list with the project owner.

## User-Owned Decisions (Must Ask)
- Confirmed list of active maintainers, handles, and subsystem boundaries.
- Emeritus list (if any) and whether to include organizational affiliations.

## Anti-Patterns
- Guessing maintainers from top git committers without verifying they are still active.
- Confusing historical `AUTHORS` / `CONTRIBUTORS.md` with active `MAINTAINERS.md`.

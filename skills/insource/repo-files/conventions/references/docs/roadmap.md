# ROADMAP.md

## Purpose & When to Include
Communicates planned direction, milestones, and explicit non-goals so users and contributors know where the project is headed.

- **Include ONLY when:** The project owner has a real, active plan they want to share publicly (or tracked milestones/issues in the repo support it).
- **Omit by default:** Never invent a roadmap to make a repo look mature. An outdated or fabricated roadmap actively misleads adopters.

## Canonical Names & Placement
- Root (`ROADMAP.md`) or `docs/ROADMAP.md`. Link from `README.md` if present.

## Best Practices & Standards
1. **Horizon buckets over brittle calendar dates:**
   - Prefer **Now / Next / Later** (or **Current Milestone / Exploring / Non-Goals**) over hard dates unless dates are genuine committed deadlines.
2. **Explicit Non-Goals section:** Stating what the project will *not* build is often more valuable than listing features — it prevents redundant feature requests and unaligned PRs.
3. **Separate shipped from planned clearly:** Never mix implemented features with aspirational items without clear status markers (`Shipped`, `In Progress`, `Planned`, `Exploring`).
4. **Link to live tracking where available:** Point items to real GitHub Milestones, Issues, or Discussions (verify links exist).
5. **Include a living-document caveat:** State clearly that priorities can shift and dates/items are not binding commitments.

## User-Owned Decisions (100% Owner-Driven)
- Actual planned features, priorities, horizons, and non-goals.
- Whether to publish a standalone `ROADMAP.md` vs use GitHub Projects/Milestones.

## Anti-Patterns
- Fabricating "Q3: AI integration, Q4: Enterprise SSO" out of thin air.
- Leaving a `ROADMAP.md` from two years ago claiming "Coming in Q1 2024".
- Listing every minor bug fix instead of strategic direction.

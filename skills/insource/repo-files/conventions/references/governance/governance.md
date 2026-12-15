# GOVERNANCE.md

## Purpose & When to Include
Explains how decisions are made, who holds authority, how contributors earn maintainer status, and how conflicts or leadership transitions are handled.

- **Include when:** Large or growing open-source projects, multi-maintainer communities, foundation-hosted projects, or company-backed OSS where external contributors need clarity on power and neutrality.
- **Omit when:** Solo projects, small utilities, or closed/internal repos (where company org structure governs decisions).

## Canonical Names & Placement
- Root (`GOVERNANCE.md`) or `docs/GOVERNANCE.md`. Link to it from `README.md` and `CONTRIBUTING.md`.

## Recommended Structure (Evidence- and Owner-Grounded)
1. **Project model:** State honestly what governance model actually applies — e.g.:
   - *BDFL / Lead Maintainer* (one person has final say, community gives input).
   - *Maintainer Consensus / Lazy Consensus* (proposals pass unless a maintainer objects within N days; formal vote on deadlocks).
   - *Steering Committee / Technical Oversight* (elected or appointed seats, term limits, quorum).
2. **Roles & permissions:** Concrete roles mapped to real repo permissions (Contributor → Triager → Committer/Reviewer → Maintainer → Admin/Owner) — only include tiers that actually exist!
3. **Becoming a maintainer & stepping down:** Clear criteria for nomination/approval, plus an emeritus/inactivity policy so departed maintainers don't stall quorum forever.
4. **Decision-making process:** Everyday PRs vs significant changes (RFCs/ADPs), voting threshold, tie-breaking, and where public decisions are recorded.
5. **Corporate sponsorship & neutrality (if applicable):** Role of any sponsoring company, employer-diversity caps (if any), and trademark/domain ownership clarity.
6. **Amending governance:** How `GOVERNANCE.md` itself can be changed.

## Best Practices & Standards
- **Describe reality, not aspiration:** A small 3-maintainer project with a 10-page CNCF-style charter will ignore its own rules within a month. Match formality to actual team size.
- **Align with `MAINTAINERS.md` and `CODEOWNERS`:** Roles named in `GOVERNANCE.md` must match actual maintainer lists and repo permissions.

## User-Owned Decisions (100% Owner-Driven)
- Governance model (BDFL, consensus, committee, voting thresholds).
- Maintainer admission and emeritus rules.
- Sponsor/trademark statements.

## Anti-Patterns
- Inventing a steering committee, election cycle, or RFC process that nobody actually runs.
- Copying Kubernetes/Node.js governance boilerplate onto a 2-person project.

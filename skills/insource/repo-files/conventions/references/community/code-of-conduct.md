# CODE_OF_CONDUCT.md

## Purpose & When to Include
Sets clear behavioral expectations for community spaces (issues, PRs, discussions, chat) and establishes a concrete, trustworthy reporting and enforcement path.

- **Include when:** Multi-contributor open-source projects, public communities with active issues/discussions, or organization-backed OSS.
- **Omit when:** Private solo projects, internal-only repos already governed by an employer HR/code-of-ethics policy, or projects where nobody is willing/able to enforce reports.

## Canonical Names & Placement
- Root (`CODE_OF_CONDUCT.md`), `.github/CODE_OF_CONDUCT.md`, or `docs/CODE_OF_CONDUCT.md`.
- GitHub precedence: **`.github/` > root > `docs/`**. Check org-level `.github` defaults before adding a repo-local copy.

## Best Practices & Standards
1. **Use an established, battle-tested standard** rather than writing ad-hoc rules from scratch:
   - **Contributor Covenant 2.1** (widely adopted, 4-tier Enforcement Guidelines ladder) or **Contributor Covenant 3.0** (substantive rewrite introducing Encouraged/Restricted Behaviors and revised enforcement/reporting structure).
   - Alternatives where community-appropriate: Mozilla Community Participation Guidelines, Citizen Code of Conduct, Rust/Python/Django CoC (with attribution).
2. **Mandatory real reporting channel:** Every Code of Conduct *must* specify a real, monitored, private reporting method (e.g., dedicated email or form) and who receives reports. Leaving `[INSERT CONTACT METHOD]` is a critical defect.
3. **Recusal / escalation clarity (for multi-maintainer teams):** State what happens if a report involves one of the maintainers/moderators (e.g., alternative contact or recusal rule).
4. **Never silently upgrade standards:** Switching an existing repo from Contributor Covenant 2.1 to 3.0 (or replacing an existing CoC) changes community policy and **always requires explicit maintainer approval**.
5. **Scope alignment:** List the actual spaces the CoC covers (GitHub repo, Discussions, Discord, mailing list) — do not list spaces the project does not have.

## User-Owned Decisions (Must Ask)
- Which standard/version to adopt (e.g., Contributor Covenant 2.1 vs 3.0 vs custom/org policy).
- Exact monitored reporting contact (email/URL) and who handles enforcement.
- Scope of community spaces covered.

## Anti-Patterns
- Leaving `[INSERT EMAIL ADDRESS]` or using a fake/unmonitored address.
- Directing sensitive harassment reports to public GitHub Issues.
- Silently swapping Contributor Covenant versions during a routine "refresh docs" pass.

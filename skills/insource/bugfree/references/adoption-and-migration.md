# Adopting Bugfree in an existing codebase

> **Standing note.** Folder names, tools and the order of conventions are examples; pick what fits the project. A hybrid is always acceptable.

Do not rewrite everything. Migrate by decision, one convention at a time, with tests locking the result.

## Contents
1. Principles
2. The migration loop
3. Handling disagreeing call sites
4. Choosing the first conventions
5. PR shape
6. Rollout across a team
7. Pitfalls

## 1. Principles

- **Decision-first:** pick one micro-decision (e.g. text normalization), migrate *all* its call sites, then move on. Half-migrated decisions are worse than none (two systems).
- **Divergence is information:** where copies disagree, a bug probably exists. Surface it.
- **Lock it:** after migration, add lint/CI so it cannot regress.
- **Small, mechanical PRs** reviewers can verify by reading helper names.

## 2. The migration loop

1. **Inventory:** run the guard procedure (`references/guard-script-spec.md`); group hits by decision.
2. **Pick one decision** with the highest risk (user-visible, money, identity, search).
3. **Collect behaviors:** list every distinct inline variant and which call sites use each.
4. **Decide the contract** with the user when it is a product decision; record it in `CONTRACTS.md`.
5. **Write the helper + tests first**, including each existing variant as a documented case ("variant B used to return `""`, now returns `UNKNOWN`").
6. **Replace call sites** in one mechanical commit. No refactors mixed in.
7. **Review behavior changes** explicitly (list them in the PR description).
8. **Lock:** lint rule for that category moves from off to warn/error in migrated folders.
9. Repeat for the next decision.

## 3. Handling disagreeing call sites

Example: file A does `trim().toLowerCase()`, file B does `.toLowerCase()`.
- Do not pick the "most common" variant by default. Pick the one that matches the **intended** behavior; check with the user/product if ambiguous.
- Write the difference down: *"B did not trim, so `" abc"` never matched. After migration it matches."*
- If the change could surprise users (search results change, totals change), flag it for QA/product.
- Where one variant was a deliberate exception, give it its **own named helper** with a doc comment explaining why, rather than keeping inline code.

## 4. Choosing the first conventions

Good first targets (high payoff, low risk):
1. Presence vocabulary (`isAbsent`, `isBlank`) and the `UNKNOWN` placeholder.
2. Text normalization for search/match.
3. Number parsing and formatting (`toNumber`, `formatNumber`).
4. Plural and bounded-count display.
5. Date/age formatting and the clock provider.
6. Business functions for the one or two domain concepts that appear on many screens (NAV, price, status).

Delay: money arithmetic (needs a design), localization of plurals (needs product input).

## 5. PR shape

Title: `bugfree: centralize <decision>`.
Body sections: Contract (one paragraph), Helpers added, Call sites migrated (count), **Behavior changes** (list), Tests, Registry entry, Lint change.

## 6. Rollout across a team

- Put the registry and a one-page "which helper do I use?" index where people look (README of the owner folder).
- Review for helper names, not edge cases.
- Add the PR checklist to the repo template.
- Keep owner folders small and readable; people will read them.
- When someone adds a near-duplicate, redirect to the existing helper in review and link the contract.

## 7. Pitfalls

- **Big-bang rewrite:** unreviewable; migrate by decision.
- **Helper gold-plating:** options for hypothetical callers. Build to current call sites.
- **Silent behavior change:** the cardinal sin. Always list it.
- **Wrapping what needs no wrapping** (see `when-not-to-wrap.md`).
- **Helper in the wrong layer** making later business logic depend upward.

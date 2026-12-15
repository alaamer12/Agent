# CODEOWNERS

## Purpose & When to Include
Automatically requests pull-request reviews from designated individuals or teams when specific paths change — and acts as a merge gate when paired with branch protection or repository rulesets.

- **Include when:** Multi-developer teams or multi-maintainer repositories with distinct ownership zones (frontend/backend/infra/migrations/security) or high-risk files (`.github/workflows/`, `Dockerfile`, auth/billing).
- **Omit (or scope tightly) when:** Single-maintainer repositories — **on GitHub, you cannot approve your own pull request**, so putting `* @solo-owner` with required code-owner reviews locks the solo owner out unless they bypass rulesets. Even on small repos, targeted ownership of sensitive paths only makes sense when a second reviewer exists.

## Canonical Names & Placement
- `.github/CODEOWNERS` (**recommended** — keeps root clean and lets you protect `.github/` as a whole), root `CODEOWNERS`, or `docs/CODEOWNERS`.
- GitHub reads only the first one found in precedence order: **`.github/` > root > `docs/`**. Check all three before creating.

## Best Practices & Standards (Critical Syntax Rules)
1. **Last-match-wins (order is decisive):**
   - Put broad catch-all patterns (`* @org/core`) at the **top** and specific overrides (`/infra/ @org/sre`) **below** them. Placing `*` at the bottom silently cancels every rule above it.
   - Protect `CODEOWNERS` itself and CI workflows at the **very bottom** of the file so nothing overrides them:
     ```
     /.github/workflows/ @org/security
     /.github/CODEOWNERS @org/admins
     ```
2. **Valid owners & silent failure traps:**
   - Formats: `@username`, `@org/team-name`, or email linked to a GitHub account.
   - **Team permission trap:** An `@org/team` must be visible and have explicit **write access** to the repository, or GitHub silently ignores the rule (even if individual members have write access!).
   - All owners for a pattern must be on **one line**. Listing the same pattern twice causes the second line to completely replace the first.
   - A pattern with **no owners** clears ownership for that path (useful for generated files under an owned directory).
3. **`.gitignore` syntax that DOES NOT WORK in `CODEOWNERS`:**
   - `!` negation does **not** work.
   - `[a-z]` character ranges do **not** work.
   - Escaping `#` with `\#` does **not** work.
   - Paths are **case-sensitive** even if developers work on macOS/Windows.
4. **Advisory vs Enforced (must tell the user):**
   - `CODEOWNERS` alone only *requests* reviews; it blocks nothing until **"Require review from Code Owners"** is enabled in a Branch Protection Rule or Repository Ruleset.
   - Note also: approval from **any one** listed owner satisfies the requirement (multi-team mandatory approval requires rulesets, not a single CODEOWNERS line).
5. **Prefer teams over individuals:** `@org/payments` survives vacations and offboarding far better than `@alice`.

## User-Owned Decisions (Must Ask)
- Real GitHub `@usernames` or `@org/team` slugs (never invent handles).
- Whether to cover the entire repo (`*`) or only sensitive paths (CI workflows, auth, migrations, `CODEOWNERS`).
- Confirmation that branch protection / rulesets will be configured (and how single-maintainer bypass works if applicable).

## Anti-Patterns
- Putting `* @team` at the bottom of the file.
- Using `!` negation copied from `.gitignore`.
- Leaving `/.github/CODEOWNERS` unowned so any contributor can edit ownership rules in a PR.
- Naming nonexistent teams or departed employees.

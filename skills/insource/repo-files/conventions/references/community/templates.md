# ISSUE_TEMPLATE/, PULL_REQUEST_TEMPLATE.md & DISCUSSION_TEMPLATE/

## Purpose & When to Include
Reduces low-signal bug reports and incomplete pull requests by prompting for the exact facts maintainers need.

- **Include when:** Multi-contributor or active public repositories where bug reports routinely miss reproduction steps/versions, or PRs miss tests/context.
- **Omit when:** Solo repos with rare external issues, or repos where friction would discourage valuable lightweight feedback.

## Canonical Names & Placement
- **Issue templates (`.github/ISSUE_TEMPLATE/` only):**
  - Prefer **GitHub Issue Forms (`.yml`)** over free-form `.md` templates — forms enforce `required: true` fields, dropdowns (OS, version, component), and structured rendering.
  - Include **`.github/ISSUE_TEMPLATE/config.yml`** to control `blank_issues_enabled` and add `contact_links` (pointing to `SUPPORT.md` / Discussions / `SECURITY.md`).
- **Pull request template:**
  - `.github/PULL_REQUEST_TEMPLATE.md` (or root / `docs/`, or `.github/PULL_REQUEST_TEMPLATE/` directory for multiple named templates selected via `?template=name.md`).
- **Discussion templates (`.github/DISCUSSION_TEMPLATE/` only):**
  - Optional `.yml` forms matching *existing* GitHub Discussions category slugs (only create if Discussions are enabled and categories are known).

## Best Practices & Standards
1. **Issue Forms (`.yml`) discipline:**
   - Keep forms short: ask only for fields maintainers actually use to triage (summary, reproduction steps, expected vs actual, environment/version).
   - Validate schema keys: `name`, `description`, `body` (valid element types: `markdown`, `textarea`, `input`, `dropdown`, `checkboxes`).
   - **Label trap:** Any `labels:` specified in an issue template must actually exist in the repository (or `.github` default repo) — verify or flag in the report.
   - Include a security reminder or `config.yml` link directing vulnerabilities to `SECURITY.md`.
2. **Pull Request template discipline:**
   - Keep it crisp (10–25 lines): *What changed & why*, *Related issue*, *How it was tested*, and a short checklist grounded in **real repo checks** (actual test/lint commands, docs/changelog update if relevant).
   - Never add bureaucratic checkboxes for things the project doesn't have (e.g., "Updated Storybook" when there is no Storybook).
3. **Don't set `blank_issues_enabled: false` carelessly** unless the provided templates cover every valid reason someone should open an issue (otherwise users jam unrelated topics into the Bug Report form).

## User-Owned Decisions
- Whether blank issues should be disabled (`blank_issues_enabled: false`).
- Desired issue types (e.g., bug report + feature request vs bug report only).
- Discussion category slugs if `DISCUSSION_TEMPLATE/` is requested.

## Anti-Patterns
- 15-field issue forms that feel like a tax return.
- PR checklists referencing nonexistent scripts, test suites, or bots.
- Creating `DISCUSSION_TEMPLATE/` files for categories that don't exist in GitHub Discussions.

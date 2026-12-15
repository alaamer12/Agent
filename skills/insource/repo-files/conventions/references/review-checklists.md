# repo-files — Review Checklists & Safe Execution

Load this file when auditing existing convention files (SKILL.md §1) and before declaring work done (SKILL.md §8). Every item is an evidence check, not a box to tick mechanically.

## 1. Evidence sweep (before proposing or editing)

Inspect proportionally to the files in scope:

- **Existing convention files across all host locations:** check root, `.github/`, `docs/`, and web static/public roots (`public/.well-known/`, `static/.well-known/`).
- **Package & build manifests:** `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `composer.json`, `*.csproj`, `Makefile`, `justfile` — read license, version, authors, repository URL, scripts, and runtime constraints.
- **Git metadata:** `git status`, `git log -n 20`, `git tag`, `git shortlog -sne` (for real contributors, duplicate identities, release history, remote host GitHub/GitLab/Codeberg).
- **CI / automation configs:** `.github/workflows/`, `.gitlab-ci.yml`, linter/formatter configs (`.prettierrc`, `ruff.toml`, `rustfmt.toml`) — ground `CONTRIBUTING.md`, PR templates, and `.editorconfig` in what actually runs.
- **Existing `README.md` and docs:** detect existing terminology, voice, cross-links, and whether the documentation baseline trio (`README.md` / `INSTALL.md` / `USAGE.md`) exists and respects the ownership boundary — install/usage detail embedded in `README.md` is a defect to fix by extraction, not by leaving it.

## 2. Auditing existing convention files (defect hunt)

Check existing files against the *current* repository:

- [ ] **Duplicate / shadowed files** (e.g., `SECURITY.md` in both root and `.github/`, where `.github/` silently overrides root on GitHub).
- [ ] **Placeholder or dead contacts** (`insert email here`, `example.com`, unmonitored addresses, dead Discord/Slack invites).
- [ ] **License drift** (`LICENSE` text disagrees with `package.json`/`pyproject.toml`/`CITATION.cff`/`README.md`, or has an unedited `[year] [fullname]` template placeholder).
- [ ] **Stale commands** in `CONTRIBUTING.md`, `INSTALL.md`, `USAGE.md`, or PR templates (wrong package manager, removed scripts, outdated runtime version).
- [ ] **Broken `CODEOWNERS`** (nonexistent `@user`/`@org/team`, team without write access, catch-all `*` placed at the bottom overriding specific rules, unsupported `!` negation or `[a-z]` ranges, `CODEOWNERS` itself unprotected).
- [ ] **Stale `CHANGELOG.md`** (raw `git log` dump, oldest-first order, missing `[Unreleased]`, inconsistent dates, missing breaking changes).
- [ ] **Expired `security.txt`** (`Expires` date in the past or > 1 year out, missing `mailto:`/`https://` scheme, served from wrong path).
- [ ] **Invalid `CITATION.cff`** (missing required CFF 1.2.0 keys, stale version/date, unquoted special YAML strings).
- [ ] **Empty-promise policies** (`SECURITY.md` promising a 24h SLA nobody enforces, `ACCESSIBILITY.md` claiming WCAG AA without verification, `ROADMAP.md` with years-old abandoned dates).
- [ ] **Unintended policy upgrades** (e.g., silently rewriting Contributor Covenant 2.1 into 3.0 without maintainer approval).

## 3. Cross-file consistency pass

Verify every pair that exists in the repo:

- [ ] `LICENSE` ↔ manifest `license` ↔ `CITATION.cff` `license` ↔ `README.md`
- [ ] `SECURITY.md` ↔ `/.well-known/security.txt` ↔ `ISSUE_TEMPLATE/config.yml`
- [ ] `CONTRIBUTING.md` ↔ `PULL_REQUEST_TEMPLATE.md` ↔ CI workflows
- [ ] `SUPPORT.md` ↔ `ISSUE_TEMPLATE/config.yml` ↔ `README.md`
- [ ] `INSTALL.md` / `USAGE.md` ↔ `README.md`
- [ ] `CODEOWNERS` ↔ `MAINTAINERS.md` ↔ `GOVERNANCE.md`
- [ ] `.editorconfig` ↔ formatter/linter config (Prettier, ESLint, Ruff, Black, rustfmt, gofmt)
- [ ] `.mailmap` ↔ `AUTHORS` / `CONTRIBUTORS.md`

## 4. Safe application & draft mode

Before writing any file:

1. Inspect `git status` and preserve unrelated uncommitted work.
2. Confirm the exact destination path (never overwrite an existing file at a sibling path without checking precedence).
3. Prefer **targeted edits** over full rewrites when updating an existing useful file.
4. Check formatting integrity: valid YAML (for `.yml`/`.cff`), valid Markdown (heading hierarchy, closed code fences, working relative links), LF line endings (unless repo enforces CRLF), final trailing newline.
5. **Draft mode:** If the user asked for drafts, review, or recommendations without modifying the repository, output the proposed files/diffs cleanly in chat and touch no project files.

## 5. Verification honesty & completion report

Never claim a file or command was validated unless you actually ran the check. Split the final report into three explicit buckets:

1. **Validated / tested:** exact checks executed (e.g., YAML parse check, `cffconvert --validate`, commands executed from `CONTRIBUTING.md`, relative link checks, `git check-ignore` checks).
2. **Reviewed against repo config:** items verified statically by reading manifests, workflows, and git history without live execution.
3. **Requires manual platform action / could not verify:** anything outside the local repo (e.g., enabling GitHub Private Vulnerability Reporting in Settings, enabling branch protection / ruleset `Require review from Code Owners`, confirming team write permissions on GitHub, verifying `/.well-known/security.txt` is served over HTTPS with `Content-Type: text/plain`, legal counsel review).

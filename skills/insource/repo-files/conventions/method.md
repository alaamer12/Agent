# Conventions

**Method of the [`repo-files`](../SKILL.md) battery** — reached as `/repo-files conventions <target>`. This file owns all standard repository convention files **except `README.md`** (the `readme` method's domain); `repo-files/` itself owns nothing but the routing.

**The objective is not to fill a repository with standard-looking files. It is to give the project the exact legal, community, security, governance, lifecycle, and hygiene files its real scale, audience, and maturity warrant — grounded in repository evidence and explicit owner intent.**

Empty or dishonest convention files are worse than absent ones: a `SECURITY.md` with an unmonitored email, a `CODE_OF_CONDUCT.md` with a placeholder contact, a `CODEOWNERS` referencing nonexistent teams, or a `GOVERNANCE.md` for a solo weekend tool erodes trust instead of building it.

## 0. Scope & boundaries with sibling skills

This method covers standard repository convention files across Markdown (`.md`), plain text (`.txt` or extensionless), YAML/CFF (`.yml`, `.cff`), and dotfiles — **excluding** files owned by specialized sibling skills:

- **`README.md`** → owned by the `readme` method of this battery (`/repo-files readme`). This method may link to `README.md` or split overflowing install/usage sections out into `INSTALL.md` / `USAGE.md`, and must keep cross-links consistent, but does not rewrite `README.md` unless asked.
- **`AGENTS.md` / `CLAUDE.md`** → owned by `agents-md`.
- **Full multi-pillar technical architecture suites** → owned by `architecture`. Here, `ARCHITECTURE.md` is strictly the lightweight contributor map (module boundaries and invariants).

## 1. Create, audit, or update — decide first

Inspect the repository before choosing files or mode.

- **Single-file request** (e.g., "add `SECURITY.md`", "fix `CHANGELOG.md`") → inspect the repo for evidence relevant to that file, load only its reference file below, check whether it already exists at any host-supported path, and create or update it.
- **Repo-wide audit or setup** (e.g., "set up repo conventions", "audit community health files") → run the **Evidence sweep** (`references/review-checklists.md`) and apply the **Project-Profile Gate** (`references/selection-matrix.md`) to propose a justified shortlist (explicitly stating what is recommended, what is optional, and what is intentionally omitted).
- **Documentation baseline — evaluated first, for every project:** `README.md` (the `readme` method), `INSTALL.md`, and `USAGE.md` are the major-priority trio. Any project that can be installed or operated gets all three; each owns exactly its slice and they never overlap (ownership rules in §7). They are the first files proposed in any repo-wide setup — before LICENSE, before templates, before everything else.
- **Existing files present** → audit them against the real repo before changing anything. **Targeted edits over blind rewrites**; preserve established paths, voice, legal text, and org-level `.github` defaults unless changing them fixes a concrete defect.

## 2. Project-Profile Gate — fight template bloat

**Baseline before profile:** the documentation trio `README.md` + `INSTALL.md` + `USAGE.md` is recommended for **any** project — it is not gated by scale, visibility, or maturity. The `readme` method owns `README.md`; this method owns `INSTALL.md` and `USAGE.md`. Only a project with literally nothing to install or operate (a pure essay or notes repo) may skip them — and the report must state that reason explicitly. When in doubt, a minimal honest file beats an absent one; padding is still forbidden (anti-bloat rules below apply to these too).

Before creating multiple files *beyond the baseline*, classify the repository from actual evidence (manifests, git history, contributor count, CI/CD, deployment targets, visibility, package publishing, research markers) using `references/selection-matrix.md`:

- **Solo / small utility or internal tool** → minimal set (`LICENSE` if shared, `.editorconfig`, `.gitignore`/`.gitattributes`, `CHANGELOG.md` only if released). Do **not** add `GOVERNANCE.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, or `FUNDING.yml`.
- **Published library / CLI / SDK** → add `CHANGELOG.md`, `SECURITY.md` (if handling untrusted input/network/auth), `CONTRIBUTING.md`, and `USAGE.md`/`INSTALL.md` only when `README.md` overflows.
- **Open-source community project (multi-contributor)** → add `CODE_OF_CONDUCT.md`, `ISSUE_TEMPLATE/` + `PULL_REQUEST_TEMPLATE.md`, `SUPPORT.md`, `CODEOWNERS` (for active teams), `ARCHITECTURE.md`.
- **Large / org-backed / multi-maintainer project** → add `GOVERNANCE.md`, `MAINTAINERS.md`, `NOTICE` / `THIRD_PARTY_NOTICES.md` (where legally required), `ACCESSIBILITY.md` (for UI/web/mobile apps), `.github/VULNERABILITY_REPORT.yml`.
- **Research / academic / dataset repo** → prioritize `CITATION.cff` (and `LICENSE`), plus reproducibility/data attribution where supported.
- **Deployed web service / public API** → consider `/.well-known/security.txt` (RFC 9116) alongside `SECURITY.md`.

Never add a file "for completeness" or to chase a green community-health checklist score when the project cannot honor what the file promises.

## 3. Respect host path precedence & non-negotiable locations

Placement is part of correctness — a valid file in the wrong directory is silently ignored by GitHub/GitLab/tools.

- **Root-only (never inherit from `.github` repo or move to `docs/`):**
  `LICENSE` (or `LICENSE.txt`/`LICENSE.md`/`COPYING`), `NOTICE`, `CITATION.cff`, `CHANGELOG.md`, `.editorconfig`, `.mailmap`, `.gitignore`, `.gitattributes`.
- **`.github/`-only (GitHub-specific automation/forms):**
  `FUNDING.yml`, `VULNERABILITY_REPORT.yml`/`.yaml`, `ISSUE_TEMPLATE/` (and `config.yml`), `DISCUSSION_TEMPLATE/`.
- **Multi-location GitHub community health files** (GitHub precedence: **`.github/` > root > `docs/`**):
  `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, `ACCESSIBILITY.md`, `CODEOWNERS`, `PULL_REQUEST_TEMPLATE.md`.
  - Check **all three** locations before creating a new file so you never create a shadow duplicate that overrides or is overridden by an existing one.
  - Check whether an organization-level `.github` repository already provides defaults before duplicating them locally.
- **Web well-known path:**
  `/.well-known/security.txt` (served over HTTPS as `text/plain` from the public web root — e.g. `public/.well-known/security.txt` or `static/.well-known/security.txt` depending on the framework).

## 4. Domain reference router — load only what you touch

Load the specific reference file(s) for the convention file(s) in scope before drafting or auditing:

### Core orchestration
- `references/selection-matrix.md` — Project-profile matrix, must-have vs optional vs anti-bloat table, and bundle proposal format.
- `references/review-checklists.md` — Evidence sweep, existing-file audit, cross-file consistency checks, safe apply, draft mode, and verification honesty.

### `references/legal/` — Licensing, attribution, and citation
- `references/legal/license.md` — `LICENSE`, `LICENSE.txt`, `LICENSE.md`, `COPYING`
- `references/legal/notice.md` — `NOTICE`, `NOTICE.txt`, `THIRD_PARTY_NOTICES.md`
- `references/legal/attribution.md` — `AUTHORS`, `CONTRIBUTORS.md`, `THANKS`
- `references/legal/citation.md` — `CITATION.cff`, `CITATION.md`

### `references/community/` — Contributors, conduct, support, and templates
- `references/community/contributing.md` — `CONTRIBUTING.md`
- `references/community/code-of-conduct.md` — `CODE_OF_CONDUCT.md`
- `references/community/support.md` — `SUPPORT.md`
- `references/community/templates.md` — `ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE.md`, `DISCUSSION_TEMPLATE/`
- `references/community/accessibility.md` — `ACCESSIBILITY.md`
- `references/community/funding.md` — `.github/FUNDING.yml`

### `references/security/` — Vulnerability disclosure
- `references/security/security-policy.md` — `SECURITY.md`, `.github/VULNERABILITY_REPORT.yml`
- `references/security/security-txt.md` — `/.well-known/security.txt` (RFC 9116)

### `references/governance/` — Ownership and decision-making
- `references/governance/codeowners.md` — `CODEOWNERS`
- `references/governance/governance.md` — `GOVERNANCE.md`
- `references/governance/maintainers.md` — `MAINTAINERS.md`, `OWNERS.md`

### `references/docs/` — Lifecycle and supplemental documentation
- `references/docs/changelog.md` — `CHANGELOG.md`, `HISTORY.md`, `NEWS`
- `references/docs/usage-and-install.md` — `USAGE.md`, `INSTALL.md`
- `references/docs/architecture.md` — `ARCHITECTURE.md`
- `references/docs/roadmap.md` — `ROADMAP.md`

### `references/hygiene/` — Repository and editor discipline
- `references/hygiene/editorconfig.md` — `.editorconfig`
- `references/hygiene/mailmap.md` — `.mailmap`
- `references/hygiene/git-files.md` — `.gitignore`, `.gitattributes`

## 5. Evidence, accuracy, and no-fabrication rules

Every claim, command, path, handle, email, version, and standard must trace to either repository evidence or explicit owner confirmation:

- **No fabricated contacts or handles:** Never invent `security@example.com`, `conduct@project.org`, placeholder GitHub teams (`@org/security`), PGP keys, funding handles, or Discord links. If a file requires a live contact or owner handle and none exists in the repo, **ask the user** or pause that file.
- **No fabricated legal text or license choices:** Choosing a license, changing a license, upgrading Contributor Covenant (e.g., 2.1 → 3.0), or drafting bespoke legal clauses is strictly owner-owned. Use verbatim canonical SPDX / standard texts when approved; never edit legal wording casually.
- **No fabricated promises:** Never invent vulnerability response SLAs ("we respond within 24 hours"), support guarantees, accessibility conformance claims (e.g., "WCAG 2.1 AA compliant" without an audit), or unapproved roadmaps.
- **Real commands only:** Every setup, lint, test, build, or release command in `CONTRIBUTING.md`, `INSTALL.md`, `USAGE.md`, or PR templates must be verified against actual project scripts, manifests, and CI workflows.
- **No generic AI filler:** Concise, direct, project-specific prose. Never paraphrase module names into fake architecture or paste raw `git log` dumps into `CHANGELOG.md`.

## 6. Coordinate strictly user-owned decisions

Handle technical craft, schema syntax, path placement, and repo-derived facts yourself. Ask concisely — **in one consolidated turn whenever possible** — only for policy, legal, or intent-dependent choices the repo cannot answer:

1. **Bundle approval** (in repo-wide setup): confirm which files from the proposed shortlist to create/update vs skip.
2. **Legal & policy choices:** license identifier + copyright holder name/year; Contributor Covenant version (2.1 vs 3.0) or alternative CoC; governance model and decision authority.
3. **Live channels & contacts:** security disclosure channel (GitHub Private Vulnerability Reporting vs monitored email) and honest response expectation; CoC enforcement contact; support channels; sponsorship accounts for `FUNDING.yml`.
4. **People & ownership:** actual `@user` / `@org/team` handles for `CODEOWNERS` and `MAINTAINERS.md`; author names/ORCIDs/DOIs/preferred paper for `CITATION.cff`.
5. **Plans & scope:** real roadmap items (if `ROADMAP.md` is requested); target accessibility standard and known gaps (if `ACCESSIBILITY.md` is requested).

Never ask for facts you can reliably read from `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `.git/config`, tags, CI workflows, or existing docs.

## 7. Cross-file consistency

Convention files form one coherent surface — never let them contradict each other:

- **`README.md` ↔ `INSTALL.md` ↔ `USAGE.md` — strict ownership, zero overlap:** `README.md` carries identity, motivation, audience, feature overview, and navigation only — it never contains installation procedures, download methods, or usage documentation (a link out is the whole job). `INSTALL.md` owns prerequisites, platform/package-manager methods, env vars, verification steps, upgrade/uninstall, and install troubleshooting. `USAGE.md` owns the command/config reference, workflows, I/O formats, and edge cases. **Finding install steps or usage detail inside `README.md` — or usage inside `INSTALL.md`, or install inside `USAGE.md` — is a violation to fix during the audit:** move the content to the owning file and leave a link; never leave two copies that can drift.
- `LICENSE` ↔ package manifest `license` field ↔ `CITATION.cff` `license` ↔ `README.md` license section.
- `SECURITY.md` ↔ `/.well-known/security.txt` `Policy`/`Contact` ↔ `README.md` security mention ↔ `ISSUE_TEMPLATE/config.yml` security redirect.
- `CONTRIBUTING.md` ↔ `PULL_REQUEST_TEMPLATE.md` ↔ CI workflow checks (commands, test suites, commit conventions).
- `SUPPORT.md` ↔ `ISSUE_TEMPLATE/config.yml` contact links (redirecting usage questions out of bug trackers).
- `INSTALL.md` / `USAGE.md` ↔ `README.md` quick start (no conflicting flags, env vars, or install commands).
- `CODEOWNERS` ↔ `MAINTAINERS.md` ↔ `GOVERNANCE.md` (no stale owners or conflicting authority).
- `.mailmap` ↔ `AUTHORS` / `CONTRIBUTORS.md` (consistent contributor identities).

## 8. Apply safely, validate, and report honestly

Before writing files: inspect git state, confirm paths (respecting host precedence), preserve unrelated edits, and honor **draft mode** if the user wants previews without touching repo files (`references/review-checklists.md`).

Before declaring done: run the final checks in `references/review-checklists.md` (schema/syntax checks for YAML, CFF, CODEOWNERS, RFC 9116 dates, Markdown fences/links, cross-file consistency), fix all in-scope issues — **including `README`/`INSTALL`/`USAGE` boundary violations found along the way** (extract misplaced install/usage content into the owning file rather than leaving the overlap) — and report honestly what was **validated/tested**, **reviewed against repo config**, and **blocked / requires manual platform activation** (e.g., enabling branch protection / ruleset `Require review from Code Owners`, enabling GitHub Private Vulnerability Reporting, or verifying `/.well-known/security.txt` HTTP headers on deployment).

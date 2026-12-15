# Project-Profile Gate & Selection Matrix

Load this file during repo-wide setup or audits (SKILL.md §2). Its job is to prevent **template bloat** by matching convention files to the repository's actual profile, scale, and operational capacity.

## Step 1: Classify the project from repository evidence

Inspect the repo before proposing files. Look for concrete signals:

| Signal | Where to check | What it implies |
| :--- | :--- | :--- |
| **Visibility & distribution** | Manifest (`private: true`), publish workflows, registry config (npm, PyPI, crates.io, Docker) | Private/internal repos rarely need `CODE_OF_CONDUCT.md`, `SUPPORT.md`, or `FUNDING.yml`. |
| **Contributor count & team structure** | `git shortlog -sn`, org ownership, PR history | Solo repos do not need `GOVERNANCE.md` or full-repo `CODEOWNERS` (single maintainers cannot self-approve PRs on GitHub). |
| **Release cadence** | Git tags, GitHub Releases, semantic version bumps | Projects with versioned releases benefit strongly from `CHANGELOG.md`. |
| **Attack surface** | Auth, crypto, network servers, parsers, CLI/SDK handling untrusted input, deployed domains | High attack surface justifies `SECURITY.md` (and `security.txt` for public web domains). |
| **Academic / research context** | Papers, BibTeX/DOI references, Zenodo config, datasets, notebooks | Strong signal for `CITATION.cff`. |
| **UI / end-user surface** | Web/mobile frontend, design system, UI component library | Relevant for `ACCESSIBILITY.md`. |
| **License & bundled third-party code** | `LICENSE`, Apache-2.0, vendored folders, compiled bundles | Apache-2.0 forks/bundled apps may legally require `NOTICE` or `THIRD_PARTY_NOTICES.md`. |
| **README weight** | Length and complexity of install/usage in `README.md` | Split `INSTALL.md` / `USAGE.md` only when `README.md` is demonstrably overloaded. |

## Step 2: Selection matrix by project profile

Legend: **Core** (recommend by default) · **Conditional** (add only when the trigger holds) · **Omit** (do not create unless explicitly requested).

**Documentation baseline (applies to every column):** `README.md` + `INSTALL.md` + `USAGE.md` are the major-priority trio for any project that can be installed or operated — recommended before any file in this matrix, regardless of profile. `INSTALL.md`/`USAGE.md` are Core in every profile for that reason; the `readme` method owns `README.md`.

| Convention File | Solo / Small Utility | Published Library / CLI | Multi-Contributor OSS | Large / Org-Backed OSS | Research / Dataset | Deployed Web / API |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `LICENSE` | Core (if shared) | Core | Core | Core | Core | Conditional |
| `NOTICE` / `THIRD_PARTY_NOTICES` | Omit | Conditional (Apache-2.0 / bundled) | Conditional | Conditional | Omit | Conditional (if distributed) |
| `AUTHORS` / `CONTRIBUTORS.md` | Omit | Omit | Conditional | Conditional | Conditional | Omit |
| `CITATION.cff` | Omit | Conditional (scientific libs) | Omit | Conditional | Core | Omit |
| `CONTRIBUTING.md` | Omit | Core | Core | Core | Conditional | Conditional (internal dev guide) |
| `CODE_OF_CONDUCT.md` | Omit | Conditional (if public issues/PRs) | Core | Core | Conditional | Omit (if private) |
| `SUPPORT.md` | Omit | Conditional (high Q&A volume) | Core | Core | Omit | Conditional |
| `ISSUE_TEMPLATE/` & `PR_TEMPLATE` | Omit | Conditional | Core | Core | Omit | Conditional (PR template for teams) |
| `ACCESSIBILITY.md` | Omit | Conditional (UI libs) | Conditional (UI) | Conditional (UI) | Omit | Core (public web apps) |
| `FUNDING.yml` | Omit | Conditional (owner requests) | Conditional (owner requests) | Conditional (owner requests) | Omit | Omit |
| `SECURITY.md` | Omit | Core (if network/input/auth) | Core | Core | Omit | Core |
| `VULNERABILITY_REPORT.yml` | Omit | Omit | Conditional (with PVR enabled) | Core (with PVR enabled) | Omit | Conditional |
| `/.well-known/security.txt` | Omit | Omit | Omit | Conditional (if hosting web domain) | Omit | Core (public domain) |
| `CODEOWNERS` | Omit | Omit (if solo) | Conditional (2+ maintainers) | Core | Omit | Core (team repos) |
| `GOVERNANCE.md` | Omit | Omit | Conditional | Core | Omit | Omit (internal org handles) |
| `MAINTAINERS.md` | Omit | Omit | Conditional | Core | Omit | Conditional |
| `CHANGELOG.md` | Conditional (if versioned) | Core | Core | Core | Conditional | Conditional (API versions) |
| `USAGE.md` / `INSTALL.md` | Core | Core | Core | Core | Core | Core |
| `ARCHITECTURE.md` | Omit | Conditional (complex core) | Core | Core | Omit | Core (team onboarding) |
| `ROADMAP.md` | Omit | Omit (only if real plan) | Conditional (real plan) | Conditional (real plan) | Omit | Omit |
| `.editorconfig` | Core | Core | Core | Core | Core | Core |
| `.mailmap` | Omit | Conditional (duplicate git identities) | Conditional | Core | Omit | Conditional |
| `.gitignore` / `.gitattributes` | Core | Core | Core | Core | Core | Core |

## Step 3: Anti-bloat rules (hard stops)

1. **No empty promises:** Never recommend `SECURITY.md`, `CODE_OF_CONDUCT.md`, or `SUPPORT.md` if nobody will monitor the reporting/support channel.
2. **No ghost governance:** Never create `GOVERNANCE.md` or `MAINTAINERS.md` for a single-maintainer project unless the owner is actively transitioning to multi-maintainer governance.
3. **No speculative files:** Never create `ROADMAP.md`, `FUNDING.yml`, or `CITATION.cff` without real user-provided content or clear repo evidence.
4. **No org-default collisions:** If the organization's `.github` repo already supplies `CODE_OF_CONDUCT.md`, `SECURITY.md`, or `SUPPORT.md`, do not duplicate them into the repo unless repo-specific overrides are genuinely needed.

## Step 4: How to propose a bundle to the user

Present a compact table before writing files on a repo-wide setup:

- **Recommended now** (file, target path, one-line reason grounded in repo evidence).
- **Optional / situational** (file, trigger condition).
- **Intentionally skipped** (briefly explain why — e.g., "Skipped `GOVERNANCE.md` and `FUNDING.yml`: single-maintainer repo with no sponsorship config").
- **Decisions needed from you** (consolidated list of user-owned inputs required before drafting).

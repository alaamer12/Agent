---
name: repo-files
version: 2.0.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: "Repository-files battery — a router over two internal methods. Routes any standard repo file request to the method that owns it: `readme` (README.md — evidence-grounded project introductions) and `conventions` (LICENSE, NOTICE, CITATION.cff, AUTHORS/CONTRIBUTORS, CHANGELOG, SECURITY.md, security.txt, CODEOWNERS, GOVERNANCE, MAINTAINERS, CONTRIBUTING, CODE_OF_CONDUCT, SUPPORT, issue/PR/discussion templates, ACCESSIBILITY, FUNDING.yml, ARCHITECTURE, ROADMAP, .editorconfig, .mailmap, .gitignore, .gitattributes). The documentation baseline trio — README.md + INSTALL.md + USAGE.md — is the major priority for any project, with strict ownership: README never carries install or usage detail. Use for repo health or community files, open-source setup, convention-file audits, README creation or refresh. Not AGENTS.md (agents-md), full architecture suites (architecture), or code changes."
argument-hint: "[readme|conventions] <file-or-audit>"
lint-accept:
  package-manager: "conventions reference docs mention npm only as a generic example of a command to verify against the repo's real package manager; they never prescribe it."
---

# repo-files

The `repo-files` Battery-Skill: one address for standard repository files, two internal methods underneath it.
**This file contains no functionality.** It decides which method to read and nothing else — no workflow,
no standards, no references. Everything that constrains the work lives in the method that performs it. The
methods are parts of this battery, not separately installable skills: `/repo-files` is the only entry point,
and the whole `repo-files/` tree installs as one unit.

## Methods

| What the request actually is | Read | Entry form |
|---|---|---|
| `README.md` — create, review, update, refresh, fix, or translate it; decide its structure, voice, sections, commands, badges, or language | [`readme/method.md`](readme/method.md) | `/repo-files readme <target>` |
| Any other standard repository file — legal (`LICENSE`, `NOTICE`, `CITATION.cff`), community (`CONTRIBUTING`, `CODE_OF_CONDUCT`, `SUPPORT`, issue/PR templates), security (`SECURITY.md`, `security.txt`), governance (`CODEOWNERS`, `GOVERNANCE`, `MAINTAINERS`), lifecycle (`CHANGELOG`, `USAGE`, `INSTALL`, `ARCHITECTURE`, `ROADMAP`), hygiene (`.editorconfig`, `.mailmap`, `.gitignore`, `.gitattributes`) — or a repo-wide convention audit/setup | [`conventions/method.md`](conventions/method.md) | `/repo-files conventions <file-or-audit>` |

## When both could fit, in this order

1. The target file is `README.md` (any case variant) → **readme**.
2. The target is any other named convention file, or the request is a repo-wide audit/setup of community, legal, security, governance, or hygiene files → **conventions**.
3. `AGENTS.md` / `CLAUDE.md` → leave this domain entirely (`agents-md` owns them; `conventions` only respects them as boundaries).
4. A full multi-pillar technical architecture suite → `architecture`; `conventions` covers only the lightweight `ARCHITECTURE.md` contributor map.

Pick **one** method per target and finish there. A repo-wide setup that touches both `README.md` and other files runs `conventions` for the convention files and `readme` for the README — name both methods in the report.

**The documentation baseline comes first, always:** `README.md` + `INSTALL.md` + `USAGE.md` are the major-priority trio for any project that can be installed or operated. Ownership is strict and non-overlapping — `readme` owns `README.md` (identity/motivation/features/navigation + links only, never install or usage detail), `conventions` owns `INSTALL.md`/`USAGE.md`. Audits that find boundary violations fix them by extraction, not by reporting and leaving.

## Out of this domain

| The request is really about | Go instead |
|---|---|
| `AGENTS.md` / `CLAUDE.md` rulebooks | `agents-md` |
| Full technical architecture documentation suites | `architecture` |
| Writing or fixing code, configs, CI | the project's own conventions |
| General docs-site or long-form documentation | `document` and siblings |

## The contract of this level

- **The router states no rules.** Evidence sweeps, no-fabrication policy, voice registers, path-precedence tables, user-owned decision lists — each lives with its owner: `readme/method.md` and `conventions/method.md`, backed by their own `references/` trees.
- **A rule that must hold across methods is written into each owner, not up here.** Duplicating it in the router creates a second place for the same rule to go stale.
- **Cross-file consistency between README and convention files** (`LICENSE` ↔ manifest ↔ README license section, `SECURITY.md` ↔ `security.txt`, etc.) is owned by `conventions` §7 — it is the method that sees both surfaces.

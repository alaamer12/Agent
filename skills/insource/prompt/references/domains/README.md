# Domain Sheets

Each `.md` file here expands one technical surface into concrete engineering
requirements the Prompt Compiler injects into compiled prompts. The shipped
sheets are a **starter set, not a closed list** — the skill must cover
whatever surface a task actually touches.

## Shipped sheets

| Sheet | Surface |
| :--- | :--- |
| `ui-and-frontend.md` | Pages, components, visual fidelity, responsive, i18n/RTL, a11y, SEO, web performance, assets, styling/linting |
| `auth-and-security.md` | Login, tokens, sessions, OAuth/OIDC, MFA, RBAC, security hardening, edge cases |
| `backend-and-data.md` | APIs, services, databases, contracts, validation, error architecture, resilience, observability |
| `architecture-and-quality.md` | Boundaries, seams, shared code, libraries/versions, refactoring, docs SSOT |
| `ops-testing-and-skills.md` | Slash-command skills, delegation, dev servers, testing cadence, final reports |

## Sheet conventions

- One file per surface; name it `<surface>.md` (kebab-case).
- Structure: a short intro line, then numbered concern sections. Each section
  names the *concern* and its observable requirements — edge cases, failure
  modes, security, performance — not implementation syntax.
- **Technology-neutral by default:** name the concern ("typed error
  contracts", "session lifecycle"), never mandate a single language,
  framework, or database unless the surface is inherently bound to one.
  Examples and library names are illustrative — mark them `e.g.` — and defer
  final selection to the project's conventions.
- No fabricated project facts: sheets describe what to *inspect and verify*,
  not what a specific repo contains.

## Adding a sheet

1. Write `references/domains/<surface>.md` following the conventions above.
2. Add a routing row to the table in `SKILL.md` Step 3 so the compiler knows
   when to load it.
3. Keep it proportional: cover the concerns a coding agent would otherwise
   skip, not an exhaustive textbook.

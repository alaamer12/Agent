# ACCESSIBILITY.md

## Purpose & When to Include
Documents the project's accessibility target, testing practices, known limitations, and how users with disabilities can report barriers. Recognized officially by GitHub as a community health file.

- **Include when:** Public web applications, mobile apps, desktop GUIs, design systems, and UI component libraries.
- **Omit when:** Pure backend libraries, headless CLIs without interactive UIs (unless terminal accessibility/screen-reader output is a deliberate feature), or internal scripts.

## Canonical Names & Placement
- Root (`ACCESSIBILITY.md`), `.github/ACCESSIBILITY.md`, or `docs/ACCESSIBILITY.md`.
- GitHub precedence: **`.github/` > root > `docs/`**.

## Best Practices & Standards
1. **Be strictly honest about conformance:**
   - Distinguish clearly between **target standard** (e.g., "We aim for WCAG 2.1 Level AA") and **verified conformance** (only claim compliance if an actual audit/testing supports it).
2. **Ground practices in real tooling:** Mention only accessibility checks that actually exist in the repo (e.g., `axe-core`, `jest-axe`, `eslint-plugin-jsx-a11y`, Lighthouse CI, keyboard navigation tests, screen-reader testing).
3. **Document known limitations transparently:** If specific views, charts, or third-party widgets currently have known gaps, state them plainly along with workarounds if available.
4. **Provide a concrete reporting path:** Link to an accessibility issue label/template or a monitored contact email so affected users can report barriers without friction.
5. **For UI component libraries:** Clarify shared responsibility — what the library handles (ARIA roles, focus management, keyboard roving tabindex) vs what consuming apps must supply (accessible labels, color contrast, page landmarks).

## User-Owned Decisions (Must Ask)
- Target accessibility standard (e.g., WCAG 2.1 AA / WCAG 2.2 AA).
- Known accessibility limitations or audit status.
- Monitored contact channel for accessibility reports.

## Anti-Patterns
- Claiming "100% WCAG 2.2 AAA compliant" without evidence or testing.
- Copy-pasting generic corporate legal statements unrelated to the repository's actual UI stack.

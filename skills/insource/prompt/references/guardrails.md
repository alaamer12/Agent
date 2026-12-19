# Obligations (Musts) & Anti-Shortcut Prohibitions (Never-Dos)

Coding agents predictably cut corners under complexity. Pair every major requirement in a compiled prompt with matching **Musts** and **Never-Dos** selected from the relevant categories below.

---

## 1. Real Functionality vs. Fakes
- **Must:** Wire real services, stores, backend contracts, state transitions, and business logic. Implement real loading, empty, success, and error states.
- **Never:** Present fake/hardcoded data as real data; leave decorative buttons pretending to work; leave `TODO`s for essential functionality; ship empty placeholder components just to complete visual layout. *(If genuine external assets like illustrations are missing, allow intentional asset fallbacks strictly for missing media — never for application logic.)*

## 2. Visual & Behavioral Fidelity
- **Must:** Treat the referenced design/file as the source of truth across layout, spacing, typography, color tokens, states, animations, and responsive breakpoints. Preserve original logic except for explicitly listed intentional changes.
- **Never:** Deliver a "similar design" or "simplified recreation"; silently redesign, modernize, or omit sections out of convenience; copy prototype-only navigation blindly over the real application's routes.

## 3. Architecture & Boundaries
- **Must:** Inspect existing architecture docs, golden rules, package boundaries, and dependency direction before editing. Place shared code at its true architectural ownership seam with small, focused modules.
- **Never:** Break architectural boundaries to achieve a fast result; introduce circular dependencies; import app-specific UI/stores into unrelated systems (e.g., marketing or shared core); build giant catch-all utility files; create abstractions purely to inflate shared file count.

## 4. Libraries & Dependencies
- **Must:** Check existing installed dependencies first, then official framework/first-party solutions, then reputable actively maintained third-party libraries. Verify the **latest stable compatible version** against official documentation and release notes; if the newest release breaks compatibility, choose the newest compatible stable version and document why.
- **Never:** Hand-roll complex UI primitives or infrastructure (modals, bottom sheets, date pickers, auth engines, charts) from scratch when an established library fits; install outdated versions recalled from memory; add abandoned or duplicate packages; mandate a single language, framework, or database the task did not name — name the concern and let project conventions or presented trade-offs decide.

## 5. Errors, Security & Edge Cases
- **Must:** Handle realistic failure paths (API/network failures, invalid responses, expired sessions, failed assets, invalid input, missing config, unexpected states). Keep user-facing errors clear and localized while keeping debug context actionable. Enforce server-side authority for security and auth checks.
- **Never:** Silently swallow errors; expose stack traces, secrets, internal server details, or tokens to users or logs; store sensitive auth tokens in `localStorage`; trust client-side flags as proof of authentication; weaken cookie security or allow open redirects.

## 6. Styling & Linting Quality
- **Must:** Inspect and follow the project's actual linter/formatter configs (e.g., Stylelint, ESLint, TypeScript strictness). Use design tokens and logical CSS properties where supported. Remove dead styles and unused imports.
- **Never:** Disable lint rules, add broad ignore patterns, or suppress type errors just to make checks pass; replace the project's established linter; leak styles across separate applications/layers.

## 7. Verification & Honesty
- **Must:** Actually execute builds, type checks, linters, relevant tests, and runtime/visual verifications. Measure performance or visual parity instead of assuming it. If a requirement is genuinely blocked or impossible, explain the real technical limitation clearly.
- **Never:** Claim tests, builds, lints, performance targets, or visual parity passed without actually running them; hide or gloss over failures; leave broken imports or temporary workarounds behind.

## 8. Documentation as Source of Truth (SSOT)
- **Must:** Inspect existing documentation and update outdated design, architecture, feature, SEO, or asset docs so they reflect the actual implemented state.
- **Never:** Append a new document while leaving contradictory old documentation untouched; document imagined or unimplemented features as if they already exist; make gratuitous edits to unrelated docs.

## 9. Autonomy & Ownership
- **Must:** Own the final integrated outcome end-to-end. Coordinate parallel workers cleanly with non-overlapping file ownership and review every delegated contribution before finalizing.
- **Never:** Stop after writing the plan; stop once a page merely renders; leave core work for a future agent; let delegated subagent tasks remain unfinished or silently unintegrated.

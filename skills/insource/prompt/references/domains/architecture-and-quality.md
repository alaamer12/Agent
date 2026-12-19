# Domain Expansion: Architecture, Reusability, Libraries & Docs

Load this module when the user's request touches architectural rules, multiple systems/packages, shared code, third-party libraries, refactoring, or documentation updates.

## 1. Inspect-First & Architectural Boundaries
- Before editing code, inspect repository governance (`AGENTS.md` or equivalent), architectural decision records, package boundaries, dependency direction, and existing conventions.
- Respect layer boundaries, BFF/API boundaries, and established seams — a working feature that violates architectural boundaries is not acceptable.
- When linking multiple systems (e.g., app vs. marketing, core vs. platform):
  - Identify genuinely shared responsibilities vs. system-specific responsibilities.
  - Establish clear ownership and unidirectional dependencies.
  - Prevent circular imports and cross-system style/store leakage.
  - If a required seam does not exist, design the clean extension and document the decision.

## 2. Pragmatic Shared Code & Maintainability
- Maximize practical reusability for genuinely repeated concerns (auth navigation, API communication, error contracts, validation schemas, formatting/display utilities, i18n helpers, shared domain rules, shared types).
- Do **not** invent premature abstractions just to increase shared file count.
- Maintain: one source of truth, explicit ownership, small focused modules, clean interfaces, consistent naming, zero giant utility dumps, and zero hidden coupling to app-specific stores.

## 3. Professional Libraries & Latest Stable Compatible Versions
- Prefer established, actively maintained libraries over custom hand-rolled implementations for complex infrastructure or UI primitives.
- **Selection order:**
  1. Check whether the capability already exists in installed dependencies.
  2. Prefer official framework / first-party components where appropriate.
  3. Select a reputable, actively maintained third-party package when first-party tools do not cover the need.
- **Version discipline:** Do not rely on remembered outdated versions or old tutorials. Verify the latest stable release, official docs, release notes, and compatibility with the current stack. If the newest release breaks compatibility, pick the newest genuinely compatible stable version and document the limitation.
- Avoid abandoned packages, duplicate libraries, and unnecessary dependencies.

## 4. Documentation as Source of Truth (SSOT)
- Treat relevant documentation updates as part of the deliverable, not an afterthought.
- Inspect existing architecture, design, feature, route, asset, SEO, and accessibility docs to find everything describing the old behavior or missing newly built features.
- Update the actual source-of-truth documents to match the **implemented reality** (replacing stale descriptions/references, recording new libraries/versions, seams, and behavior).
- Never document imagined/unimplemented functionality as existing, and never leave contradictory legacy docs untouched alongside new notes.

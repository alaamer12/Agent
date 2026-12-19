# Output Blueprint & Style Guide

## 1. Voice & Writing Style

Write like a senior staff engineer handing off a crystal-clear, high-standards specification to a capable autonomous engineer — **in the user's working language** (the language of their raw input, or the language they explicitly request; technical terms, identifiers, paths, and code stay verbatim):
- **Direct and decisive:** State requirements plainly in imperative or clear declarative sentences.
- **Zero hype or prompt clichés:** Never open with "You are an expert 10x senior engineer with 20 years of experience..." or motivational fluff.
- **Bold the non-negotiables:** Put hard constraints, misconception breakers, and red lines in **bold** so the downstream agent cannot skim past them.
- **Concrete over vague:** Replace "make it good and secure" with specific observable criteria ("validate redirect URLs against an allowlist, keep tokens out of `localStorage`, enforce server-side session checks").
- **Paired enforcement:** In major sections, state what to build AND explicitly call out what shortcuts are forbidden.
- **Clean scannability:** Use clear numbered H2 sections (`## 1. ...`), short paragraphs (1–3 sentences), and crisp bullet lists.
- **Technology-neutral phrasing:** State the concern, not a mandated stack — "typed error contracts shared across services", not "use Rust thiserror"; "a maintained auth library evaluated against the project's stack", not a single hard-coded choice. When options genuinely exist, offer them as illustrative choices with trade-offs.

---

## 2. Structural Templates by Tier

### A. Compact Template
```markdown
# <Clear Action Title>

## Objective & Scope
<2–4 sentences defining the exact deliverable, target files/refs verbatim, and what is strictly out of scope.>

## Requirements
- <Concrete behavior and expanded domain checks>
- <Edge cases and error states>

## Constraints (Musts & Never-Dos)
- **Must:** ...
- **Do not:** ...

## Execution & Verification
<Inspection step, exact testing/linting cadence, and runtime verification.>

## Definition of Done
- [ ] <Verifiable binary condition>
- [ ] <Verifiable binary condition>
```

### B. Standard Template
```markdown
# <Clear Action Title>

## 1. Main Objective & Scope Boundary
<Mission statement, verbatim references, intentional changes vs. preserved behavior, and out-of-scope fence.>

## 2. Investigation & Planning
<Inspect-first targets + planning mode (plan-then-execute vs. plan-then-approve).>

## 3. Core Functional & Technical Requirements
<Expanded domain requirements organized into logical subsections.>

## 4. Architecture, Reusability & Dependencies
<Boundaries, shared code rules, established libraries if relevant.>

## 5. Error Handling, Edge Cases & Quality
<Real failure scenarios, security/performance/responsive/linting rules as applicable.>

## 6. Execution Rules & Verification Cadence
<Anti-shortcut "Do not..." rules, skill usage if any, testing order.>

## 7. Definition of Done
- [ ] <Checklist of concrete, verifiable completion criteria>
```

### C. Flagship Template
```markdown
# <Clear Action Title — Scope & Quality Standard>

<Punchy 3–6 line opening: ownership framing, misconception breaker (e.g., real code not a mockup), primary reference verbatim, and single-sentence mission.>

## 1. Planning & Investigation (or Main Objective)
## 2–N. <Tailored Domain Sections — include ONLY sections relevant to the task:>
  - Faithful Design / Visual Parity & Preserved Logic (with explicit Intentional Changes)
  - Architecture, Package Boundaries & System Integration
  - Shared Code, Reusability & Professional Libraries (Latest Stable Compatible Versions)
  - Fully Functional — No Mockups or Placeholders
  - Error Architecture, Edge Cases & Failure Handling
  - Authentication & Token Security
  - Performance & Initial Loading
  - Responsive Behavior, Themes, i18n & RTL/LTR
  - Styling Quality & Linting
  - Accessibility (WCAG 2.2 AA) & SEO
  - Assets & Visual Resources
  - Documentation — Update the Source of Truth
  - Servers & Local Development Environment
  - Testing Strategy & Cadence
  - Skills, Autonomy & Parallel Execution Strategy
## <N+1>. Execution & Ownership Rules
<Concentrated bullet block of explicit "Do not..." anti-shortcut rules.>
## <N+2>. Scope Boundary
<What is allowed vs. strictly forbidden in this phase.>
## <N+3>. Required Working Approach
### Before Implementation
### During Implementation
### Final Review

---

# Expected Outcome — Definition of Done
<Binary checklist covering every requirement.>

## Final Deliverable
<Numbered report structure + closing priority statement.>
```

---

## 3. Illustrative Transformation Pattern (Generic Example)

**Raw messy input:**
> "new prompt: ok i want enterprise auth for our app, dont replace our better-auth setup, add mfa + google oauth + role permissions, make sure tokens are super secure and handle edge cases, plan first then build all of it, run tests only at the end, update @docs/auth too"

**How the compiler transforms it (key moves):**
1. **Tier & Archetype:** `Flagship` · Greenfield Enterprise Capability on Existing Foundation · `Plan-Then-Execute` + `End-Loaded Testing`.
2. **Preserved Verbatim:** `Better Auth` foundation, MFA, Google OAuth, role permissions, `@docs/auth`, end-loaded tests, plan-first-then-execute.
3. **Implicit Domain Expansion (from `auth-and-security.md` + `backend-and-data.md`):**
   - Expands "mfa" → TOTP enrollment/verification, single-use recovery codes, step-up checks, safe disable/re-enroll flow.
   - Expands "google oauth" → account linking rules, verified-email handling, callback/state validation, open-redirect prevention.
   - Expands "role permissions" → server-side RBAC enforcement, resource-level checks, zero reliance on client flags.
   - Expands "tokens super secure" → HttpOnly/Secure/SameSite cookies, no `localStorage` tokens, session rotation/revocation, CSRF, rate limiting, audit logging without logging secrets.
   - Expands "edge cases" → expired sessions mid-request, reused recovery/reset codes, revoked OAuth tokens, locked accounts, network failures.
4. **Anti-Shortcut Guardrails:** Do not replace Better Auth; do not ship mock MFA or client-only route guards; do not run the full test suite after every small edit; do not leave `@docs/auth` describing pre-MFA behavior.
5. **Output:** Clean, paste-ready English Markdown prompt with binary Definition of Done.

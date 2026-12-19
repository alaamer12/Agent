# Proportional Scaling & Clarification Protocol

## 1. Rigor Tiers (Proportional Sizing)

Choose the tier that matches the real scope and risk of the user's task. Do not over-engineer small tasks or under-specify high-stakes builds.

| Tier | Typical Tasks | Target Structure | What to Include |
| :--- | :--- | :--- | :--- |
| **Compact** | Single bug fix, small component tweak, isolated utility/script, targeted config edit, quick review | 4–6 short sections (~25–60 lines) | Objective & Scope Fence, Required Behavior (with edge cases), Musts vs. Never-Dos, Execution & Verification, Short DoD |
| **Standard** | Multi-file feature, API + UI integration, focused refactor, auth flow update, targeted migration | 6–10 focused sections (~70–160 lines) | Mission & Scope, Inspect-First/Planning Rule, Core Requirements (domain-expanded), Architecture & Error Handling, Constraints/Never-Dos, Execution Order & Testing Cadence, Binary DoD |
| **Flagship** | Full benchmark page / real PoC, pixel-perfect migration, greenfield production system (e.g., Enterprise Auth), multi-system integration, multi-skill autonomous delivery | 10–16 structured sections (~180–350+ lines) | Full Ownership Mission & Misconception Breaker, Planning & Investigation, Deep Domain Requirements, Libraries & Latest Versions, Architecture & Shared Seams, Error/Edge Cases, Quality/Security/Performance/A11y/SEO (as relevant), Documentation SSOT, Skills & Parallel Delegation, Execution & Ownership Rules, Strict Scope Boundary, Checklist DoD, Final Deliverable Report |

### Tier Selection Signals
- **Upgrade toward Flagship when:** The user mentions "production quality", "enterprise", "pixel-perfect", "full ownership", "PoC benchmark", multiple systems/packages, multiple slash-command skills, server control, documentation updates, or strict multi-surface quality (mobile/desktop, RTL/LTR, auth, performance).
- **Stay Compact when:** The user specifies one narrow file, one small function, one isolated UI tweak, or explicitly asks for a short/quick prompt.
- **Explicit Override:** If the user specifies a tier (`compact`, `standard`, `flagship`, `short`, `detailed`), always honor it.

---

## 2. Clarification Gate (When to Ask vs. When to Compile)

Ask clarifying questions **only** when a missing answer would materially change the architecture, scope, or execution mode of the generated prompt.

### Ask Questions When:
1. **Execution mode is genuinely ambiguous on a risky/large task:** Unclear whether the downstream agent should *only produce a plan and stop for approval*, or *plan first and then execute autonomously to completion*.
2. **Source of truth is missing for a fidelity task:** User says "make it match the design" or "migrate it pixel-perfect" without naming or linking any reference file, screenshot, or URL.
3. **Scope boundary could cause unwanted collateral edits:** User asks to "fix auth across the app" or "redesign the workspace" and it is unclear whether adjacent pages/services should be modified or strictly left untouched.
4. **Conflicting constraints exist:** E.g., "zero new dependencies" alongside "add rich interactive charts and PDF export" without naming an existing library.
5. **High-level umbrella request with divergent paths:** E.g., "build an enterprise auth system" without indicating whether it is greenfield vs. integrating an existing provider/library, or web-only vs. web + mobile/API.

### Do NOT Ask Questions About:
- Typos, broken grammar, or informal phrasing whose meaning is obvious.
- Standard production hygiene implied by the prompt (edge cases, error states, input validation, loading states, responsive layout, security basics, linting, inspecting existing project conventions).
- Project internals the downstream coding agent can inspect directly (e.g., exact folder paths, current framework version, existing lint config) — instead, instruct the agent to inspect them before editing.

### How to Ask Clarifying Questions
Keep it crisp and frictionless:
- Ask **at most 2 to 5** numbered questions.
- Bold the decision topic in each question.
- Provide a smart **recommended default** in brackets so the user can reply with quick overrides or simply say `"use defaults"`.
- Do **not** generate a half-baked prompt in the same message — wait for the user's reply, then compile the final prompt cleanly.

**Example format:**
> Before I compile the prompt, please clarify 3 quick points (or say **"use defaults"**):
> 1. **Execution mode:** Should the agent stop after presenting the plan for your approval, or plan first and then execute autonomously to completion? *(Default: plan first, then execute autonomously)*
> 2. **Auth foundation:** Are we building on an existing auth library/provider (e.g., Better Auth, Auth.js, Cognito) or designing a greenfield service? *(Default: inspect and integrate with the project's existing auth stack; if none exists, evaluate and propose the best maintained library)*
> 3. **Scope boundary:** Should this cover backend + database only, or also frontend login/MFA screens? *(Default: full end-to-end backend + frontend)*

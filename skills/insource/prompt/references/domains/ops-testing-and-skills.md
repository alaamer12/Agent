# Domain Expansion: Skills, Delegation, Servers & Verification

Load this module when the user references slash-command skills, wants parallel/subagent execution, grants dev-server control, specifies testing cadence, or requests a flagship deliverable report.

## 1. Skill Orchestration
- Preserve every skill/slash command named by the user verbatim (e.g., `/plan`, `/dont-stop`, `/dbug`, `[architecture](slashCommand;architecture)`, `[dtb](slashCommand;dtb)`).
- Assign each named skill an **explicit role and cadence**:
  - *Phase-specific skills* (e.g., planning at kickoff, visual parity during design iteration, SEO/asset checks during their phases).
  - *Continuous skills* (applied throughout investigation, architecture, implementation, edge cases, and final review — not treated as a one-off checkbox).
  - *Reserved / out-of-scope skills* (explicitly state when a skill is reserved for a later phase and must **not** be invoked now).
- For flagship tasks, optionally instruct the agent to inspect its available skill collection for additional genuinely useful skills — without invoking skills mechanically or fabricating skill names.

## 2. Parallel Execution & Delegation (When Appropriate)
- Encourage parallelizing independent, read-heavy, or isolated work using lightweight/lower-cost workers where supported (e.g., auditing docs, inspecting components, checking responsive/RTL/SEO/a11y details, processing assets, running isolated checks).
- Enforce strict coordination rules:
  - The main agent remains the **central brain and technical owner**.
  - Give each worker an isolated scope, concrete context, expected deliverable, and verification criteria.
  - Prevent overlapping file ownership and conflicting edits to shared architecture.
  - Never delegate critical architectural decisions without central review, and never leave worker outputs unreviewed or unintegrated.

## 3. Servers & Local Development Environment
When the user grants server/environment control:
- Explicitly permit starting, stopping, restarting dev servers, inspecting logs/runtime errors, and verifying live cross-app integration.
- Mandate verifying **actual HTTP responses and runtime behavior** (a running process is not proof of a working app).
- Protect unrelated processes and local data; require explicit user approval before any destructive, irreversible, or production-infrastructure action.

## 4. Testing & Verification Cadence
- Match the user's requested cadence explicitly:
  - **End-loaded testing** (if requested): Complete full implementation, shared code, error handling, styling, docs, and self-review first; then run linters, type checks, builds, and relevant test suites at the end rather than running full suites after every minor edit.
  - **Standard verification:** Run targeted checks alongside end-to-end verification before claiming completion.
- **Failure protocol:** When any check fails, diagnose the real root cause, fix it properly, and rerun affected checks. Never ignore, mask, or skip failures; explicitly report anything that could not be verified and why.

## 5. Final Deliverable Report (For Flagship Prompts)
When full visibility and handoff matter, require a concise structured closing report covering only the applicable items:
1. Summary of what was implemented.
2. Existing components, services, and libraries reused.
3. New libraries/dependencies added, selection rationale, and exact versions.
4. Assets processed or fallbacks/prompts prepared (if applicable).
5. Verification & measurement results (visual parity, performance, SEO, accessibility, linters, type checks, builds, tests, runtime workflows).
6. Documentation updated (including stale docs replaced).
7. Delegated worker contributions & integration status (if used).
8. Remaining limitations, edge constraints, or follow-up items (if any).

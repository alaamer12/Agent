# Task Archetypes & Execution Mode Controls

Identify the primary archetype from the user's raw prompt and inject its defining contract into the opening section of the compiled prompt.

---

## 1. Task Archetypes

### A. Production PoC / Reference Benchmark
- **Core framing:** Clarify immediately that "PoC" does **not** mean a throwaway mockup, clickable prototype, or fake-data demo. It is a real, working, production-quality vertical slice (often a single page or core flow) built with real architecture, services, data, and libraries.
- **Signature elements:** Strict single-surface scope boundary; serves as the quality benchmark for future rollout; real states (loading/empty/error/success); zero fake functionality; explicit deferral of remaining pages/modules.

### B. Pixel-Perfect Migration / Faithful Port
- **Core framing:** The reference file/design is the binding visual and behavioral source of truth. Ban "similar designs", "simplified recreations", "modernizations", or "creative reinterpretations".
- **Signature elements:** Explicit list of visual dimensions to match; preserve original business logic untouched *except* for an enumerated list of intentional changes; respect the target application's real architecture and package boundaries (never break architecture to chase pixels).

### C. Greenfield Production System / Enterprise Feature
- **Core framing:** Build a complete, hardened, maintainable capability end-to-end (e.g., Enterprise Authentication, Billing & Subscriptions, Multi-Tenant RBAC, Real-Time Notifications).
- **Signature elements:** Deep domain expansion of implied production requirements; clean architectural seams; security/resilience/observability baked in from day one; established maintained libraries over hand-rolled primitives; real error contracts and edge-case coverage.

### D. Scoped MVP / First Usable Release
- **Core framing:** Narrow scope ruthlessly, never quality inside the chosen scope. Distinguish clearly between *in-scope core workflows* (must work cleanly end-to-end with real persistence and validation) and *explicitly deferred features* (do not partially stub or add dead buttons for them).
- **Signature elements:** In-Scope vs. Explicitly Out-of-Scope table; clean extension points; zero dead UI controls.

### E. Architectural Refactor / System Unification
- **Core framing:** Improve structure, boundaries, or shared abstractions while preserving existing observable behavior unless explicitly told otherwise.
- **Signature elements:** Inspect current callers and contracts first; clear dependency direction and ownership; avoid breaking public APIs/routes; remove dead/duplicate code rather than leaving parallel legacy paths; verify zero behavioral regressions.

### F. Bug Investigation & Root-Cause Fix
- **Core framing:** Diagnose and eliminate the actual root cause — never apply superficial workarounds, silent try/catch swallows, or symptom masks.
- **Signature elements:** Reproduce reliably first; inspect logs, state, and library source/docs; trace why the invariant broke; implement minimal clean fix; add regression verification covering the failing case and adjacent edge cases.

### G. Audit / Architecture Review / Plan-Only
- **Core framing:** Explicitly enforce a **read-only / no-edits** or **plan-first approval gate**.
- **Signature elements:** Evidence-backed findings with file paths and concrete impacts; prioritized remediation plan; explicit ban on modifying source files until approved.

### H. Autonomous End-to-End Completion
- **Core framing:** Full ownership from investigation through implementation, troubleshooting, documentation, and verification without stopping prematurely after planning or a partial pass.
- **Signature elements:** Continue through errors by investigating and resolving blockers; only stop for genuinely impossible constraints or destructive external/production actions requiring explicit human approval.

---

## 2. Execution & Pipeline Controls

Translate user process cues into explicit, unambiguous workflow rules:

| User Cue | Compiled Execution Rule |
| :--- | :--- |
| "Plan first, then execute" / "start in plan mode" | **Plan-Then-Execute:** Begin with full investigation and a complete written implementation plan (dependencies, parallel tasks, deliverables, verification criteria), then proceed directly into execution — do **not** stop after producing the plan. |
| "Make a plan first and wait for me" / "don't code yet" | **Plan-Then-Approve Gate:** Investigate thoroughly and deliver the complete plan, then **stop and wait for explicit approval** before modifying any files. |
| "Don't stop" / "finish it all" / "today" | **Full-Ownership Autonomy:** Do not stop after planning, after the first rendering pass, or upon hitting an unexpected error. Diagnose, fix, and continue until every Definition of Done item is verified. |
| "Run tests only at the end" | **End-Loaded Testing Sequence:** Provide an explicit numbered sequence (Inspect → Plan → Implement complete feature & shared code → Handle errors/edge cases → Finish styling/docs → Review → Lint → Run relevant test suites at the end). Explicitly forbid running full test suites repeatedly after every minor edit; if end tests fail, fix root causes and rerun affected checks. |
| "Take control of the servers" | **Local Environment Authority:** Grant permission to start, stop, restart, and inspect local dev servers and runtime logs; mandate verifying real HTTP/app behavior (not just process liveness); require explicit approval before any destructive or production operation. |
| "Only touch X, not Y" | **Hard Scope Fence:** Dedicate a **Scope Boundary** section enumerating what is allowed (including genuinely necessary shared/supporting edits) vs. what is strictly forbidden in this phase. |

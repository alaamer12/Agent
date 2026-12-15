# 04 - Modern Design Principles & 2025-2026 Calibrations for AI Coding Agents

Clean Architecture's principles become dramatically stronger - and far less prone to AI over-engineering slop - when calibrated with seven battle-tested modern software design principles:

---

## 1. Deep Modules vs. Shallow Over-Decomposition (The 2024-2025 Uncle Bob vs. Ousterhout Debate)

Between Sept 2024 and Feb 2025, Robert C. Martin and John Ousterhout (*A Philosophy of Software Design*) debated decomposition publicly (`github.com/johnousterhout/aposd-vs-clean-code`) and reached vital clarity:
- **Both agreed:** Over-decomposition is real, and Clean Code's "One Thing" rule lacks guardrails against shattering cohesive logic into dozens of entangled 4-line helper methods/files.
- **2026 AI Agent Confirmation (`arXiv:2604.07502`):** Every extra shallow file read burns an AI agent tool call and triggers "Lost in the Middle" attention degradation.
- **Calibrated Rule:**
  1. **Build Deep Modules:** Expose a simple, narrow interface that hides rich, cohesive internal implementation (high functionality / small interface).
  2. **Pull Complexity Downwards:** Absorb messy edge cases inside the module/adapter instead of forcing every caller to configure 10 options.
  3. **Define Errors Out of Existence:** Design APIs so invalid edge cases are structurally impossible or handled cleanly rather than exploding with fragile exception matrices.
  4. **Split on Real Boundaries** (actors, testability, deployment, volatility, or a verifiability-driven size cap - e.g. one project's ~70-line rule; the exact number is project-configurable) - NEVER arbitrarily split a coherent 35-line domain function into seven 5-line entangled helpers!

---

## 2. Sandi Metz's "The Wrong Abstraction" & WET / AHA vs. Premature DRY

> **Prefer duplication over the wrong abstraction.**

AI coding agents blindly apply DRY on the 2nd sighting of similar code - then when a 3rd slightly different requirement arrives, they bolt boolean flags (`isVip: boolean, skipTax: boolean, legacyMode: boolean`) onto the shared function (**Sunk Cost Fallacy**).
- **WET (Write Everything Twice) / Rule of Three & AHA (Avoid Hasty Abstractions):** Wait for 3 real instances *for the same Actor* with a clear axis of variation before extracting a shared abstraction.
- **Recovery Move:** If you encounter a flag-ridden shared function (`no-boolean-flag-wrong-abstraction`), **inline the code back into each caller**, delete the dead branches per caller, and only re-extract what is genuinely identical!

---

## 3. Type-Driven Principles for AI Agents: Parse Don't Validate & Make Illegal States Unrepresentable

Two complementary principles that eliminate entire classes of LLM bugs at compile time:

1. **Parse, Don't Validate (Alexis King):**
   - *Validate (Weak):* `if (!isValidEmail(s)) throw ...` -> returns `void`/`bool`, throwing away the proof so downstream functions keep defensively re-checking `string`.
   - *Parse (Strong):* `parseEmail(raw: string): Result<Email, ValidationError>` -> returns a **proof-carrying opaque/branded type (`Email`, `Money`, `NonEmptyList`)** at the inbound boundary! Every downstream Core function trusts the type with zero redundant checks.
2. **Make Illegal States Unrepresentable (Yaron Minsky):**
   - Replace nullable boolean bags (`{ isPaid: boolean, paidAt?: Date, failedReason?: string }`) with **Discriminated Unions / Sum Types** (every language has an idiom - TS union types, Rust `enum` with payloads, Kotlin `sealed class`, Swift `enum` with associated values, Python `@dataclass` hierarchies or `typing.Union`, Java/C# `sealed` records/interfaces, Go struct+kind tag):
     `type Payment = { kind: "Pending" } | { kind: "Paid"; paidAt: Instant } | { kind: "Failed"; reason: string }`.
   - Replace 5+ raw primitive arguments `(userId: string, orderId: string, email: string, currency: string, status: string)` with typed Value Objects (`no-validate-without-parse-primitive-obsession`).

---

## 4. Command-Query Separation (CQS) & Law of Demeter (Tell, Don't Ask)

- **CQS (Bertrand Meyer):** Every function MUST be EITHER a **Command** (mutates state, returns void/Result) OR a **Query** (returns data, 100% side-effect free) - NEVER silently both (`no-cqs-query-side-effect`). Prevents AI agents from hiding state mutations inside `get*()` or `calculate*()` helpers!
- **Law of Demeter (Principle of Least Knowledge) & Tell, Don't Ask:** Talk only to immediate collaborators; never reach through an object graph via 4+ chained hops (`order.getCustomer().getAccount().getBilling().getZip()` - `no-law-of-demeter-trainwreck`). Ask the owning entity directly (`order.billingPostalCode()`).

---

## 5. Dan North's CUPID Properties & Quality-as-a-Profile (2026)

Use **CUPID** alongside SOLID as a holistic design smell-check for human + AI readability:
- **C**omposable (plays cleanly with small interfaces) | **U**nix philosophy (does one job cleanly) | **P**redictable (no hidden CQS side effects!) | **I**diomatic (matches the language's natural grain, not Java-in-Python!) | **D**omain-based (Screaming Architecture vocabulary).
- **Quality Is a Profile, Not a Single Score (Aug 2026 Agentic Engineering Report):** Never mistake a single vanity metric (like 95% line coverage or low cyclomatic complexity) for healthy architecture - watch **real outcomes**: rework rate, churn, escaped defects, and structural drift!

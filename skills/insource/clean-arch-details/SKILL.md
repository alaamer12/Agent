---
name: clean-arch-details
description: Enforces Uncle Bob's Part VI Details isolation (Ch. 30 Database Is a Detail, Ch. 31 Web Is a Detail, Ch. 32 Frameworks Date Don't Marry), Ch. 26 Main / Pure DI, and James Grenning's Ch. 29 Clean Embedded Architecture (HAL/PAL/OSAL, DRY Conditionals) unified with 2026 Agentic Detail Governance: Asymmetric AI Language Competence calibration, NASA Power of 10 & TigerStyle Bounded Safety Constraints (no unbounded recursion, bounded loops/resources, checked errors, static allocation/sanitizers for C/C++, zero warning suppressions), Michael Feathers' Seams, XP Throwaway Architectural Spikes, and Anti-Slopsquatting / LLM SDK isolation across TypeScript, Python, Go, Rust, C#, Java, and C/C++. Use when integrating databases/ORMs (Postgres, PocketBase, Cassandra), web/UI frameworks, LLM/vendor SDKs, DI/Main composition roots, embedded/C/C++ systems, running architectural spikes, or enforcing NASA/TigerStyle safety constraints on AI-generated code. Do not use for CSS styling or hardware PCB layout.
metadata:
  suite: clean-architecture-agentic
  part: "4 of 6"
  version: "2.0.0"
  contract_schema: "arch-contract.v1"
---

# Clean Architecture Details (V2): Policy, Seams, Spikes & Bounded Safety Constraints

Turn volatile details (databases, web frameworks, LLM SDKs, clouds, languages, hardware) from **accidental One-Way Door lock-ins** into **empirically proven, resource-bounded Two-Way Door plugins**.

**The 2026 Paradox of Details (Why V2 Goes Beyond "Policy vs. Details"):** Because AI coding agents write the code, engineers are no longer trapped by *"I only know Postgres/Python"* - agents can integrate PocketBase, Cassandra, Go, Rust, or C++ in hours. **Details became easier to swap, yet MORE dangerous.** LLMs exhibit sharp **asymmetric competence**: high fluency in garbage-collected, high-density languages (Python, JS/TS), but high failure rates in C/C++, embedded systems, and niche/new libraries (memory leaks, buffer overflows, unbounded recursion/OOM, and 5-21% hallucinated package names / Slopsquatting). Therefore, modern Clean Architecture requires **Four Pillars**:

1. **Policy (Circle 1/2):** Pure business rules, completely ignorant of storage, web, vendor, or silicon details.
2. **Seams (Michael Feathers + Ch. 17/29/30-32):** Explicit substitution points (Domain Ports, HAL/PAL/OSAL, Link/Object Seams) isolating every volatile detail into ONE outer adapter.
3. **Spikes (XP Architectural Spikes):** Time-boxed, **throwaway** empirical experiments run *before* committing to an unfamiliar detail (PocketBase, Cassandra, C++ lib, new LLM SDK) to test real physics, real package APIs (anti-hallucination), and the AI agent's actual competence in that stack.
4. **Bounded Safety Constraints (Ch. 3 Negative Discipline + NASA Power of 10 + TigerStyle):** Deliberately **remove dangerous degrees of freedom** from the AI agent (no unbounded recursion, no unbounded loops/retries, no silent error swallowing, no dynamic `eval`/unbounded heap churn in hot paths, capped function length, zero compiler warning suppressions) so code is mechanically verifiable, not merely "compiling."

## Step 0: Triage & Fast-Path Gate

| Task Type | Path | Required Gates |
| :--- | :--- | :--- |
| Small edit inside **1 existing outer adapter** with 0 new vendor imports in Core and 0 new loops/recursion | **Fast-Path** | Edit -> run `details_harness.py check --changed-only`. |
| Evaluating an unfamiliar/niche DB, library, language, or runtime (e.g. PocketBase, Cassandra, C++ lib) | **Spike-First Path** | Run a time-boxed throwaway Spike (`spikes/`) using `assets/architectural-spike-brief.template.md` -> capture findings -> **DELETE Spike** -> implement cleanly behind a Seam! |
| Integrating any DB/ORM, web framework, LLM/vendor SDK, DI/`Main`, embedded HAL, or high-risk C/C++ module | **Full 4-Pillar Details Loop** | Follow Steps 1 through 5 below. |

## Core Architecture: Uncle Bob's 5 Detail Laws + 2-Tier Safety Constraints

1. **Database Is a Detail; Data Model Is Architecture (Ch. 30):** Keep domain data structures in Circle 1; quarantine SQL, ORMs (Prisma, Drizzle, SQLAlchemy, EF), PocketBase/Cassandra clients, and query performance optimizations inside `adapters/db/`.
2. **Web & UI Are Details on an Endless Pendulum (Ch. 31):** Let UI frameworks own the **chatty GUI dance** natively; draw the device-independent boundary at the **Use Case Input/Output struct** so the same Core serves Web (RSC/Server Actions/Islands), Mobile, CLI, Webhooks, and AI Agent MCP servers.
3. **Frameworks & Vendor SDKs - Date, Don't Marry (Ch. 32):** Say NO to framework inheritance/decorators in Core (use outer Proxies); quarantine every LLM/AI SDK (`openai`, `anthropic`, `langchain`, `crewai`, `@google/genai`) inside ONE `adapters/llm/` seam; require an explicit **Deliberate Marriage ADR** (`assets/deliberate-marriage-adr.template.md`) for any intentional marriage; **verify every AI-suggested package name against real registries before installing** (Anti-Slopsquatting).
4. **Main Is the Ultimate Detail - Pure DI & Multiple Main Plugins (Ch. 26):** Instantiate concrete clients (`new PrismaClient()`, `new Stripe()`, `new OpenAI()`) and read env vars ONCE in `Main`; inject via Pure DI (no `@Injectable`/`container.resolve()` in Core); swap `MainProd`/`MainDev`/`MainTest` instead of scattering `process.env` conditionals.
5. **Stop Writing Firmware - HAL, PAL, OSAL & DRY Conditionals (Ch. 29):** Tailor HALs to **software's vocabulary** (`Indicate_LowBattery()`, NOT `Led_TurnOn(5)`), isolate silicon/compiler extensions in PAL, isolate OS/RTOS in OSAL, and replace repeated `#ifdef` / `if (env.CLOUD === ...)` with link/composition-time polymorphism.
6. **Two-Tier Bounded Safety Constraints (NASA Power of 10 + TigerStyle for AI Agents):**
   - **Tier A (Universal - ALL Languages):** No unbounded recursion (use bounded iterative stack or explicit `max_depth` ceiling); explicit upper bound on every loop, queue, pagination crawl, and retry; check every error/return value (zero `except: pass` / empty `catch {}`); zero `eval`/`exec`/`@ts-ignore` suppressions; compact verifiable functions (`<= 70` lines in Core/Systems) with explicit precondition/postcondition assertions.
   - **Tier B (Strict Systems / Unmanaged Memory - C, C++, Zig, Unsafe Rust, Embedded):** Everything in Tier A PLUS zero dynamic allocation (`malloc`/`calloc`/`new`) inside hot loops or post-init paths; fixed-width types (`uint32_t`, `int64_t`) on wire/file boundaries; `-Wall -Wextra -Werror` + `ASan`/`UBSan`/`Valgrind` clean in CI.

## Deterministic Decision Tree (Spike -> Seam -> Constraint Tier)

```text
Step A - Do You Need a Throwaway Spike First?
  Is the Detail unfamiliar, niche (e.g. PocketBase, Cassandra, new LLM SDK), OR in a low-AI-fluency stack (C/C++/Embedded)?
    |-- YES --> [RUN THROWAWAY ARCHITECTURAL SPIKE] (time-boxed in `spikes/`, NEVER imported by prod!)
    |           Verify: (1) package exists & real API matches docs (kill Slopsquatting),
    |                   (2) real memory/latency/concurrency behavior under load,
    |                   (3) AI agent can satisfy Tier A/B safety constraints in this stack.
    |           Then DELETE spike code and build the production adapter cleanly behind a Seam.
    |-- NO  --> Proceed directly to Step B (or use a Tracer Bullet if proving permanent end-to-end wiring).

Step B - Select Constraint Tier & Quarantine Seam:
  Language/Stack risk level?
    |-- Python / TS / Go / C# / Java / Safe Rust --> Enforce **Tier A** (Universal Bounded Safety) + Date behind 1 Adapter Seam.
    |-- C / C++ / Zig / Unsafe Rust / Embedded   --> Enforce **Tier B** (Full NASA Power of 10 + TigerStyle + ASan/UBSan)
                                                     + Software-Vocabulary HAL / PAL / OSAL.
```

## Closed-Loop Execution Workflow (Full 4-Pillar Details Loop)

### Step 1: Map Details, Lock-In & Systems Risk Profile (Feedforward)

```bash
python scripts/details_harness.py map --root .
python scripts/details_harness.py marriage-audit --root .
```

Inspect vendor blast radius, lingering `spikes/` folders, C/C++ Tier-B files, `Main` roots, and env/`#ifdef` sprawl.

### Step 2: 5-Line Details, Seam & Constraint Plan Gate (Mandatory Before Editing)

1. **Detail & AI-Competence Tier:** Stack/vendor + Tier A (Universal) or Tier B (Strict Systems/C/C++).
2. **Spike Needed?:** Yes (time-boxed throwaway question & delete plan) OR No (proven detail).
3. **Seam & Date-vs-Marry:** Exact Circle 2 Port or HAL/OSAL in software vocabulary (or explicit Deliberate Marriage ADR).
4. **Composition (`Main`) & Supply-Chain Check:** Single `Main` wiring point + confirmation every external package name is registry-verified (zero hallucinated packages).
5. **Bounded-Resource Guarantees:** Explicit bounds on recursion depth, loops/retries, buffers/memory, and error paths.

### Step 3: Implement Behind Seams Under Bounded Constraints

- Quarantine every vendor SDK, ORM schema, and framework proxy to ONE outer adapter folder.
- Apply Tier A (and Tier B for C/C++/Embedded) bounds mechanically as you write - never ship unbounded `while True`, unbounded recursion, or silent `catch {}`.
- Delete throwaway Spike code once lessons are captured; production MUST NEVER import `spikes/`.

### Step 4: Verify With Dual Sensors (16 Computational Rules + Inferential Rubric)

```bash
# 1. Run all 16 deterministic Detail-Isolation, Power-of-10 Safety & Spike-Hygiene checks:
python scripts/details_harness.py check --root . --changed-only

# 2. Confirm zero accidental framework/vendor marriages remain:
python scripts/details_harness.py marriage-audit --root .
```

For brownfield repos, use `--write-baseline .details-baseline.json` and `--baseline .details-baseline.json`. Finish with the **7-Point Inferential Review** (`references/06-details-harness-marriage-audit-and-migration.md`).

### Step 5: Steer (Lock Seams & Constraints Into Hooks)

Register intentional marriages in `details-contract.json` (`deliberate_marriages`) and wire `assets/hooks/claude-posttooluse-details-hook.json` or `assets/hooks/pre-commit-details-check.sh`.

## Anti-Rationalization Table (Hard Stops)

| Tempting Agent Rationalization | Why It Is False | Required Action |
| :--- | :--- | :--- |
| "Recursion is cleaner and shorter for traversing this tree/JSON/AST." | Unbounded recursion prevents static stack/memory bounding and causes OOM/stack-overflow DoS (NASA Rule 1; `CVE-2026-52130`). | Use an explicit iterative stack with `MAX_DEPTH`, or enforce a mandatory explicit `max_depth` ceiling guard. |
| "AI can write C++ / Cassandra / PocketBase just as easily as Python/Postgres now!" | Asymmetric AI competence: LLMs hit high memory-leak/overflow rates in C/C++ and hallucinate niche library APIs (5-21% Slopsquatting risk). | Run a throwaway Spike to verify real APIs & physics, quarantine behind a Seam, and enforce Tier A/B safety constraints. |
| "The throwaway Spike already works - let's just import it from `src/` to save time!" | Spikes skip safety bounds, error handling, and clean seams; promoting raw Spike code breeds permanent firmware debt. | Keep `spikes/` strictly unimported (`no-spike-code-imported-by-production`), delete Spike, and write clean production code behind a Seam. |
| "Adding `@ts-ignore` / `# noqa` / `except Exception: pass` clears this annoying warning." | Silences real type/memory/error hazards (NASA Rules 7 & 10; TigerStyle). | Fix the root cause cleanly; handle every error path explicitly. |
| "We'll never swap Postgres/OpenAI, so importing the SDK in 6 services is fine." | Real churn is ORM migrations, API shutdowns (e.g. OpenAI Assistants 2026), and slow DB-coupled tests (Ch. 30 & 32). | Quarantine each vendor inside ONE adapter folder behind a domain Port, or file an explicit Deliberate Marriage ADR. |
| "I'll instantiate `new Stripe(process.env.KEY)` or `#ifdef BOARD_V2` right where needed." | Scatters composition & target conditionals (Ch. 26 & 29), breaking multiple `Main` plugins and off-target testing. | Read env & wire concrete clients ONCE in `Main`; put target variants behind HAL/PAL/Port. |

## Reference Map (Load Selectively On Demand)

- **Ch. 30 Database Is a Detail (Data Model vs. DB, Polyglot DB Freedom: Postgres/PocketBase/Cassandra, Performance Isolation):** `references/01-database-is-a-detail-and-data-model.md`
- **Ch. 31 Web Is a Detail (Endless Pendulum through 2026 RSC/Islands/Local-First/MCP, Chatty GUI Nuance):** `references/02-web-is-a-detail-and-endless-pendulum.md`
- **Ch. 32 Frameworks Date Don't Marry, 2026 LLM SDK Lock-In, Deliberate Marriage ADRs & Anti-Slopsquatting:** `references/03-frameworks-date-dont-marry-and-ai-sdks.md`
- **Ch. 26 Main / Pure DI / Multiple Main Plugins & Ch. 29 Grenning Clean Embedded (HAL/PAL/OSAL, App-titude, DRY Conditionals):** `references/04-main-component-pure-di-and-embedded-hal.md`
- **Asymmetric AI Language Competence, Negative Constraints (NASA Power of 10 + TigerStyle), Michael Feathers' Seams & XP Spikes vs. Tracer Bullets:** `references/05-bounded-safety-constraints-seams-and-spikes.md`
- **2x2 Control Matrix, `details_harness.py` V2 (`map`/`marriage-audit`/`check` 16 Rules), Failure-Mode Table, Brownfield Strangler & 7-Point Rubric:** `references/06-details-harness-marriage-audit-and-migration.md`

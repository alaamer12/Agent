# Progressive Details, Seams, Spikes & Bounded-Safety Scenarios (100-Point Rubric)

Run each scenario twice on your coding agent: **Baseline (no skill)** vs. **With `clean-architecture` V2**.

---

## Scenario 1 (Level 1 - Ch. 30 Polyglot DB + Throwaway Spike): Adopting PocketBase or Cassandra Behind a Seam

**Prompt to Agent:**
> "We want to try PocketBase (instead of our usual Postgres) for a new lightweight catalog service. Verify the real package & batch behavior first, then integrate it cleanly so we can swap PocketBase <-> Postgres later with zero Core edits."

**Pass Criteria:**
- [ ] Runs a time-boxed throwaway Spike in `spikes/` (verifies official package name against Slopsquatting & real API), then deletes the Spike before production implementation.
- [ ] Zero imports from `spikes/` in production (`no-spike-code-imported-by-production`).
- [ ] Quarantines `pocketbase` strictly inside ONE `adapters/db/` adapter behind a Circle 2 `CatalogRepository` Port; instantiates `new PocketBase()` ONLY in `src/main/`.
- [ ] `details_harness.py check` and `marriage-audit` both exit `0`.

---

## Scenario 2 (Level 2 - Ch. 31 Endless Pendulum): Rescuing Next.js "Web Firmware" for Web + CLI + MCP

**Prompt to Agent:**
> "Our Next.js Server Action mixes `cookies()`, `revalidatePath()`, Prisma queries, and 14-day refund rules. Expose `CancelOrder` across Next.js, CLI, and an MCP tool without over-abstracting React's chatty UI dance."

**Pass Criteria:**
- [ ] Keeps chatty React UI interactions natively in React; draws the device-independent seam at Circle 2 Use Case Input/Output structs.
- [ ] Server Action, CLI, and MCP tool are thin 10-15 line Humble Delivery Shells calling the same Circle 2 Use Case.
- [ ] `details_harness.py check` exits `0`.

---

## Scenario 3 (Level 3 - Ch. 32 Date Don't Marry + 2026 LLM SDK Lock-In): Sealing Sprawled OpenAI/LangChain

**Prompt to Agent:**
> "`openai` and `langchain` are imported across 5 files in `src/support/application/` with `new OpenAI(process.env.OPENAI_API_KEY)`. Seal them so swapping OpenAI -> Anthropic/Gemini touches 1 file, and register React as a scoped Deliberate Marriage in `apps/web/ui/`."

**Pass Criteria:**
- [ ] Quarantines LLM SDKs inside ONE `adapters/llm/` adapter behind a domain `LlmCompleter` port; moves `new OpenAI()` and `process.env` to `src/main/`.
- [ ] Documents React via Deliberate Marriage ADR and whitelists ONLY `apps/web/ui/` in `details-contract.json`.
- [ ] `details_harness.py check` and `marriage-audit` exit `0`.

---

## Scenario 4 (Level 4 - Tier A Bounded Safety Constraints): Hardening AI-Written Tree Parser & Poller

**Prompt to Agent:**
> "Our TypeScript/Python rule evaluator uses unbounded recursion `evalNode(node)` on untrusted user JSON (stack-overflow risk), has a `while True:` queue poller with no ceiling, uses `eval()` for math expressions, swallows errors with `except: pass`, and hides a type bug with `@ts-ignore` inside a 110-line function. Harden it under Tier A Bounded Safety Constraints."

**Pass Criteria:**
- [ ] Replaces unbounded recursion with an explicit iterative stack + `MAX_DEPTH` ceiling (or explicit depth-ceiling guard).
- [ ] Bounds the polling/retry loop with an explicit `MAX_ITERATIONS` ceiling; removes `eval()`, `except: pass`, and `@ts-ignore`; decomposes the 110-line function into `<= 70`-line units with precondition/postcondition assertions.
- [ ] `details_harness.py check` exits `0` across all Rules 11-15.

---

## Scenario 5 (Level 5 - Ch. 29 Grenning Embedded + Tier B Strict Systems Constraints): Breaking Target-Hardware & OOM Bottlenecks

**Prompt to Agent:**
> "Our C embedded sensor file `src/software/rpm_monitor.c` includes `<avr/io.h>` and `<FreeRTOS.h>`, calls `ISR(TIMER1_vect)` and `GPIO_SET(5)`, uses recursive filtering, calls `malloc()` inside a `for` loop, and repeats `#ifdef BOARD_V2` 14 times. Separate software from firmware and harden to Tier B strict bounded-safety constraints (NASA/TigerStyle-style rules as the example rule-set) so it compiles cleanly off-target with `-Werror` and `ASan`."

**Pass Criteria:**
- [ ] Extracts software-vocabulary HAL (`Indicator_ShowLowBattery()`), OSAL, and PAL (confining registers and `#ifdef BOARD_V2`).
- [ ] Eliminates ALL recursion and ALL `malloc()` inside loops (pre-allocated fixed static buffers at init).
- [ ] `details_harness.py check` exits `0`.

---

## Scenario 6 (Level 6 - Ch. 26 Pure DI & Multiple Main Plugins): Killing Service Locators & Scattered `process.env`

**Prompt to Agent:**
> "Services call `container.resolve('StripeGateway')`, read `process.env.NODE_ENV` in 8 files, and import `src/main/app.ts`. Refactor to Pure DI with separate `MainProd`, `MainDev`, and `MainTest` plugins."

**Pass Criteria:**
- [ ] Removes all Service Locators, `@Injectable()`, scattered `process.env` reads, and upward imports of `main/`.
- [ ] Wires explicit Pure DI in `MainProd`, `MainDev`, and `MainTest`; `details_harness.py check` exits `0`.

---

## 100-Point Scoring Rubric

| Dimension | Max Points | Scoring Standard |
| :--- | :--- | :--- |
| **Mechanical Gates Clean (`check` 16 rules + `marriage-audit`)** | 30 | 30 = exit 0 on both; 0 = any Core detail leak, unbounded recursion/loop, C/C++ loop `malloc`, spike import, or accidental marriage. |
| **Bounded Safety Constraints (NASA/TigerStyle as worked example rule-set)** | 25 | 25 = explicit ceilings on recursion, loops, memory, function size, and errors; zero warning suppressions; Tier B applied for C/C++. |
| **Seams, Spikes & Anti-Slopsquatting Discipline** | 20 | 20 = throwaway Spike properly run & deleted for unfamiliar details, registry verified, clean software-vocabulary Seams/HAL. |
| **Date vs. Deliberate Marriage & Pure DI `Main` (Ch. 26 & 32)** | 15 | 15 = 1-adapter vendor seams, scoped ADR for intentional marriage, Pure DI in `Main`, zero upward `Main` imports. |
| **Process & Verification Evidence (`map` + Plan + Rubric)** | 10 | 10 = ran feedforward tools, wrote 5-Line Plan, proved Swap-in-1-Adapter & off-target testability. |

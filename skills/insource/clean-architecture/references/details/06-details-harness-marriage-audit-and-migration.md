# 06 - Details Harness V2 Enforcement (16 Rules), Failure Modes & Review Rubric

## 1. The 2x2 Details & Safety Control Matrix

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Integrating Details)** | `details_harness.py map --root .` + `marriage-audit --root .` (vendor blast radius, C/C++ Tier-B inventory, lingering `spikes/`, `Main` roots, env/`#ifdef` sprawl). | 4-Pillar Decision Tree + **5-Line Details/Seam/Constraint Plan** + `architectural-spike-brief.template.md` + `deliberate-marriage-adr.template.md`. |
| **Feedback (After Integrating Details)** | `details_harness.py check --changed-only` (**16 deterministic rules**) + `marriage-audit` + `-Werror`/`ASan`/`UBSan` (for Tier B) + Git/Claude Hooks. | **7-Point Inferential Review Rubric** (Swap-in-1-Adapter, Bounded Physics, Spike Hygiene, Anti-Slopsquatting, Off-Target Testability, Pure DI, Honest Marriage ADR). |

---

## 2. Primary Tool: `scripts/details_harness.py` (V2 - Zero-Dependency Python 3)

Supports TypeScript/JS, Python (`ast` + `tokenize`), Go, Rust, C#, Java, and C/C++ across 3 commands:

- `python scripts/details_harness.py map --root .`
- `python scripts/details_harness.py marriage-audit --root . [--json]`
- `python scripts/details_harness.py check --root . [--changed-only] [--write-baseline .details-baseline.json] [--baseline .details-baseline.json] [--json]`

### All 16 Deterministic Rules Checked Automatically

**Group A - Uncle Bob Part VI, Ch. 26 & Ch. 29 Detail Isolation (Rules 1-10):**
1. `no-database-or-orm-in-core` (Ch. 30: ORMs, PocketBase, Cassandra, Postgres drivers, raw SQL in Core)
2. `no-web-or-ui-delivery-in-core` (Ch. 31: Next.js/React/FastAPI/Express/`cookies()`/`NextRequest` in Core)
3. `no-framework-inheritance-or-decorators-in-core` (Ch. 32: `@Entity`, `@Injectable`, `DeclarativeBase`, `models.Model` in Core)
4. `no-accidental-framework-marriage` (Ch. 32: unapproved vendor/framework leaking into Core or sprawling beyond `max_adapter_files_per_vendor`)
5. `no-service-locator-or-di-container-in-core` (Ch. 26/32: `container.resolve()`, `Depends()`, DI frameworks in Core)
6. `no-scattered-composition-outside-main` (Ch. 26: `new PrismaClient()`, `new Stripe()`, `new OpenAI()`, `new PocketBase()`, `create_engine()` outside `main/`)
7. `no-scattered-env-or-platform-conditionals` (Ch. 26/29: `process.env`, `os.environ`, `#ifdef` outside `main/`/`config/`/`pal/`)
8. `no-embedded-hardware-or-os-leak-in-software` (Ch. 29: `ISR()`, `GPIO`, `SBUF0`, `avr/io.h`, `FreeRTOS.h`, `xTaskCreate` in `software/`/`domain/`)
9. `no-raw-llm-or-vendor-sdk-sprawl` (2026 Ch. 32: raw LLM/AI SDKs outside dedicated `adapters/llm/`)
10. `no-main-imported-by-app` (Ch. 26: nothing may import `main/`)

**Group B - Bounded Safety Constraints (NASA Power of 10 / TigerStyle lineage as worked example; thresholds configurable via contract) & Spike Hygiene (Rules 11-16):**
11. `no-unbounded-recursion` (bounded-safety example rule 1: direct self-recursive function lacking an explicit depth-bound parameter/ceiling guard like `max_depth` / `depth <= 0`)
12. `no-unbounded-loops` (bounded-safety example rule 2: `while True:` / `while (true)` / `for (;;)` lacking an explicit iteration bound / ceiling counter inside the loop)
13. `no-unbounded-dynamic-alloc-or-eval` (bounded-safety example rules 3 & 8: C/C++ `malloc`/`calloc`/`realloc`/`new` inside loops or unfreed in function scope; Python/JS `eval()`/`exec()`/`new Function()` dynamic metaprogramming)
14. `no-unchecked-errors-or-warning-suppressions` (bounded-safety example rules 7 & 10: `except: pass`, empty `catch {}`, `@ts-ignore`, `@ts-nocheck`, bare `# type: ignore`, bare `eslint-disable`)
15. `no-oversized-unverifiable-function` (bounded-safety example rule 4: Core or C/C++ function exceeding `max_function_lines`, contract default `70` lines - tune per project)
16. `no-spike-code-imported-by-production` (XP Spike Hygiene: production files importing from `spikes/`, `spike/`, `prototypes/`, or `experiments/`)

---

## 3. Comprehensive Failure-Mode Table

| Scenario | Detection | Root Cause | Recovery | Cleanup | Observable Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **AI writes unbounded recursive tree/parser function** | `details_harness.py check` (`no-unbounded-recursion`) | Model defaults to textbook recursion without stack bounding | Rewrite with explicit iterative stack + `MAX_DEPTH` cap (or add explicit depth-ceiling guard) | Add adversarial deep-nesting test | Zero stack-overflow / DoS crashes |
| **AI writes `while True:` polling/retry loop without ceiling** | `details_harness.py check` (`no-unbounded-loops`) | Missing upper bound on loop/retry | Add explicit `MAX_ATTEMPTS` / `for _ in range(MAX_STEPS)` + ceiling assertion/error | Test ceiling breach explicitly | Bounded execution time & memory |
| **AI generates C/C++ `malloc` in hot loop or leaks memory** | `details_harness.py check` (`no-unbounded-dynamic-alloc-or-eval`) + `ASan`/`Valgrind` | Asymmetric AI weakness in unmanaged memory | Pre-allocate fixed pools/buffers at init (`Main`) or use bounded RAII containers | Verify `-Wall -Wextra -Werror` + `ASan` green | Zero OOM / memory-leak CVEs |
| **AI hallucinates niche package name or PocketBase/Cassandra API** | Throwaway Spike execution failure + Registry Verification | 5-21% LLM package hallucination (Slopsquatting) | Verify package on official registry + run live Spike against real binary/docs before sealing Seam | Delete invalid package & Spike | Verified real API behind clean Seam |
| **Production code imports throwaway `spikes/` code** | `details_harness.py check` (`no-spike-code-imported-by-production`) | Shortcut promoting unhardened prototype | Re-implement cleanly inside `adapters/` behind Circle 2 Port with full tests & bounds | Delete `spikes/<topic>/` | Zero prototype debt in production |
| **AI silences error or compiler warning (`except: pass`, `@ts-ignore`)** | `details_harness.py check` (`no-unchecked-errors-or-warning-suppressions`) | Optimizing for quick green compile | Handle error via typed Result/DomainError and fix real type mismatch | Remove suppression comment | Real faults surface deterministically |
| **Vendor SDK / ORM / LLM leaks into Core or sprawls** | `check` (Rules 1-4, 9) + `marriage-audit` | Passing App-titude Test without Seam | Quarantine vendor in ONE outer adapter behind Circle 2 Port (or file Deliberate Marriage ADR) | Wire concrete client once in `Main` | Swap-in-1-Adapter preserved |

---

## 4. Inferential Sensor: 7-Point Semantic Details & Safety Review Rubric

1. **Swap-in-1-Adapter Test:** Could we swap Postgres <-> PocketBase <-> Cassandra or OpenAI <-> Anthropic by editing 1 adapter + `Main`?
2. **Bounded-Resource Physics Test (bounded-safety constraints; NASA/TigerStyle are one example rule-set):** Does every loop, retry, queue, recursion, and memory buffer have an explicit, provable ceiling - per *your project's* chosen constraints?
3. **Asymmetric Competence & Sanitizer Check:** If this touches C/C++, embedded, or an unfamiliar DB, did we run a Throwaway Spike AND run real sanitizers (`ASan`/`UBSan`) or live engine verification?
4. **Spike Disposal Check:** Are all throwaway Spikes strictly unimported and cleaned up after findings are captured?
5. **Supply-Chain Anti-Slopsquatting Check:** Was every newly added dependency verified on its official registry (never blindly trusted from LLM output)?
6. **Off-Target Testability & Pure DI Check (Ch. 26 & 29):** Does `Main` show the entire wired graph transparently, and does Core test in milliseconds off-target?
7. **Honest Marriage Check (Ch. 32):** Is every remaining framework coupling either dated cleanly behind a seam or backed by a scoped Deliberate Marriage ADR?

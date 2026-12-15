# 05 - Bounded Safety Constraints (Example Rule-Sets: NASA Power of 10, TigerStyle), Seams & Architectural Spikes

## 1. Asymmetric AI Agent Competence Across Languages & Stacks (2025-2026 Evidence)

While AI coding agents remove the *human syntax barrier* to choosing new databases (PocketBase, Cassandra) or languages (C, C++, Rust, Go), empirical benchmarks (`Multi-SWE-bench` NeurIPS 2025, `SWE-bench Multilingual`, `SWE-Universe` 2026, `MemHint` Oct 2026) prove that **AI coding competence is sharply asymmetric**:

| Stack Tier | Training Density & Runtime Forgiveness | Dominant AI Failure Modes | Required Governance |
| :--- | :--- | :--- | :--- |
| **High-Fluency / Managed Runtime** *(Python, TypeScript/JS, Go, Java, C#, Kotlin, Swift, Ruby, safe Rust)* | Very high training density; garbage collection catches basic memory leaks. | Infinite loops/retries, unbounded recursion on deep input, silent `except: pass`, unvetted/hallucinated niche packages (Slopsquatting), vendor lock-in. | **Tier A Universal Bounded Constraints** + Seams + Spike for unfamiliar/niche libs. |
| **Low-Fluency / Unmanaged Memory / Safety-Critical** *(C, C++, Embedded, Zig, Unsafe Rust)* | Lower agent resolve rates; zero runtime safety net. | **Memory leaks** (1,800+ CVEs by May 2026), **heap buffer overflows** from integer overflow (`CVE-2026-27940`), **stack overflow / DoS via recursion** (`CVE-2026-52130`), use-after-free, UB. | **Tier B Strict Bounded Constraints** (NASA/TigerStyle-style rule set as example) + mandatory Throwaway Spike + `ASan`/`UBSan`/`Valgrind` + `-Werror` + HAL/PAL/OSAL. |

**Core Insight:** The lower the runtime safety net or the rarer the detail (PocketBase, Cassandra, C++), the **stricter** the constraints, seams, and spike verification you MUST impose on the AI agent!

---

## 2. Negative Architecture: Removing Dangerous Freedoms (Uncle Bob Ch. 3 -> Bounded-Resource Rule-Sets)

In Chapter 3 of *Clean Architecture*, Uncle Bob observed a profound pattern: **every major programming paradigm improves reliability by TAKING CAPABILITIES AWAY** (Structured removed `goto`; OO disciplined function pointers; Functional disciplined mutation).

**The canonical principle here is bounded, mechanically verifiable resources** - every loop, recursion, allocation, and error path carries an explicit, provable ceiling. Published rule-sets such as **Gerard Holzmann's NASA/JPL "Power of 10" (2006)** and **TigerBeetle's "TigerStyle" (2024-2026)** are *worked examples* of this principle - battle-tested and worth studying, but **not the only valid canon**. Your project, organization, or safety standard may define different rules (MISRA, CERT, DO-178C, internal style guides, or none at all); what matters is that the chosen constraints are explicit, enforced, and matched to the stack's risk profile.

### Example Translation: NASA Power of 10 + TigerStyle Into Two Agentic Constraint Tiers

> **Illustrative, not exhaustive.** The rules and numbers below are one concrete instantiation (drawn from NASA/TigerStyle lineage) shipped as the harness defaults. Treat every threshold (`<= 70` lines, `>= 2` assertions, etc.) as a **configurable default** - tune it in `assets/details/details-contract.default.json` to match your project's actual risk tolerance and conventions. A hybrid or entirely different rule-set is always acceptable if it satisfies the principle above.

| # | Example Rule (NASA Power of 10 / TigerStyle lineage) | Failure Mode Prevented | Tier A (Universal: managed-runtime languages - Python/TS/JS/Go/JVM/.NET/Swift/Ruby/Rust) | Tier B (Strict Systems: C/C++/Zig/Unsafe Rust/Embedded) |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Simple Control Flow / No Unbounded Recursion** | Stack overflow, OOM, DoS (`CVE-2026-52130`), unanalyzable call graphs | Ban unbounded recursion on untrusted/deep inputs; use iterative stack with `MAX_DEPTH` or explicit depth-ceiling guard. | **Strict zero recursion** (acyclic static call graph provable at compile time). |
| **2** | **Fixed Upper Bound on All Loops** | Infinite loops, hung workers, runaway LLM agent loops, latency spikes | Every `while True` / retry / pagination crawl / agent tool loop MUST have an explicit `max_iterations` / ceiling / timeout guard. | Every loop MUST have a statically provable upper bound + ceiling assertion. |
| **3** | **No Dynamic Allocation After Init** | Heap fragmentation, OOM crashes, memory leaks (`MemHint` 2026) | Bound in-memory caches, queues, and batch sizes explicitly (never unbounded `list.append` on streams). | **Pre-allocate all memory/pools at startup (`Main`)**; ZERO `malloc`/`calloc`/`new` inside loops or hot paths; mandatory `ASan`/`UBSan`. |
| **4** | **Short Functions (<= 60-70 Lines)** | AI "mystery box" God functions hiding 5 decisions; unreadable diffs | Cap Core & critical adapter functions at `<= 70` lines (1 screen = 1 verifiable responsibility). | Strict `<= 60-70` lines per function. |
| **5** | **Assertion Density (>= 2 per Critical Function)** | Silent state corruption, invalid assumptions, blind spots | Assert preconditions, postconditions, and domain invariants (positive AND negative space) at boundaries. | Pair assertions from two code paths (TigerStyle) + runtime invariant checks. |
| **6** | **Minimal Data Scope (No Mutable Globals)** | Race conditions, hidden coupling, non-deterministic tests | No mutable module globals; pass state/dependencies explicitly via Pure DI. | Minimal block scope; zero mutable globals outside encapsulated init. |
| **7** | **Check All Return Values & Errors** | Silent data loss, swallowed exceptions, cascading corruption | **Zero** `except: pass`, empty `catch {}`, or ignored Go `err`; explicit `Result`/error handling everywhere. | Check every return value / status code explicitly or cast `(void)` with documented justification. |
| **8** | **Limit Preprocessor / Metaprogramming** | Hidden control paths static analyzers & agents cannot trace | **Zero** `eval()`, `exec()`, `new Function()`, or dynamic monkey-patching in production code. | Preprocessor limited to `#include` + simple constants; DRY `#ifdef` confined to PAL. |
| **9** | **Explicit Fixed Types & Minimal Indirection** | Integer-overflow heap corruption (`CVE-2026-27940`), pointer aliasing | Use explicit domain Value Objects & branded types; avoid deep pointer/callback chains. | Fixed-width types (`uint32_t`, `int64_t`, never `usize`/`int` on wire formats); max 1 pointer dereference. |
| **10** | **Zero Compiler / Linter Warnings** | Suppressed warnings hiding memory/type/null bugs | Zero unreasoned suppressions (`@ts-ignore`, `@ts-nocheck`, bare `# type: ignore`); strict compiler flags from Day 1. | `-Wall -Wextra -Werror` + static analyzer (`clang-tidy`, `cppcheck`) clean on every commit. |

---

## 3. Michael Feathers' Seams: The Mechanical Bridge Between Policy & Details

In *Working Effectively with Legacy Code*, Michael Feathers defines a **Seam** as:

> **A place where you can alter behavior in your program without editing in that place.** Every seam has an **enabling point** - the place where you decide which behavior to use.

| Seam Type | Mechanism | Enabling Point | Clean Architecture Application |
| :--- | :--- | :--- | :--- |
| **Object / Port Seam** *(Primary)* | Interface / `Protocol` / `trait` / Function type | `Main` (Composition Root) | Swapping Postgres <-> PocketBase <-> Cassandra <-> InMemoryFake, or OpenAI <-> Anthropic. |
| **Link Seam** *(Embedded / C / C++)* | C header interface (`.h`) linked against different `.c` implementations | Build / Linker config | Swapping `hal_board_v2.c` <-> `hal_host_fake.c` for off-target laptop testing without `#ifdef` sprawl! |
| **Process / Protocol Seam** | OpenAPI / MCP / gRPC / Queue contract | Config / Service Registry | Isolating a high-risk C++ engine or external microservice behind a process boundary. |
| **Preprocessor Seam** *(Last Resort)* | `#ifdef` in C/C++ | Compiler flags | Confined strictly to PAL (`pal/`) for silicon header wrapping only (Ch. 29). |

---

## 4. XP Architectural Spikes vs. Tracer Bullets (Proving Details Before Committing)

When facing an uncertain Detail (a new DB like PocketBase/Cassandra, an unfamiliar C++ library, or a new LLM provider), **never guess in prose and never experiment directly inside production `src/`**. Choose between two disciplined exploration techniques:

| Dimension | **Architectural Spike (XP / Kent Beck)** | **Tracer Bullet (Pragmatic Programmer)** |
| :--- | :--- | :--- |
| **Purpose** | Answer ONE sharp, high-risk technical question empirically (e.g., *"Can PocketBase handle 500 concurrent writes?"* or *"Does this C++ parser leak under ASan?"* or *"Does this package actually exist and match docs?"*). | Build a permanent, thin, end-to-end working skeleton across an **already-proven** architecture (UI -> Use Case -> Adapter -> DB -> Main). |
| **Lifespan** | **Strictly Throwaway!** Time-boxed (1-4 hours), isolated under `spikes/<topic>/`, **deleted or archived** once the question is answered. | **Permanent Production Code** - stays in the repo and grows feature by feature. |
| **Safety & Tests** | Skips full unit tests and polish; focuses strictly on falsifying the risky assumption with real execution/benchmarks. | Obeys full Clean Architecture boundaries, seams, and tests from line 1. |
| **Fatal AI Slop Trap** | Letting an AI agent say *"The spike works, let's just import `spikes/pb_test.ts` into `src/`!"* -> **HARD BLOCKED** by `no-spike-code-imported-by-production`! | Skipping a Spike on an unproven high-risk detail and discovering 2 weeks later that the detail fails under real constraints. |

**Workflow for Unfamiliar Details:** `Write 1-Page Spike Brief (assets/details/architectural-spike-brief.template.md)` -> `Run Isolated Throwaway Spike in spikes/` -> `Measure Physics + Verify Real APIs + Assess AI Competence` -> `DELETE Spike Code` -> `Build Clean Production Adapter Behind Seam Under Tier A/B Constraints`.

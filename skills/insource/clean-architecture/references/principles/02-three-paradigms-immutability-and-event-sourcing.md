# 02 - The Three Paradigms (Ch. 3-5), Segregation of Mutability & Event Sourcing (Ch. 6)

## 1. Negative Discipline: All Three Paradigms Take Capabilities Away (Ch. 3-5)

Discovered between 1958 and 1968, no new paradigm has emerged since - because there are only three fundamental constructs (sequence, selection, iteration + indirect dispatch + assignment), and each paradigm **removes a dangerous freedom**:

| Paradigm | Capability Removed | Architectural Pillar | Deep Book Nuance Often Missed |
| :--- | :--- | :--- | :--- |
| **1. Structured Programming** *(Ch. 4 - Dijkstra, Böhm-Jacopini)* | Undisciplined direct control transfer (`goto`) | **Function & Falsifiability** | Dijkstra's dream of Euclidean mathematical proofs failed. Instead, software engineering works like **Karl Popper's Science**: tests can *falsify* bugs (prove presence of bugs, never absence). Structured decomposition splits programs into small **falsifiable units**! |
| **2. Object-Oriented Programming** *(Ch. 5 - Dahl & Nygaard)* | Undisciplined indirect control transfer (raw function pointers) | **Separation of Components & Dependency Inversion** | **Encapsulation Myth:** C already had *stronger* encapsulation via opaque `point.h`/`point.c` structs (C++/Java/C# weakened it by exposing private fields in headers/classes). **Inheritance** was already faked via C struct prefix casting (`NamedPoint` -> `Point`). OO's true architectural crown jewel is **safe, convenient polymorphism** - giving architects **absolute control over every source-code dependency** (Plugin Architecture)! |
| **3. Functional Programming** *(Ch. 6 - Church, McCarthy)* | Undisciplined assignment (mutable variables) | **Data Management & Concurrency Safety** | Every race condition, deadlock, and concurrent update bug is caused by mutable variables! |

---

## 2. Segregation of Mutability (Ch. 6 + 2026 Concurrency Evidence)

Empirical 2026 LLM concurrency benchmarks (`CONCUR`, arXiv:2603.03683) show coding agents fail sharply when reasoning about shared mutable state and race conditions. Apply Uncle Bob's **Segregation of Mutability**:

1. **Immutable Core (the large majority of code - ~85-90% is a heuristic, not a quota):** Circle 1 & 2 compute decisions using pure functions and immutable values (`@dataclass(frozen=True)`, TypeScript `readonly` + `as const`, Rust immutable bindings, Java/C# `record`). Zero module-level mutable globals (`CACHE = {}`, `let state = ...`), zero in-place parameter mutations (`items.push()`, `items.sort()`, `lst.append()`).
2. **Minimal Mutable Shell (10-15% of Code):** Push all unavoidable state mutations into tiny outer transactional components protected by **DB ACID transactions, Optimistic Concurrency Control (CAS / version numbers), or Transactional Memory**.

---

## 3. Pragmatic Event Sourcing (Ch. 6 + 2026 Guardrails)

Event Sourcing stores only immutable transactions (**CR: Create & Read ONLY - NEVER `UPDATE` or `DELETE`!**) and computes current state by folding events (accelerated with periodic snapshots), like Git or financial ledgers.

- **Use Event Sourcing ONLY when:** Strict immutable audit trail is legally/financially required, temporal replay/time-travel is a real requirement, or read/write scaling diverges sharply (CQRS). Mandatory safeguards: **versioned event schemas + upcasters**, **idempotent projections**, and **bounded snapshot intervals**.
- **Reject Event Sourcing when:** Plain ACID CRUD solves the domain cleanly. Never let an AI agent cargo-cult Event Sourcing onto a simple settings or profile table!

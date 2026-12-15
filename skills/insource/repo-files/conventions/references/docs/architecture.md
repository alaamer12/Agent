# ARCHITECTURE.md

## Purpose & When to Include
Provides a fast, durable **mental map** of the codebase so new contributors can locate where changes belong and understand core invariants without spelunking through hundreds of files (inspired by matklad's `ARCHITECTURE.md` pattern).

- **Include when:** Medium-to-large repositories, multi-module systems, compilers/interpreters, engines, services, or open-source projects onboarding external contributors.
- **Omit when:** Tiny single-file/few-file utilities, or projects that already maintain a comprehensive `docs/architecture/` suite (in that case, keep a tiny pointer or use the dedicated `architecture` skill instead).

## Canonical Names & Placement
- Root (`ARCHITECTURE.md`) or `docs/ARCHITECTURE.md`. Link to it from `CONTRIBUTING.md` and `README.md`.

## Best Practices & Standards (The Durable Map Principle)
1. **Bird's-eye problem & data/control flow:** Explain in plain prose (and optionally one clean ASCII/Mermaid diagram) what enters the system, how it transforms, and what exits.
2. **Codemap by concepts, not exhaustive file trees:**
   - Name key directories/modules and their **single responsibility** and **boundaries** ("`parser/` turns tokens into a lossless CST and never performs I/O").
   - Reference stable conceptual entry points (symbol/module names) instead of brittle line numbers or exhaustive file lists that go stale on the next refactor.
3. **Invariants & architectural constraints (the highest-value section):**
   - Document what *must never happen* (e.g., dependency direction rules, thread-safety boundaries, where validation happens, what layer owns state/I/O).
   - Explaining **why** a constraint exists prevents contributors from "helpfully" breaking it.
4. **Cross-cutting concerns:** Briefly note how errors, logging, config, testing boundaries, or persistence flow across modules.
5. **Keep it short and high-signal:** Aim for something a senior developer can read in 10–15 minutes. Deep design records belong in ADRs (`docs/adr/`), not stuffed into `ARCHITECTURE.md`.

## Evidence Rules
- Derive every module boundary, entry point, and dependency direction from inspecting actual source code and manifests.
- Never invent architectural intent or claim invariants that the codebase itself violates (if you spot a violation, report it honestly rather than pretending the invariant holds).

## Anti-Patterns
- Auto-generating a `tree` dump with one-line paraphrases of every filename.
- Describing ideal future architecture as if it were the current implementation.
- Turning `ARCHITECTURE.md` into a 40-page specification manual (use the `architecture` skill for full specification suites).

---
name: thin
state: stable
last_updated_at: 2026/12/17
description: "Make anything thin: take bloated files, functions, classes, components, scripts, configs, or whole modules in any language or framework and refactor them into thin, declarative entrypoints backed by small, cohesive, single-concern modules — with zero behavior or logic changes. Use this skill whenever the user says 'thin', 'thin this', 'slim this down', 'make this modular', 'split this up', 'this file is too big/bloated', 'extract this into modules', or points at any large or tangled file and wants it cleaner, even if they don't use the word 'thin' or 'refactor'."
specialized: none

---

# `thin` Skill

Surgical, behavior-preserving refactoring that makes anything thin. Turns monolithic, bloated code into a thin entrypoint that only wires things together, backed by focused, modular code split by concern.

> Options, module names, and examples in `[brackets]` below are illustrative starting points, not an exhaustive or mandatory set. Adapt them to the language, framework, and repository conventions in front of you.

## Applies To

Anything that has grown too big or does too many things at once:

- Config and build files (`[vite.config.ts]`, `[settings.py]`, `[nuxt.config.ts]`, `[webpack.config.js]`)
- Application entrypoints and routers (`[main.ts]`, `[app.py]`, `[main.go]`, `[index.js]`)
- Large components, pages, or views (`[Dashboard.vue]`, `[Page.tsx]`)
- God classes, god functions, and utility dumping grounds (`[utils.js]`, `[helpers.py]`)
- Scripts, CLI tools, and pipelines
- Test files with repeated setup, fixtures, or giant case tables
- Whole directories or modules that blur several responsibilities

## Core Invariants

1. **Zero Behavior Changes:** Never alter logic, defaults, validation, ordering, side effects, error handling, public APIs, or runtime semantics. Only move, name, and organize existing code. If a bug is spotted, report it, do not fix it in the same pass.
2. **Thin Entrypoints:** The entry file reads as a flat, declarative manifest or orchestration: imports, wiring, and calls. No inline helper functions, regex builders, sprawling lookup tables, or long conditional blocks.
3. **One Concern per Module:** Each extracted module has one clear reason to change and a name that says what it does. Prefer many small cohesive files over one large one, but never split so far that following the code requires jumping across a dozen files.
4. **Preserve Anchors:** Moving code changes what is relative to what. Check relative paths, `__dirname`/`__file__`/`import.meta` usage, working-directory assumptions, import cycles, module-level side effects, initialization order, and closures over local variables. Pass base directories, context, or dependencies explicitly into extracted code.
5. **Keep the Public Surface Stable:** Existing exports, import paths, and call sites keep working. Use a barrel or re-export where needed so consumers do not change.
6. **Respect Repository Gates:** Before and after moving code, check linters, formatters, type checkers, schema or env allowlists, conformance tests, and any tooling that inspects or imports the file.
7. **No Speculation:** Skip any concern that does not exist in the target. Never create empty, placeholder, or "might need later" modules.

## Target Layout

Place extracted modules in a dedicated directory adjacent to the entrypoint, split by cohesive concern:

```text
<root>/
├── <entrypoint>                # Thin: imports, wiring, orchestration only
└── <module-dir>/               # Named for what it holds (e.g. [config/], [lib/], [parts/])
    ├── <module-index>          # Optional barrel / package export ([index.ts], [__init__.py], [mod.rs])
    ├── [types / constants]     # Shared types, enums, static data, lookup tables
    ├── [helpers / utils]       # Pure functions, builders, formatters, parsers
    ├── [env / settings]        # Environment resolution, flags, feature bridging
    ├── [paths / aliases]       # Path mappings and resolution
    ├── [io / services]         # Network, filesystem, database, external calls
    ├── [plugins / middleware]  # Extensions, hooks, pipeline stages
    └── [<domain-concern>]      # Anything else cohesive: [auth], [routes], [metadata], [render]
```

Match the repo's existing conventions first (naming, directory style, co-location, one-class-per-file, etc.). If the repo already has a place for such code, use it instead of inventing a new directory.

## Workflow

1. **Inventory:** Identify the target files and measure what makes them fat (length, mixed concerns, inline helpers, large data blocks, deep nesting, repeated logic). Locate tests, static gates, and callers that reference the target.
2. **Map Concerns:** List the distinct responsibilities inside the target and decide which become modules. Note shared state, closures, and ordering dependencies that constrain the split.
3. **Extract by Concern:** Move helpers, data structures, and cohesive blocks into focused modules. Move code verbatim wherever possible. Pass anchors and dependencies explicitly rather than relying on shared globals.
4. **Slim the Entrypoint:** Replace inline blocks with clean imports and calls. Keep top-level structure, key ordering, and execution order recognizable so diffs are easy to review.
5. **Verify Green-to-Green:**
   - Run the project's formatter, linter, and type checker on the entrypoint and the new modules.
   - Run existing tests and any repository static, schema, or conformance gates.
   - Smoke-load or dry-run the result in its target runtime to confirm no import, path, cycle, or initialization regressions.
6. **Report:** Summarize what moved where, confirm that behavior is unchanged, and flag anything noticed but intentionally left alone (bugs, dead code, further thinning opportunities).

## Judgment Calls

- **Already thin?** If the target is small and cohesive, say so and leave it alone. Thin means no more code than needed in each place, not maximum fragmentation.
- **Too entangled to split safely?** If a safe, behavior-preserving split is not possible without changing logic, extract only what is safe and explain what blocks the rest.
- **Ambiguous scope?** If the user says "thin this" with no target, start with the file or directory in focus. Ask only if no reasonable target is apparent.

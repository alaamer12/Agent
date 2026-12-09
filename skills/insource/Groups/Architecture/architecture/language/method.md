# Language Architecture Pillar

## 1. Overview & Philosophy

The **language** pillar turns the chosen language and runtime into compiler-enforced
architecture. It decides the toolchain that judges the code, the typing rigor each domain
boundary must meet, how public collections and nullability are represented, and how
asynchronous work is cancelled. Every other pillar writes code in this language, so these
rules are the floor the rest of the suite stands on.

The pillar's doctrine:

- **A convention a compiler can enforce is architecture; one it cannot is a preference.**
  Strict flags, typed boundaries, and exhaustive branches beat prose in a style guide.
- **Warnings are errors.** A build that tolerates warnings teaches the team to ignore the
  output; a build that fails on warnings keeps the signal alive.
- **Type rigor is a spectrum, assigned per boundary.** Untyped and lossy primitives are
  banned from the domain core; semantic and branded types carry identifiers, units, and
  public contracts.
- **Public boundaries never leak mutable internals.** Return read-only collections,
  immutable views, or accessors; an exposed mutable list is an invitation to corrupt state.
- **Nullability is explicit and handled once.** Every nullable input has a guard idiom; blind
  force-unwrapping and blind nil dereference are prohibited in production code.
- **Async has an owner.** Every awaitable accepts a cancellation signal or token, propagates
  it, and never blocks a thread waiting on another.
- **Failure types are part of the language surface.** The `error` pillar shapes the payloads;
  this pillar decides where they sit in the type system.

**Owns:** toolchain strictness, typing tiers, type hierarchy and encapsulation, boundary
collection contracts, nullability and guard discipline, async/concurrency/cancellation, naming
and organization.

**Does NOT own:** payload shapes and error codes (`error/`), test design and test data
(`testing/`), where a gate runs and at what tier (`gates/`), vendor containment (`seams/`),
visual or data contracts (`ui/`, `db/`).

## 2. Directory Structure & Assets

```text
language/
├── method.md                                                  # This file: doctrine and workflow
├── assets/
│   └── templates/
│       └── language-conventions-template.md                   # Binding document template
├── references/
│   └── polyglot-language-conventions.md                       # Tooling, typing tiers, boundaries, async
└── examples/
    └── polyglot-walkthrough.md                                # Worked conventions per ecosystem
```

## 3. Workflow & Conversational Discovery

When the parent `architecture` skill routes to this pillar:

1. **Pre-Analysis:** Detect every language and runtime actually present (build files, lockfiles,
   SDK pins), the existing lint/format configuration, the public API surfaces, and the places
   where types are currently escaped (`any`, `object`, untyped signatures, force casts).
2. **Contextual Interview:** Ask Step 1 of
   [`../references/discovery-interview.md`](../references/discovery-interview.md): target runtime
   versions, whether zero-warning builds are binding, the typing tier each boundary should meet,
   nullability expectations, and whether async work needs cooperative cancellation.
3. **Live Web Research:** Before authoring, verify the confirmed versions:
   `"<language> <version> new language features"`, `"<language> <version> breaking changes"`,
   `"<language> <version> strict compiler flags"`, `"<linter> recommended rules <version>"`.
   Cross-check current official documentation; do not apply remembered defaults.
4. **Author Specification:** Draft `<docs>/architecture/language-architecture.md` (or the agreed
   docs root) using [`assets/templates/language-conventions-template.md`](assets/templates/language-conventions-template.md).
   Write one section per confirmed language. Every unresolved choice is a numbered open item,
   never a silent default.
5. **Register & Cross-Check:** Add the language and shared type vocabulary to `AGENTS.md` /
   `UNITS.md` where the project keeps them, and confirm the rules below agree with the other
   pillars before declaring the document finished.

## 4. Core Rules to Decide

| Decision | What the document must state | Failure it prevents |
|---|---|---|
| Toolchain gate | Compiler strictness, linter, formatter, docstyle, and the exact commands | Warnings nobody reads; format debates |
| Typing tiers | Which boundary uses primitives, semantic types, or branded/NewType identifiers | Parameter-order bugs; unit mix-ups |
| Type hierarchy | Immutable value, closed service, open base, cross-layer contract per language | Primitive obsession; leaky inheritance |
| Boundary collections | Read-only interface or defensive copy at every public API | Callers mutating internal state |
| Nullability | Null model plus the approved guard/throw idiom | Blind unwrapping crashes |
| Async and cancellation | Signal/token type, propagation rule, blocking bans | Orphaned work; frozen threads |
| Naming and organization | Domain vocabulary, module layout, public vs internal | Reinvention; ambiguous ownership |

## 5. Route Map

| File | Read when |
|---|---|
| [`references/polyglot-language-conventions.md`](references/polyglot-language-conventions.md) | Choosing toolchain rows, typing tiers, boundary contracts, nullability, or async discipline |
| [`assets/templates/language-conventions-template.md`](assets/templates/language-conventions-template.md) | Authoring `language-architecture.md` |
| [`examples/polyglot-walkthrough.md`](examples/polyglot-walkthrough.md) | The stack matches TypeScript, Go, Python, or C# and a worked shape would help |

## 6. Cross-Pillar Reconciliation

- **`error/`** — Result/Either or typed exception types obey these rules; public API errors never
  use untyped maps or `unknown`.
- **`ui/`**, **`db/`** — framework props, view models, and row types follow the same tiers; the
  database layer never exposes its row representation as a domain public type.
- **`seams/`** — vendor types are sealed behind the seam; this pillar enforces "no vendor types in
  public APIs" at the language boundary.
- **`gates/`** — zero-warning builds, lint/format checks, and type-escape baselines each get a
  gate register row or are explicitly marked advisory.
- **`testing/`** — test code obeys the same strictness; the No-String Rule is a type/test contract,
  not an exception to typing.
- **`plugin/`** — descriptor and contribution contracts use the same type hierarchy; an extension
  point typed as an untyped bag is a defect.

## 7. Evidence Standard

Language claims are mechanical, so the evidence is too: the compiler and linter configuration,
the exact commands, zero-warning output, one implementation snippet per confirmed language, the
inventory of remaining type escapes with owners, and the boundary signatures that prove read-only
collections and explicit nullability. A conventions document that quotes "the codebase is strict"
without the command output is reporting a hope, not a state.

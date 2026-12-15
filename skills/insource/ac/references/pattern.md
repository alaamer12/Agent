# The Abstraction–Concrete pattern

## Contents
- Definition · Anatomy of an owner · Anatomy of a concrete · Rules · What changes where · Smells

## Definition

Split every shared concept into two sides:
- the **abstract owner** says *what the concept is*: definition, conditions, invariants, the **slots** each user must fill, the closed **vocabulary** of options, the named **parameters** and their defaults;
- each **concrete** says *how this place uses it*: it fills the slots, picks from the vocabulary, and states only its **exceptions**.

It is the same move in prose and in code: a definition owned once and referenced; a policy owned once and applied; a
template owned once and instantiated. It generalizes DRY: the point is not fewer characters, but **one place to decide, many
places that cannot disagree**.

## Anatomy of an owner (eight moves)

| move | what the owner provides | form in docs | form in code |
|---|---|---|---|
| 1 **owner** | the single definition of the concept | a central file / glossary entry | a module, type, class or config key |
| 2 **slots** | what each concrete must supply | "a chart fills: tooltip fields, selectable entities" | function parameters, abstract methods, props, required fields |
| 3 **vocabulary** | a closed set of options concretes choose from | a table of treatments, modes, aliases | an enum, a union type, a registry of handlers |
| 4 **parameters** | named thresholds and constants with reasons | a thresholds table | named constants, settings, tokens |
| 5 **defaults** | behaviour when a concrete says nothing | "unless stated, X" | default arguments, base config, base class |
| 6 **exceptions** | a marked way to deviate, with a reason | `[EXCEPTION] <what> — <why>` | an override with a comment, a flag named for the reason, a subclass |
| 7 **derived content** | outputs generated from sources | an index or "used by" table generated from front matter | generated code, docs, schemas, lookup tables |
| 8 **layer split** | definition, implementation and presentation kept apart | state (what) vs treatment (how it is shown); raw vs clean vs view-ready | policy vs mechanism; domain vs UI; interface vs implementation |

Not every owner needs all eight; use the ones the concept actually has.

## Anatomy of a concrete

A concrete contains only: **an explicit, resolvable reference to the owner** (mandatory, see rule 11), **its fills** (values for
the slots), **its choice** from the vocabulary, and **its exceptions** (each marked, each naming the owner rule it deviates from, each with a reason). It contains no definition, no condition, no threshold
value that the owner owns, and no restated rule.

## Rules

1. **One owner per concept.** If two files define it, one of them is wrong or redundant.
2. **Concretes reference, never restate.** A restated rule is a copy that will drift.
3. **Dependencies point from concrete to owner.** The owner does not know its users; the only list of users allowed is a *derived* "used by".
4. **Slots are explicit.** If a concrete cannot fill a slot, or needs a slot that does not exist, the abstraction is wrong or incomplete: fix the owner first.
5. **The vocabulary is closed.** A new option is added in the owner, then chosen in concretes. Concretes never invent options.
6. **Defaults live in the owner**; concretes state deviations only. Silence means "default".
7. **Exceptions are marked, justified and countable.** A growing exception list means the owner should absorb the pattern or the abstraction is too narrow.
8. **Derived content is generated**, not maintained by hand.
9. **Split layers.** Never let the definition of a thing and its presentation or implementation share a place if they change for different reasons.
10. **Name the owner for the concept**, not for its users (`LowHistory`, not `ChartAWarning`; `RetryPolicy`, not `ApiClientRetries`).
11. **Traceability is mandatory.** Every concrete carries an explicit reference to its owner, so a reader can always answer "where does this come from?" and a tool can check it. A concrete that fills a slot without saying whose slot it is has silently become a second definition. Owners keep **stable anchors** (a heading or id per defined item) so references stay resolvable; renaming an item means updating its references, which the link check catches.

## How a concrete references its owner

| artifact | the reference is | enforced by |
|---|---|---|
| code | an import, inheritance, call or type reference to the owner | compiler, type-checker, tests |
| config | `[extends]` / `[$ref]` / an include or anchor pointing at the base | the loader; compare the *resolved* config |
| styles | a token or variable reference | build, lint, computed styles |
| tests | an import of the shared fixture or builder | the test run |
| **docs** | **a relative link, with an anchor, to the owner section**, placed in an `**Owner:**` line at the start of the concrete section; ids and terms written **exactly as the owner defines them**; every `[EXCEPTION]` says which owner rule it deviates from | link check **and** `scripts/verify.py refs` (a file that uses an owner's identifiers without linking to it is reported) |

Docs get an explicit rule because nothing in the toolchain forces the reference: forgetting it compiles fine and reads fine,
and the file quietly becomes a second source of truth.

## What changes where

| change | edit | do not edit |
|---|---|---|
| the rule or threshold changes | the owner | any concrete |
| a new place uses the concept | the new place (fills slots) | the owner (unless a slot is missing) |
| a new option is needed | the owner's vocabulary, then the choosing concrete | other concretes |
| one place must differ | that concrete, as a marked exception | the owner |

If a change does not follow this table, the pattern is not yet applied correctly.

## Smells (an abstraction to avoid)

- **Flag soup**: the owner grows boolean parameters to serve each caller.
- **Owner knows concretes**: it branches on who is calling.
- **Only one concrete** and no sign of a second: premature (leave it).
- **Slots nobody varies**: they are constants in disguise; make them parameters, not slots.
- **Generic names** (`Utils`, `Helper`, `Common`, `Base2`): the concept has not been named.
- **Exceptions outnumber conformers.**
- **Indirection with no decision behind it**: a layer that merely forwards.

When you see one, stop and reconsider: duplication is cheaper than the wrong abstraction.

## Worked forms

See `examples/docs-before-after.md` (a state defined once, charts choose treatments) and `examples/code-before-after.md`
(a vocabulary with per-option attributes; a parametrized function; and what *not* to merge).

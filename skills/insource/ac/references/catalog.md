# Opportunity catalog (AC-1 to AC-14)

**Standing note:** the catalog is a lens, not an exhaustive or mandatory list. In every type the concrete keeps an explicit
reference to its owner (`pattern.md`, rule 11). A concept that fits none of the types, a hybrid
of two, or a new type is acceptable; name what you found and say why.

For each: **signal** (what `scan.py` or reading shows), **move**, **docs form**, **code form**, **risk to verify**.
The scanner labels candidates with these ids.

## Contents
AC-1 shared rule · AC-2 named parameter · AC-3 vocabulary · AC-4 parametrizable duplicate · AC-5 shared shape · AC-6 base + overrides ·
AC-7 component and style system · AC-8 message catalog · AC-9 name registry · AC-10 shared procedure · AC-11 derived content ·
AC-12 glossary · AC-13 test setup · AC-14 layer split

## AC-1 · Shared rule or definition
- **Signal:** `repeated-sentence`, `sentence-template`, `duplicate-region` in docs; the same condition coded in several places.
- **Move:** one owner states the rule; every other place references it and fills what is specific.
- **Docs:** central file + links; "unless stated, the default applies". **Code:** one predicate/validator function used everywhere.
- **Risk:** the copies may not be identical (see divergence handling in `judging.md`); keep anchors and names others link to.

## AC-2 · Named parameter (magic number, threshold, color, size)
- **Signal:** `repeated-literal` with high same-context share; the same number after the same words in several files.
- **Move:** a named, documented parameter with a reason; concretes reference it; a deviation is a marked override.
- **Docs:** a thresholds table in the owner; elsewhere the *name*, not the number. **Code:** constants/settings/design tokens.
- **Risk:** equal values that mean different things (coincidence): split them by meaning, not by value. Units and rounding.

## AC-3 · Closed vocabulary with parallel branches
- **Signal:** `repeated-vocabulary`: the same set of options branched on or listed in several places (switch/if chains, tables of ids).
- **Move:** define the vocabulary once with its per-option attributes (label, color role, severity…); concretes look the option up instead of branching.
- **Docs:** one table of options and meanings; users choose by id. **Code:** enum/union + attribute table, strategy objects, dispatch map, polymorphism.
- **Risk:** exhaustiveness (a missing option must fail loudly, not fall through to a default); ordering; behaviour for unknown values.

## AC-4 · Parametrizable duplicate
- **Signal:** `shape-duplicate` (same lines, different literals: the "slots" are listed), `duplicate-region`, `similar-files`.
- **Move:** one function/template/component whose parameters are the varying literals; call sites become concretes.
- **Docs:** a template with placeholders. **Code:** extracted function, generic, template method, component with props.
- **Risk:** evaluation order, side effects, closures, defaults shared between calls, performance in hot paths; do not let flags multiply.

## AC-5 · Shared shape (types, schemas, records)
- **Signal:** the same fields repeated in several types, DTOs, tables, forms or docs of the same entity.
- **Move:** one schema; the others extend or reference it. **Docs:** one entity file with fields; users cite fields. **Code:** shared type, `$ref`, inheritance/composition, derived types.
- **Risk:** serialization shape and field order; optional vs required; migrations (never edit applied ones).

## AC-6 · Base + overrides (configs, environments, themes)
- **Signal:** near-identical config files, theme files, per-environment values, per-tenant settings.
- **Move:** a base holds the defaults; each variant lists only what differs.
- **Docs:** defaults stated once, exceptions listed. **Code/config:** merge keys, extends, layered config, CSS custom properties with theme overrides.
- **Risk:** merge semantics (arrays replace or concatenate?), precedence order, secrets, behaviour differences hidden by an inherited default.

## AC-7 · Component and style system
- **Signal:** repeated markup/styles that differ in text or color; the same hex values in many rules.
- **Move:** a component with props/slots; styles reference tokens. **Risk:** cascade and specificity, ordering, accessibility attributes, theme variants, snapshot tests.

## AC-8 · Message / copy catalog
- **Signal:** the same user-facing string (or its variants) in several places; messages tied to a state or error code.
- **Move:** a catalog keyed by code/state; call sites reference the key and fill the placeholders. **Risk:** exact wording is behaviour (tests, clients, support scripts); localization keys; pluralization.

## AC-9 · Name registry (routes, params, events, keys, URLs)
- **Signal:** repeated URL/route/query-parameter/event/storage-key strings.
- **Move:** one registry of names; callers import them. **Docs:** one parameter table that charts/pages cite. **Risk:** strings built dynamically; external consumers that depend on the literal; renames must stay backward compatible.

## AC-10 · Shared procedure or checklist
- **Signal:** the same sequence of steps in several runbooks, READMEs, scripts or CI jobs.
- **Move:** one procedure; each use supplies its parameters. **Risk:** a step that differs for a real reason; CI reusable-workflow semantics.

## AC-11 · Derived content
- **Signal:** `table-schema`, tables/lists that mirror another source (an index, a route table, "used by", a generated API list), hand-maintained copies of code facts.
- **Move:** generate it from the source or reference the source. **Risk:** the generator must reproduce today's output first; diff the output before replacing.

## AC-12 · Glossary / single definition of a term
- **Signal:** `term-definition` (the same term defined in several files; "diverged" is the stronger signal).
- **Move:** one glossary entry; elsewhere link or use the term unqualified. **Risk:** the same word with genuinely different meanings in different contexts: then split the terms, don't merge them.

## AC-13 · Test setup and cases
- **Signal:** the same fixtures, builders, mocks or near-identical test bodies.
- **Move:** fixtures/builders; parameterized tests. **Caution:** tests should stay readable on their own; abstract only setup that is not the point of the test, and never weaken assertions.

## AC-14 · Layer split (definition ≠ implementation ≠ presentation)
- **Signal:** one place both defines a concept and decides how it is shown or executed; the same concept shown differently with its definition restated each time.
- **Move:** the owner defines the concept and its conditions; each concrete maps it to a treatment. Example: a state "low history" (condition, threshold) versus each chart's treatment (warn, reduce, replace); raw vs clean vs view-ready data; policy vs mechanism in code.
- **Risk:** introducing indirection with no decision behind it; make sure at least two concretes really choose differently.

# Safety: change structure, never behaviour or meaning

## Before and while changing

The checkpoint and the baseline are taken in Steps 0–1 and each change follows the loop of Step 6. What is specific to safety:
- Never refactor on top of uncommitted work you did not make. Pre-existing failures are recorded in the baseline, not blamed on you.
- Note the **public surface** first: exported names, documented URLs and anchors, CLI flags, config keys, serialized shapes, error messages.
- A correct refactoring **moves** literals to their owner. `verify.py` reports `LOST` (a literal that now exists nowhere) and
  `ADDED` (a new one). Each must be explained (a renamed constant, a deliberate new label) or undone.

## Checks by artifact kind

| kind | verify |
|---|---|
| **code** | all call sites updated (the type-checker or compiler where there is one, then a text search); **dynamic uses** (string-built keys, reflection, dependency injection by name, templates); identical outputs for representative inputs; error messages and exception types; ordering; evaluation order and short-circuiting; values captured by closures and default values shared between calls (mutable defaults exist in some languages); serialization and field order; public exports kept (thin alias if needed); performance on hot paths; concurrency and lifecycle |
| **docs** | **every concrete links its owner and every such link resolves** (`verify.py refs` and the link check); meaning preserved (every fact still has a home: the inventory shows none lost); anchors and heading ids unchanged or redirected; **inbound links** (internal and external) still resolve; examples still runnable; versioned or translated copies handled; search keywords still findable |
| **config** | merge and precedence semantics (do arrays replace or concatenate?); per-environment differences preserved; secrets not moved to shared files; the effective (resolved) config is identical before and after |
| **styles** | cascade, specificity and **order**; theme and state variants; the computed values are equal (compare rendered output where possible) |
| **SQL / migrations** | never edit an applied migration; extract shared SQL only in new, additive changes; compare query results |
| **tests** | assertions not weakened; each test still fails for the reason it should |
| **generated / vendored / lockfiles / licences** | do not touch; fix the generator or the source instead |

## No-go list (record as Tier 3 unless the user explicitly asks)

Generated code · vendored/third-party code · lockfiles · applied migrations · licence and legal text · security-sensitive
duplication that is intentionally separate (auth checks, crypto parameters) · hot paths where indirection costs measurably ·
duplicated public contracts that clients depend on · test code where clarity beats DRY · anything you cannot verify.

## When there are no tests

Say so. Then: limit yourself to Tier 1 moves whose equivalence is evident (pure extraction with identical arguments, constant
extraction with the same value, doc references that carry the same text); lean on the type-checker, the link check and the
literal inventory; add a **characterization check** where cheap (capture current outputs for sample inputs, compare after);
list every Tier 2 item for the user instead of applying it. If even that is not enough to be confident, stop at the report.

## Rollback

Each item is a separate commit (or a separate backup step) so it can be reverted alone. If `compare` regresses and the cause
is not obvious within one attempt to fix it, revert the item. Never "fix forward" through several failing items.

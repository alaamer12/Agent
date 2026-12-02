# Reading the Request Between the Lines

An intent hypothesis is a claim about **what the user actually needs**. It is the other half of this skill: causal hypotheses explain observed behavior, intent hypotheses explain the request. Both are claims precise enough to be wrong, and both are approved before work starts.

A hypothesis is not "I did not understand you." It is:

> "I think your request means that [precise professional interpretation]."

It makes implicit expectations, constraints, and engineering judgment explicit so the user can confirm, correct, or reject it.

## Clarify before interpreting

Before writing any intent hypothesis, check the request for wording that cannot be interpreted professionally yet:

- slang or highly informal phrasing whose meaning is unclear;
- overloaded or undefined terms ("make it fast", "make it nice", "handle the scale", "do it the right way");
- contradictory, incomplete, or two-readings-each-way statements;
- a key noun that names a different thing in this project than in common usage.

If any of these is present: stop, ask short precise questions, wait for the answer, and do not invent interpretations while the language itself is unclear. A question is cheaper than a wrong plan. If the request is already clear enough, skip the gate.

Do not turn every ambiguity into a question. Ask only what changes scope, risk, cost, or irreversibility; resolve routine wording from the project's own vocabulary and evidence.

## The stance

A professional does not take the request at face value. Treat every prompt as incomplete and ask:

1. What is the user really trying to achieve?
2. What breaks, or becomes expensive, if this is ignored?
3. What would a careful reviewer complain about later?
4. What constraints exist in the environment even though nobody mentioned them?
5. What future change is likely and should be anticipated now?

Those answers are the raw material for hypotheses.

## Lenses to consider

Generate at least one hypothesis per lens where it is relevant. Skip a lens only when you can say why it does not apply.

| Lens | What to surface | Typical signal |
|---|---|---|
| **Explicit** | Directly stated goals | "I need X", "add feature Y" |
| **Implicit success** | How the user will judge that it works | "good", "fast", "nice", "secure" |
| **Hidden constraints** | Time, budget, team skill, existing debt, compliance | existing stack, deadlines, legacy code |
| **Non-functional** | Performance, reliability, observability, security, operability | production-facing work |
| **Evolutionary** | What will need to change next | "MVP", "for now", "later we might" |
| **Failure and edge** | What happens when things go wrong | uploads, money, auth, concurrency, external services |
| **Ownership and boundaries** | Who owns the data and lifecycle; what is in and out of scope | multi-module or multi-service systems |
| **Human factors** | Developer experience, onboarding, debuggability | code other people will maintain |

## Phrasing an interpretation

Weak, too literal: "The user asked for concurrent uploads, so we allow concurrent uploads."

Strong, between the lines: "The user asked for concurrent uploads. In practice that also requires independent progress tracking, cancellation isolation, bounded resource use, and compatibility with the existing rate limiter and auth middleware. Without them the feature is unsafe under load or forces a later rewrite."

The technique:

1. **Quote the trigger.** Pull the exact words that started the thought.
2. **Name the concern.** "This is really about resource isolation / backward compatibility / graceful degradation."
3. **State the enriched requirement.** Turn the concern into a concrete, testable expectation.
4. **Anchor it.** Point at local evidence (path, config, existing pattern) or a primary external source.
5. **Surface the assumption.** List what you are assuming so the user can correct it.
6. **Leave an open question.** Never pretend certainty.

## Worked card

```markdown
# Intent Hypothesis 02 — Backward compatibility with existing clients

## Request
"No direct statement; inferred from a public API and the request to improve the upload endpoint."

## Interpretation
Any change to the upload endpoint must stay compatible with the published API contract used by current mobile and web clients. Additive optional fields are acceptable; removing or renaming fields is not. Success and error response shapes stay stable unless a versioned migration is planned.

## Evidence
- Local: `docs/api/v1/uploads.md` (published contract); in-repo client SDKs calling the endpoint.
- Assumption: the current API is treated as stable; a major version bump is not desired.

## Falsifier
The user confirms breaking changes are acceptable, or the endpoint is documented as private and unreleased.

## Open question
Is there an existing deprecation or versioning policy that must be followed?
```

## Stay language-agnostic

Interpretations and plans live at the level of principles and architecture, not syntax or framework fashion:

- prefer "bounded concurrency with independent cancellation" over "use a specific async primitive";
- prefer "stable public contract with additive evolution" over "keep this language's interface identical";
- when a technology is genuinely required, present it as one option among viable alternatives and let the user decide.

## Anti-patterns

- inventing features the user never implied and no engineering concern justifies;
- jumping to a library or language construct before the requirement is clear;
- hiding uncertainty instead of listing assumptions and open questions;
- presenting a plan before the hypotheses are approved;
- treating every ambiguity as a question and stalling on wording evidence can settle.

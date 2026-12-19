---
name: hypothesis
version: 1.1.0
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: Evidence-driven hypothesis work for any problem, improvement, or plan, not just performance - correctness bugs, data quality, reliability, security behavior, UX, cost, and process questions. Use when the user states a suspected cause, asks to prove or disprove a theory, reports a symptom with no known source, asks for before/after proof, asks for a plan, roadmap, or task breakdown, or wants a change justified by evidence. Turns the request into falsifiable hypotheses - readings of what is needed and explanations of what is observed - ranks them by evidence and impact, runs the cheapest experiment that can refute each one, gates both planning and implementation on approval, and verifies with identical evidence and preserved guardrails.
when_to_use: The user says "I think it is X", "it must be the cache", "prove it", "is this the cause?", "why does this happen?", "make a plan", "planning mode", "break this down", "make X faster, cheaper, or more reliable", or asks to validate an assumption before or after a change. Use before implementing a fix whose cause is unproven, and before producing a plan or task breakdown that must survive review, in any domain and any stack. Skip when the task is fully specified with no causal question and no planning needed, or when the project's debugging skill already owns a single known defect loop.
argument-hint: "[question, symptom, theory, plan request, or improvement target]"
---

# Hypothesis

Turn a vague request, symptom, or plan into approved, falsifiable claims, then settle each one with the cheapest evidence that can decide it. The discipline is domain-neutral and stack-neutral: performance is one worked example, not the subject.

A hypothesis is a claim precise enough to be wrong. "It feels slow" is not a claim. "Each detail view issues one query per relation, so storage operations scale with relation count" is: it names a mechanism, a population, and a predicted observation.

Two kinds travel together:

- **Intent hypotheses** read the request: what the user actually needs, including the constraints they did not say.
- **Causal hypotheses** read the system: why it behaves as observed, and what would prove that wrong.

Options, domains, and examples here are illustrative, not exhaustive. Use a hybrid or unlisted approach when the evidence favors it; the project's stack, language, and conventions decide the implementation, never this skill.

## Non-negotiables

1. **Clarify before interpreting.** Vague, slang, overloaded, or contradictory wording becomes a short question, never a guess.
2. **Symptom before solution.** Observe the current state and record what "better" means before changing anything.
3. **Falsifiable or discarded.** Every hypothesis names the answer or observation that would prove it wrong.
4. **Cheapest discriminating test first.** Split competing explanations before confirming a favorite one.
5. **Evidence before opinion.** No cause from a file name, a pattern name, or a generic best practice. Require an observed mechanism.
6. **Guardrails are acceptance criteria.** Preserve output, contracts, permissions, errors, ordering, atomicity, freshness, and accessibility the change must not alter.
7. **Approve before planning or implementing.** Present interpretation, evidence, predicted result, risk, and test for each hypothesis; wait for approval.
8. **Understand before changing.** The change is the experiment, not the investigation; do not let implementation decide the conclusion.
9. **A clean sweep is a result.** If no hypothesis survives the evidence, change nothing and return the sweep record.

## Modes

The same loop serves two entry points. Decide which one you are in before step 4.

| Mode | Trigger | Evidence comes from |
|---|---|---|
| **Investigation** | A symptom, a suspected cause, a before/after claim | Observation and a discriminating experiment |
| **Planning** | "Make a plan", "break this down", "how should we build X" | The request, project grounding, and research |
| **Both** | A plan for work whose cause or shape is still guessed | Both, intent set first |

In planning mode, steps 4–6 and 10 do not apply and the plan at step 9 is the deliverable. The approval gate, the intent lenses, and the plan discipline still do.

## The loop

1. **Clarify** the wording. If a key term is vague, slang, overloaded, or contradictory, ask short precise questions and wait; do not invent a meaning while the language is unclear.
2. **Frame** the question, the user-visible or operational outcome, the allowed actions, and the non-goals.
3. **Ground** in project instructions, the documents that own the touched responsibility, runtime and tool versions, existing verification commands, and known failures.
4. **Observe** the live system: source paths, data, traces, logs, telemetry, reproductions. Record coverage and vintage; never infer a cause from a name.
5. **Research** the mechanisms involved from current official documentation or primary sources; separate what is documented, reproduced, inferred, and environment-limited.
6. **Freeze the before evidence**: same fixture, workload, environment, repetitions, and guardrails that the after run will use.
7. **Write competing hypotheses** — intent lenses and causal explanations, each with evidence, a falsifier, alternatives, and a predicted answer or observation. Rank them.
8. **Approve** the set explicitly; record amendments.
9. **Plan** the approved work: owned artifacts, phased work items, acceptance and verification per item, risks, out-of-scope, and one first action.
10. **Run the smallest experiment** that discriminates each approved hypothesis, changing one causal mechanism per slice.
11. **Review** standards and spec quality on separate axes.
12. **Verify** with the identical evidence, guardrails, failure identity, and build/test gates.
13. **Report** the verdict, the plan as executed, what stayed unchanged, what remains unproven, and the reproduction commands.

Each step has a full checklist in `references/workflow.md`. Stop at step 8 until the user approves.

## Reading the request

The professional stance is that every prompt is incomplete. For each lens — explicit, implicit success, hidden constraints, non-functional, evolutionary, failure and edge, ownership, human factors — ask what a senior engineer would need to know even though nobody said it.

State a reading as "I think your request means that …", anchored to local evidence or a primary source, with its assumptions and open questions visible. Never present a reading as certainty, and never invent features no request or engineering concern justifies.

The full technique, phrasing rules, and a worked card are in `references/intent-hypotheses.md`.

## Domains

The loop is universal; what changes is the cost class and the experiment that isolates it. A **domain pack** is a reference file that names a domain's cost classes, decisive observations, decisive experiments, and common mechanisms.

- **WHAT** a pack contains: cost classes with causally close observations, mechanism families as symptom → options → guardrails → reject-when, and the failure modes specific to that domain.
- **WHY** packs exist: the loop is cheap to remember but the observations are not obvious; a pack saves re-deriving what counts as proof in a domain.
- **MEMBERSHIP**: a pack belongs here when a domain's observations or experiments differ from every existing pack. Two domains that share the same decisive observations share one pack.
- **EXTENSION**: add `references/domains/<domain>.md` following the shape of the closest pack, list it in Routing, and keep it illustrative rather than prescriptive.

`references/domains/performance.md` is the worked pack: transfer volume, operation count, CPU, render work, and capacity. Correctness, data quality, reliability, security, UX, and process questions use the same loop and usually need no pack until their observations diverge from an existing one.

## Boundaries

- A software defect with an unknown cause: pair with the project's debugging skill (`dbug`). It owns the defect loop; this skill owns the evidence discipline, approval gate, and cross-domain ranking when the cause spans code, data, operations, or product behavior.
- A one-question feasibility number: `spike` measures it; this skill investigates when several explanations compete, or plans when the answer must become a decision.
- Approved work large enough to split across agents: `parallelize` fans it out; the plan this skill produces is its input.
- Approved work already planned: implement the bounded slice and return for verification.

## Routing

| Need | Read |
|---|---|
| Full lifecycle, gates, and decision points | `references/workflow.md` |
| Evidence design, instrumentation, noise, and labels | `references/evidence.md` |
| Reading the request: lenses, phrasing, worked card | `references/intent-hypotheses.md` |
| Hypothesis cards, ranking, approval, plan, artifacts, change control | `references/hypothesis-and-plan.md` |
| Tests, review axes, verification ladder, failure identity | `references/review-and-verification.md` |
| Investigation report structure | `references/report.md` |
| Worked domain pack: performance | `references/domains/performance.md` |
| Copyable hypothesis card | `assets/templates/hypothesis.md` |
| Copyable implementation plan | `assets/templates/plan.md` |
| Copyable experiment record | `assets/templates/experiment-record.md` |
| Copyable investigation report | `assets/templates/investigation-report.md` |
| Worked case: bounded reading | `examples/performance-bounded-query.md` |
| Worked case: write batching and atomicity | `examples/performance-transactional-batch.md` |
| Worked case: sharing in-flight work | `examples/performance-in-flight-dedup.md` |
| Worked case: duplicate rows after a retry | `examples/correctness-duplicate-rows.md` |
| Clean sweep: proven absence of a cause | `examples/clean-sweep.md` |
| Deterministic before/after comparator | `scripts/compare_observations.py` |

Worked cases follow one shape: situation → evidence → competing hypotheses → experiment → verification → result → general lesson. A new case belongs in `examples/` when it shows a mechanism, a discriminating test, and a verdict in the same shape; name it `<domain>-<mechanism>.md`.

## Completion gate

Stop only when every approved hypothesis is supported, rejected, or explicitly deferred; the approved plan has every item accepted or explicitly re-scoped; the identical after evidence is recorded; required reviews are resolved; verification adds no new failure and preserves documented baseline failures; and the report separates deterministic results from noisy, inferred, or unmeasured claims.

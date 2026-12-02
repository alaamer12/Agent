# Hypothesis Workflow

## 0. Mode

Decide which entry point you are in before doing work:

- **Investigation** — a symptom, a suspected cause, or a before/after claim. Steps 1–7, 9, 10–13.
- **Planning** — "make a plan", "break this down", "how should we build X". Steps 1–3, 5, 7, 8, 11–13. The plan is the deliverable; steps 4, 6, 9, 10 do not apply.
- **Both** — a plan whose target or cause is still guessed. Intent set first, then causal set, then plan.

State the mode and why. Do not run an experiment the user did not ask for when the request is planning only.

## 1. Intake and authority

Capture the request verbatim. Translate it into an outcome without choosing a technique or a cause prematurely.

Record:

- the surface, journey, dataset, or process under investigation;
- the observed symptom and who is affected, or the plan's intended outcome;
- known scale, conditions, and frequency;
- allowed experiments, local services, data access, dependency changes, and git actions;
- baseline revision and environment;
- explicit non-goals.

**Wording gate.** Before any hypothesis, scan the request for slang, overloaded or undefined terms ("make it fast", "handle the scale", "do it the right way"), contradictions, and incomplete statements. If a key term cannot be interpreted professionally yet, stop, ask short precise questions, and wait. Do not invent interpretations while the language is unclear. Ask only what changes scope, risk, cost, or irreversibility.

Ask only decisions that change scope, risk, or irreversibility. Do not ask the user to choose routine internals that evidence can decide.

## 2. Project grounding

Read the project's instructions and the documents that own the touched responsibility. Prefer current source and configuration over stale prose.

Establish:

- runtime, toolchain, and package manager;
- framework and storage versions;
- existing test, lint, and build commands;
- data-access, caching, and integration contracts;
- authorization and transaction boundaries;
- known baseline failures;
- existing conventions, helpers, and naming the plan must respect.

Run the existing fast verification lane before changes when practical. A red baseline is usable only when its failures are named and later compared by identity.

## 3. Observation and census

For every supplied corpus, dataset, or log set, record:

- identity and version;
- size: files, bytes, records, and time span;
- composition and arrangement;
- what was read closely, skimmed, or skipped;
- vintage and evidence for that date;
- contradictions and missing evidence.

For the live system, trace concrete paths from the real entry point to the observed effect:

- caller or user entry;
- validation and authorization;
- service, data, and integration boundaries;
- serial and parallel dependencies;
- state changes and invalidation;
- teardown and failure behavior.

Do not infer a cause from a file name, a component name, or a generic best practice. Require a live path and an observable difference.

## 4. Research

Use current official documentation or primary sources for the exact mechanisms involved. Record the source version and access date. When the documentation describes a newer version than the project pins, verify version-sensitive behavior locally.

Separate:

- **source-reported:** the documentation describes the mechanism;
- **reproduced:** the project harness observed it;
- **inferred:** the mechanism plausibly transfers but is not yet observed;
- **environment-limited:** the harness cannot prove it.

Research explains why a mechanism works, its preconditions, and its failure costs. It does not prescribe a library or architecture the project has not chosen. When several approaches are viable, present the options with their trade-offs instead of silently picking one.

## 5. Before evidence

Freeze the scenario before observing:

- same input, fixture, and cardinality;
- same environment and runtime;
- same warm-up, repetitions, and sampling;
- same output digest and guardrails;
- same failure injection.

Instrument the narrowest boundary that exposes the causal difference. Prefer real collaborators; substitute only external, slow, or nondeterministic boundaries.

Capture deterministic observations first: counts, sizes, identities, statuses, digests, ordering, and invariants. Use duration, rates, and profiles as secondary evidence with a stated protocol. See `references/evidence.md`.

## 6. Hypothesis generation

Write two sets when the request needs both:

**Intent set.** What the user actually needs, including constraints they did not state. Use the lenses — explicit, implicit success, hidden constraints, non-functional, evolutionary, failure and edge, ownership, human factors — and phrase each as "I think your request means that …". Technique and worked card: `references/intent-hypotheses.md`.

**Causal set.** Why the system behaves as observed. Each claim names a mechanism, a population, and a predicted observation; each carries the observation that would falsify it.

For every card, use `assets/templates/hypothesis.md`:

- request quote, symptom, or both;
- interpretation or causal claim;
- local and research evidence;
- the falsifier;
- before observation (causal cards);
- proposed experiment or change and alternatives;
- guardrails;
- acceptance criteria;
- open questions and stated assumptions.

Rank by decisive evidence, impact, confidence, architectural fit, blast radius, and cost. Do not pad the set with generic improvements that lack live evidence. If two hypotheses predict the same observation, merge them or find the experiment that separates them.

## 7. Approval gate

Present every hypothesis in a numbered summary. Ask for approval, rejection, or amendment.

Do not implement or plan before approval. Record the approved scope and any policy choices, such as freshness, partial failure, or compatibility.

## 8. Plan

Only after approval, map the approved set to a plan. Use `assets/templates/plan.md`:

- each approved hypothesis mapped to work items;
- phases ordered by dependency and risk, highest risk first;
- per item: deliverable, acceptance condition, verification command;
- risks with impact and mitigation;
- explicit out-of-scope items;
- rollback condition, or why it is not applicable;
- one concrete first action.

Keep the plan inside the approved hypotheses. If shared helpers or constants are needed, give each one owner. If a work item cannot be traced to an approved hypothesis, either it is out of scope or the set needs an amendment through step 7.

When the work spans more than one sitting, keep the trail in `.hypothesis/` as described in `references/hypothesis-and-plan.md`. Ask before deleting it.

## 9. Experiment and implementation

Implement the smallest complete change that tests the approved hypothesis, following the plan.

- Change one causal mechanism per slice.
- Preserve public behavior unless an approved hypothesis changes it.
- Reuse existing helpers, conventions, and constants.
- Keep authorization, validation, transaction, and cache ownership explicit.
- Prefer a regression test that fails on the old behavior before the change; otherwise include it and prove its discrimination.
- Avoid unrelated cleanup in the same slice.

If the experiment refutes the hypothesis, stop, record it, and return to step 6. Do not keep a change because it seems plausible after the evidence said otherwise.

When multiple independent slices exist, give each disjoint write ownership and keep integration with the main agent.

## 10. Review

Review on two separate axes:

- **Standards:** repository rules, contracts, golden rules, and code smells.
- **Spec and quality:** requirement fidelity, correctness, readability, architecture, security, performance, and accessibility where relevant.

Do not merge the axes into one ranked list. Resolve every required finding or record an explicit deferral with an owner, reason, and tracking artifact.

## 11. After verification

Run the identical evidence and compare:

- deterministic observations;
- noisy observations with their protocol;
- output and status equality;
- failure identity;
- authorization and freshness behavior;
- relevant tests, static gates, and production builds;
- every plan acceptance criterion.

A hypothesis is supported only when its predicted observation appears and every guardrail holds. A favorable average with a deterministic regression is a failure. A deterministic win with noisy secondary evidence can pass when the noise was not the acceptance criterion.

## 12. Report

Write a report that includes:

- the question and approved scope;
- approach and evidence base;
- before/after table;
- per-hypothesis causality and verdict;
- the plan as executed, including deviations;
- what changed and what did not;
- verification commands and results;
- review findings and resolutions;
- limitations and non-claims;
- future opportunities;
- branch suggestion and git state.

Keep raw evidence and reproduction commands linked from the report. See `references/report.md`.

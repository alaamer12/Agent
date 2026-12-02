# Investigation Report

Use `assets/templates/investigation-report.md` as a lean default. Add depth when it explains causality, risk, or reproduction.

## Required content

- question, outcome, and approved scope;
- approach and evidence base;
- before/after table;
- per-hypothesis explanation and verdict;
- the plan as executed, including deviations and their reasons;
- verification commands and results;
- review findings and resolutions;
- limitations and non-claims;
- future opportunities;
- branch suggestion and git state.

## Evidence presentation

Separate:

- deterministic observations: counts, shapes, identities, statuses;
- noisy observations with protocol and dispersion;
- source-reported mechanisms;
- inferred transfers;
- environment-limited claims.

Do not blend them into one confidence score.

## Causality

For each change, explain:

1. the observed cost or wrong behavior;
2. the root mechanism and the evidence that named it;
3. the smallest change or experiment;
4. why the predicted observation should appear;
5. which guardrails prove behavior stayed correct;
6. what remains unexplained or expensive.

## Rejections

Report hypotheses that the evidence rejected and the observation that rejected them. A rejected hypothesis narrows the search space and is part of the result.

## Non-claims

State what the work did not prove or change. Examples:

- no production traffic or load test;
- no field or user-study measurement;
- no cache invalidation redesign;
- no public contract change;
- no unrelated baseline repair;
- no typecheck or deployment when prohibited.

## Future work

List only opportunities supported by evidence. For each, name the trigger, the observation to watch, the main risk, and why it was deferred.

## Reproduction

Provide exact commands, fixture paths, and dataset identifiers. Keep raw outputs linked from the report.

## Voice

Be direct and technical. Prefer tables for comparisons, short paragraphs for causality, and bullets for guardrails. Avoid celebratory language and unsupported superlatives.

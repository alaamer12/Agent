# Review and Verification

## Regression tests

Read the new tests before reviewing the implementation. Tests reveal the intended contract and whether they would fail on the old behavior. Prefer writing them first; if they arrive with the change, prove their discrimination explicitly.

Prefer:

- boundary and failure cases;
- real collaborators at the owning layer;
- deterministic counters, identities, and digests;
- deferred primitives for concurrency and cancellation;
- fixed-cardinality fixtures for scaling claims.

Avoid mirror tests that only repeat implementation structure. Use the project's test framework, naming, and fixtures; this skill does not prescribe a language or runner.

## Plan review

Before reviewing code, review the plan against the approved set:

- every approved hypothesis maps to at least one work item;
- every work item has an acceptance condition and a verification command;
- no work item is untraceable to an approval;
- out-of-scope items are explicit;
- risk mitigations have owners or triggers;
- the first action is concrete.

## Two review axes

### Standards

Check:

- repository instructions and golden rules;
- architectural ownership;
- type and error boundaries;
- security and privacy;
- test vocabulary and fixtures;
- duplicated code and magic values;
- unrelated scope.

### Spec and quality

Check:

- every approved requirement;
- output and error equality;
- edge cases and races;
- readability and simplicity;
- architecture and dependency direction;
- security;
- behavior at larger cardinality or under load.

Keep findings from the two axes separate. Label required, optional, and informational findings.

## Verification ladder

Run the lightest proof that answers the hypothesis, then broaden:

1. focused unit or integration test;
2. contract or adapter test;
3. integration with real storage or service;
4. full relevant test lane;
5. static, type, and architecture gates;
6. production build;
7. end-to-end or browser journey when user-visible behavior changed;
8. field or load test only when explicitly required.

Respect project instructions about typecheck, servers, credentials, and destructive actions.

## Failure-set comparison

Compare failures by identity before and after. Equal counts can hide a removed baseline failure and a new regression.

Record:

- added failures;
- removed failures;
- changed failure messages;
- environment-only failures;
- known red baseline.

A change passes only when it adds no failure and preserves every guardrail.

## Builds

Compile the affected production surfaces. A test pass does not prove the production bundle, manifest, native target, or deployment artifact.

Do not run a command that violates the project's standing instructions merely to satisfy a generic checklist.

## Review resolution

For every required finding:

- fix it and rerun the affected proof;
- or record an explicit deferral with owner, reason, and tracking artifact.

Do not close review with unresolved required findings.

## Final self-check

- identical after evidence;
- the predicted observation appeared, or the hypothesis is marked rejected;
- every plan acceptance criterion is met or explicitly re-scoped;
- noisy claims properly labeled;
- output and errors unchanged;
- authorization and freshness unchanged;
- cancellation and teardown unchanged;
- builds pass;
- failure set did not grow;
- report states limitations and non-claims.

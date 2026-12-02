# Hypothesis and Plan Authoring

## Two kinds of hypothesis

| Kind | Claim about | Confirmed or rejected by |
|---|---|---|
| **Intent** | What the user actually needs | The user, at the approval gate |
| **Causal** | Why the system behaves as observed | Evidence from a discriminating experiment |

Most requests need both: an intent set that fixes the target, and a causal set that explains the gap. Use a single set only when the other kind is already settled and you can say what settled it.

Intent hypotheses are covered in `references/intent-hypotheses.md`. Causal hypotheses need an observed mechanism, a population, and a predicted observation.

## Hypothesis card

Use `assets/templates/hypothesis.md`. A strong card contains:

- the request quote, precise paraphrase, or observed symptom;
- an enriched professional interpretation (intent) or a causal claim (evidence);
- a one-sentence claim naming the mechanism or need and the population it applies to;
- local evidence with file/line, dataset, trace, or command;
- research with version and access date, when research matters;
- a falsifier: the observation or answer that would prove the claim wrong;
- the before observation, for causal cards;
- the proposed experiment or change and its alternatives;
- guardrails and failure modes;
- acceptance criteria;
- open questions.

Keep implementation detail out of the interpretation unless the user already chose the stack. State the principle first; the stack adapts.

## Quality checklist

Before presenting, each card must pass:

- [ ] Traceable to the original request, the observed symptom, or a stated engineering necessity.
- [ ] Richer than the raw statement, without inventing unrelated features.
- [ ] Language-agnostic and technology-neutral unless the project already chose a stack.
- [ ] Evidence section non-empty (local, research, or observed behavior).
- [ ] Assumptions listed explicitly.
- [ ] A real falsifier, not a restatement of the claim.
- [ ] Open questions honest; uncertainty is not hidden.

## Competing explanations

Write more than one candidate whenever the evidence allows it, including the boring ones: stale data, a retry, a permission difference, a deploy skew, a misread metric.

- Merge hypotheses that predict the same observation and the same test.
- Keep alternatives that differ in where the cause lives, because they change who owns the fix.
- Rank by information gained per unit of cost: the experiment that splits the most hypotheses first.

A single hypothesis is acceptable when the evidence already excludes the alternatives; say which alternatives were excluded and by what.

## Ranking

Rank by:

1. decisive evidence already in hand;
2. user or operational impact;
3. confidence from live observation;
4. architectural fit;
5. blast radius and reversibility;
6. experiment and verification cost.

Do not select a candidate solely because it is a familiar best practice.

## Approval summary

Present every hypothesis in one numbered list. For each, show:

- the claim and what would falsify it;
- before observation (causal) or the assumed need (intent);
- proposed experiment or change;
- predicted result;
- main risk;
- verification.

Ask the user to approve all, approve a subset, or amend the set. Record the answer. Planning and implementation both wait for this gate.

## Plan

Produce a plan only after approval. Map each approved hypothesis to:

- owned files or artifacts;
- work items in dependency order, highest risk or foundational first;
- deliverables;
- acceptance criteria per item;
- verification commands;
- rollback condition;
- explicit out-of-scope items.

Use `assets/templates/plan.md`. Keep unrelated cleanup out of the plan. If a shared helper or constant is needed, give it one owner.

Phases are a dependency statement, not a calendar. Three phases usually suffice: foundation and highest risk, core implementation, hardening and observability. Add or drop phases to match the real dependency graph.

The first action in the plan is one concrete step, not a summary sentence.

## Working artifacts

When the work spans more than one sitting, or the user asked for a plan, keep the trail in `.hypothesis/` at the project root:

```
.hypothesis/
├── request.md            # the original prompt, unedited
├── context.md            # grounded facts: versions, commands, constraints
├── hypotheses/           # 01-intent-*.md, 02-causal-*.md
├── evidence/             # before/after records, raw outputs
└── plan.md               # written only after approval
```

This folder is optional. After the work is delivered, ask whether to keep it for traceability or delete it; never delete it unasked.

## Change control

When a hypothesis is amended:

- update its card;
- re-present only when scope, risk, or public behavior changes;
- append the decision and its evidence to the plan history;
- never silently broaden the approved set.

When an experiment refutes a hypothesis, record the rejection with the observation that did it. A rejected hypothesis is a completed work item, not a failure to hide.

## Empty hypothesis set

If evidence shows no meaningful cause or cost, return the sweep record and change nothing. This is a complete result, not a failed investigation.

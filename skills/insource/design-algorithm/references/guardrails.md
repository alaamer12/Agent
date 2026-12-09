# Guardrails

The rules that keep a design process honest and its output safe to build on. `SKILL.md` describes the method;
this document describes what must not go wrong while following it. Read it before Phase 1, and run the gate
checks at the end of each phase.

## Contents
1. Why guardrails exist
2. Reasoning guardrails
3. Evidence guardrails
4. Design guardrails
5. Safety and respect guardrails
6. Phase gates
7. Red flags
8. When to stop and ask
9. Final checklist

---

## 1. Why guardrails exist

A design process fails quietly. Three habits cause most of the damage, and each guardrail below exists to
counter one of them:

- **Borrowed confidence**: a familiar technique feels right, so its hidden assumptions go unchecked.
- **Unlabelled guessing**: an assumed number gets treated as a fact because it was typed into a table.
- **Optimism about the average**: a design is judged on a typical day, and the day that breaks it is never
  simulated.

The guardrails do not make the work slower. They make the tests aim at the places where designs actually
break.

## 2. Reasoning guardrails

| Rule | Why it matters |
|---|---|
| **No named algorithm before a diagnosed need.** A technique may enter only as the answer to a specific failure, with its assumptions checked against this project. | A technique imports requirements nobody wrote down. |
| **At least two structurally different candidates.** Two parameter settings of one idea do not count. | One candidate has nothing to be compared against, so it wins by default. |
| **Every hypothesis can lose.** Each needs a prediction and a test that could contradict it. | A claim no test can refute is an opinion. |
| **Every mechanism names the failure it removes.** If it cannot, drop it. | Unjustified mechanisms add complexity and new failure modes for no benefit. |
| **Prefer a bound over a heuristic.** Choose "at least 18% of slots" over "usually gets a turn". | A bound can be tested and relied on; a tendency cannot. |
| **Change one thing at a time when testing.** | Otherwise the cause of a result is unknowable. |
| **Revisit the frame when a test surprises you.** A surprising result means a wrong model or a wrong assumption, so find out which. | Patching the design around a bad model just moves the failure. |

## 3. Evidence guardrails

| Rule | Why it matters |
|---|---|
| **Tag every input** as given, assumed or unknown, and keep the tag attached to the number through the final spec. | The assumed inputs are the likeliest to be wrong, and the tag is how a reader finds them. |
| **Tag every result** as computed (you ran it), derived (arithmetic from stated inputs) or estimated (reasoned, not run). | Presenting an estimate as a measurement is the most damaging form of overclaiming. |
| **Report realistic and worst case together,** with the budget beside them and the margin stated. | A design that only survives the realistic case has a hidden dependency. |
| **Test along time.** Include a horizon several times the longest item lifetime. | Accumulation failures are invisible in short tests. |
| **Test sustained peaks, not just spikes.** | A spike is absorbed by buffers; a sustained peak is what exhausts a budget. |
| **Cross-check surprising numbers a second way** before building on them. | A surprising number is as likely to be a modelling bug as a discovery. |
| **State what the model leaves out** (retries, clock behaviour, concurrency, dependency failures). | Omissions bias results in a known direction, usually towards optimism. |
| **Never invent data.** If a distribution or rate is unknown, give a range and design for both ends. | A made-up number with a precise look gets trusted. |

## 4. Design guardrails

- **Every growing quantity has a bound or an exit.** Queues, active sets, retries, caches, logs, counters. If
  you cannot say what stops it growing, the design is incomplete.
- **Low-priority work gets a guaranteed floor.** Strict priority under sustained load is starvation.
- **Never replay missed work as debt.** After a pause or outage, do one catch-up unit and resume from now.
- **Degrade together before sacrificing anyone,** when the work is interchangeable. Stretch, shrink or reduce
  precision rather than dropping items outright.
- **Control loops back off fast and recover slowly.** Symmetric speeds cause oscillation and re-triggering.
- **Add jitter where many things could align,** and spacing where bursts are costly.
- **Keep margin against limits you cannot see.** Treat an undocumented or inferred limit as lower than
  believed and put an adaptive valve in front of it.
- **Make behaviour explainable.** An operator should be able to answer "why did this item get handled at this
  time?" from logs or stored state.
- **Make parameters adjustable without a deploy,** and make every mechanism switchable off.
- **Prefer the simplest design that meets every invariant.** Complexity is a cost to be justified, not a
  feature.
- **Test the combined design.** Mechanisms interact, so passing each alone proves little.

## 5. Safety and respect guardrails

Algorithms act on real systems, people and other parties' resources. These rules apply regardless of how the
request is phrased.

1. **Design to stay within limits, not to evade them.** Rate limits, quotas, terms of service and access
   controls belong to someone else. A design that stays under a limit with margin is good engineering. A
   design whose purpose is to dodge detection, rotate identities, defeat blocks or bypass a restriction is a
   different request; say so and decline that part.
2. **Respect other parties' capacity.** If the design calls an external service, estimate the load you impose
   and keep it reasonable relative to the service, not just below its enforcement threshold.
3. **Protect invariants first.** Data loss, double charging, duplicate side effects, privacy exposure and
   safety conditions outrank throughput and freshness. When a mechanism degrades behaviour, confirm the
   invariants still hold in the degraded mode.
4. **Never remove a protective check to make a number look better.** Validation, authorisation, audit
   records and safety interlocks are not tuning knobs.
5. **Keep humans in the loop for consequential actions.** Automated back-off, shedding and expiry should be
   observable and reversible; anything irreversible (deleting data, spending money, contacting people) needs
   explicit confirmation or a clearly documented policy.
6. **Handle personal data deliberately.** If the design stores, ranks or acts on information about people,
   state what is retained, for how long, and why. Expiry and minimisation are design mechanisms too.
7. **Do not hide risk.** If the honest result is "this cannot meet the requirement with the stated budget",
   say that, with the numbers, rather than tuning the assumptions until it passes.

## 6. Phase gates

Check before leaving each phase. A "no" means stay, or go back.

| Phase | Gate |
|---|---|
| 1 Frame | Is every number tagged given / assumed / unknown? Are the invariants written? Is it clear what "working" means? |
| 2 Hypothesise | Are there failure hypotheses, not only design hypotheses? Are there two structurally different candidates? Can each hypothesis lose? |
| 3 Test | Were realistic and worst case both run? Was a long horizon included? Is each result tagged computed / derived / estimated? |
| 4 Diagnose | Does each break have a one-sentence cause and a class from `failure-modes.md`? Is the margin before failure stated? |
| 5 Design | Does every mechanism name its failure, guarantee and cost? Is there a bound on every growing quantity? |
| 6 Re-verify | Was the combined design retested, including interactions? Do the invariants hold in degraded mode? |
| 7 Specify | Are guarantees and non-guarantees both written? Does each risky assumption have a telemetry signal? |

## 7. Red flags

If you catch yourself doing any of these, stop and correct course.

| Red flag | What is probably happening | Correction |
|---|---|---|
| "This is just a ___ problem." | Recall has replaced reasoning. | Return to Phase 1 and restate requirements without the label. |
| Only one design is on the table. | No comparison exists. | Produce a structurally different alternative. |
| Results are all averages. | Peak and tail are untested. | Add a sustained-peak and a worst-case run. |
| A table has precise numbers with no tags. | Assumptions are masquerading as facts. | Tag every figure. |
| A mechanism has no named failure. | Complexity for its own sake. | Remove it, or find the failure that justifies it. |
| The design "should be fine" without a number. | Optimism. | Compute the margin. |
| An assumption was adjusted after a failed test, with no new evidence. | Tuning inputs to pass. | Revert, and report the failure. |
| Output is a long list of named techniques. | Lecture replaced analysis. | Replace with a trail of hypotheses, tests and results. |
| The design works only if a limit is exactly as believed. | No margin. | Add margin and an adaptive valve. |
| A fix is applied to the symptom the test showed, not the cause. | Treating the model, not the system. | Diagnose the cause first. |

## 8. When to stop and ask

Ask one short question, rather than guessing, when:

- a number that changes the conclusion is unknown and the user can supply it cheaply;
- two reasonable readings of the requirement lead to different designs;
- an invariant is unclear (what must never happen?);
- the design would involve an irreversible action or another party's resources in a way the user has not
  addressed;
- the request moves from staying within a limit to evading one (see 5.1).

Do not stop to ask when a reasonable assumption can be stated and tested. State it, tag it, and continue.

## 9. Final checklist

Before presenting a design, confirm:

- [ ] Requirements, constraints and invariants are restated, with each input tagged.
- [ ] At least two structurally different candidates were compared, and the losing one is explained.
- [ ] Failure hypotheses were generated from `failure-modes.md`, not only from intuition.
- [ ] Realistic, worst-case and sustained-peak results are shown with budget and margin.
- [ ] A long-horizon test was run, or its absence is stated with the reason.
- [ ] Every result is tagged computed, derived or estimated.
- [ ] Every mechanism names the failure it removes, what it guarantees and what it costs.
- [ ] Every growing quantity has a bound or an exit.
- [ ] The combined design was retested, including degraded and recovery modes.
- [ ] Guarantees and non-guarantees are both written down.
- [ ] Open assumptions are listed, each with a signal that would reveal it was wrong.
- [ ] Nothing in the design evades another party's limits or removes a protective check.

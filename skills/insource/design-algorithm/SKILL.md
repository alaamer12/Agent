---
name: design-algorithm
state: stable
last_updated_at: 2026/12/17
description: Design a bespoke algorithm, scheduler, policy or control mechanism for one specific project by reasoning from its requirements instead of recalling a textbook answer. The agent sets aside "this looks like X", states hypotheses, tests them with arithmetic and simulation, finds where the design breaks, then designs fixes with explicit guarantees. Use this skill whenever the user asks to design, plan, invent or tune an algorithm or mechanism for their own workload - scheduling, polling or refresh cadence, rate limiting, prioritisation, queueing, batching, caching or eviction policy, retry and backoff, load shedding, ranking, allocation, sync strategies - or says things like "how should this behave under load", "will this starve", "how do I avoid this collapsing at scale", "design the logic for...". Also use it when a first-draft design needs stress-testing. Do NOT use it for implementing a well-known algorithm (sorting, searching, graph traversal) or for pure code review.
specialized: none

---

# Design Algorithm

Most algorithm failures are not coding errors. They are design errors that were invisible on day one: a schedule that is fine for a week and collapses in a month, a priority rule that starves everything below it, a retry policy that turns a short outage into a long one. Reaching for a familiar named algorithm makes this worse, because the name arrives with assumptions the project may not satisfy.

So this skill replaces *recall* with *reasoning*. The method is: state what must be true, guess boldly, try to break the guess with numbers, and only then build mechanisms for whatever broke.

## The stance: blank slate, then earn every mechanism

Before designing anything, deliberately set aside "this is a priority queue problem" or "this is token bucket". Those are conclusions, and you do not have the evidence for a conclusion yet. A named technique may enter the design later, but only as the answer to a failure the tests actually showed, and with its assumptions checked against this project. Why this matters: a borrowed solution quietly imports requirements nobody wrote down.

The loop has seven phases. Do them in order the first time; loop back whenever a test teaches you something. Read `references/guardrails.md` first: it lists the rules that keep the process honest (tagging assumptions, never presenting an estimate as a measurement, staying within other parties' limits) and a gate to pass at the end of each phase.

### Phase 1 - Frame: what must be true?

Write down, in plain words and numbers:

- **Purpose and success metric**: what does "working" look like, and who or what is harmed by failure?
- **Workload**: arrival rates, burstiness, how long things live, what fraction ever finish or exit.
- **Resources and limits**: budgets, quotas, throttles, capacity, cost per unit of work. Distinguish hard limits (breaking them has consequences) from soft targets.
- **Invariants**: things that must never happen (data loss, double processing, exceeding a limit).
- **Unknowns**: tag every number as **given**, **assumed**, or **unknown**. The assumed ones are where the design is most likely to be wrong, so you will come back to them.

If a number that changes the answer is unknown and cheap to ask for, ask the user one short question. If it is unknowable, carry it as a range and design for both ends.

### Phase 2 - Hypothesise: make guesses that can lose

Write 3 to 8 numbered hypotheses. Each has a **claim**, a **prediction** (a number or observable behaviour), and a **test** that could prove it wrong. Include two kinds:

- *Design hypotheses*: "A schedule where interval grows with age keeps load under the budget."
- *Failure hypotheses*: "If nothing ever retires, load grows without bound." "During a burst, the high-priority lane consumes everything and lower lanes freeze."

Failure hypotheses are the valuable ones. Walk `references/failure-modes.md` to generate them, because intuition tends to cover only the failures you have already seen.

Propose at least two structurally different candidate designs, not one design with two parameter settings. A single candidate has nothing to be compared against.

### Phase 3 - Test: cheapest decisive evidence first

Escalate only as far as needed (`references/modeling-toolkit.md` has the details):

1. **Back-of-envelope**: Little's Law, utilisation, rates in matching units. Often settles a hypothesis in a minute.
2. **Executable model**: write a small throwaway model and run it, following the structure in `references/modeling-toolkit.md`. Do not trust mental arithmetic for anything with a decay curve, a queue, or a time horizon.
3. **Sweeps and adversaries**: vary one input at a time, then try the worst realistic input, then a hostile one.

Always report **realistic and worst-case side by side**. A design that only survives the realistic case has an unstated dependency on an assumption. Always test along the **time axis** (day one, steady state, long horizon) because accumulation is invisible to short tests.

State plainly what was computed and what was estimated. Never present an unrun estimate as a measured result.

### Phase 4 - Diagnose: where, and why

For each hypothesis, record: held, broke, or inconclusive. For every break, name the cause in one sentence and classify it using `references/failure-modes.md`. A design that "mostly works" has not been diagnosed; find the specific condition under which it stops working and the margin before that point.

### Phase 5 - Design: a mechanism for each failure, with a guarantee

For each diagnosed failure, choose a mechanism and state **what it guarantees and what it costs**. Prefer mechanisms with a provable bound over heuristics that usually help. Rules of thumb that survive across domains:

- **Every piece of growing state needs a bound or an exit.** If something can accumulate, say what stops it.
- **Guarantee a floor for low-priority work** rather than relying on priority order to eventually get to it. Strict priority plus sustained load equals starvation.
- **Never replay missed work as debt.** After an outage, do one catch-up unit and resume the normal cadence from now. Replayed backlogs turn a bad hour into a permanent snowball.
- **Degrade everyone slightly before sacrificing anyone completely**, when the work is interchangeable. Stretch intervals, shrink batches, lower precision.
- **Make age or lateness part of the ordering** so nothing can sit at the bottom forever.
- **Add jitter** wherever many things could line up on the same clock tick.
- **Put a safety valve in front of any external limit** you do not fully control, and make it adaptive: back off fast, recover slowly.

Compare candidates on the same tests and pick the simplest one that meets every invariant. Complexity is a cost; each mechanism you add must be justified by a failure it removes.

Then consider every factor that applies, whatever it is. Use this as a prompt, not a filter: time horizon, load shape, faults and restarts, fairness, cost, staleness or freshness, correctness under concurrency, observability, operability by a tired human, and what happens when an assumption is wrong. If the project has a factor not on this list, it goes in.

### Phase 6 - Re-verify the whole design

Run the Phase 3 tests again against the combined design, not each mechanism alone. Mechanisms interact: a pressure valve that stretches intervals also changes steady-state load, and a hard expiry changes what survival curve you should assume. Confirm the invariants hold, the original failures are gone, and no new failure was introduced. If something broke, return to Phase 4.

### Phase 7 - Specify

Deliver the design in the shape of `references/spec-template.md`: requirements restated, the chosen design and why alternatives lost, the parameters with their derivations, the numbers from the tests, the guarantees and non-guarantees, telemetry to detect that an assumption has failed, and the assumptions still open. Write code only if asked, and then in the user's stack; the spec itself should be language-neutral.

## Calibrating effort

Match depth to stakes. A small internal job needs Phases 1, 3 and 5 in a few paragraphs. Something that runs unattended against a shared or limited resource, or that is expensive to change later, deserves the full loop with a real simulation. If the user says "just vibe with me", compress the narration but keep the hypotheses and at least one numeric test; the tests are the part that catches the expensive mistakes.

## What the output should feel like

A short, honest trail of reasoning the user can audit: what you assumed, what you predicted, what the numbers said, what broke, and why the final design is shaped the way it is. Not a lecture on named algorithms. If a hypothesis was wrong, say so; that is the method working.

## References

| File | Read when |
|---|---|
| `references/guardrails.md` | Before Phase 1, and at each phase gate; also before presenting the design |
| `references/failure-modes.md` | Phase 2 (generating failure hypotheses) and Phase 4 (classifying breaks) |
| `references/modeling-toolkit.md` | Phase 3, before writing any model |
| `references/spec-template.md` | Phase 7 |
| `examples/worked-example-polling-scheduler.md` | When you want to see the full loop applied end to end |

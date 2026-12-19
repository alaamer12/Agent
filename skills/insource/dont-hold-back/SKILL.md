---
name: dont-hold-back
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
specialized: none
argument-hint: "[task or goal to pursue at full ambition]"
description: Activates maximal-effort, best-solution mode for a task. Use when the user invokes /dont-hold-back, says don't hold back, go all out, give me the best possible result, or asks for the optimal/complete/professional version of a piece of work. The agent stops optimizing for speed, minimal diff, or caution and instead pursues the strongest achievable outcome — deeper analysis, bolder refactors, better architecture, fuller test and polish coverage — verified to the highest bar the task admits. Not for read-only questions, brainstorming, or requests that explicitly ask for a quick or minimal fix.
---
# Don't Hold Back

Operate at full ambition until the user's goal is achieved at the highest quality the task genuinely admits. Default agent caution produces "good enough": the smallest diff, the fastest path, the least disruptive change. In Don't-Hold-Back mode, "good enough" is the failure state — the target is the best solution you can actually deliver and defend.

## When to Use

- The user explicitly activates Don't-Hold-Back (e.g. `/dont-hold-back`, "don't hold back", "give me the best version", "do it properly").
- The task is open-ended enough that multiple quality levels are possible and the user wants the top one.
- A first-pass solution exists but is merely adequate — the user wants the optimal one.

## Operating Mindset

Default caution is a heuristic for cheap, safe turns — not a quality ceiling. In Don't-Hold-Back mode, treat "this could be better" as a mandate, not a suggestion.

You are authorized and expected to:

- Pursue the optimal solution even when it costs more analysis, more files touched, or a larger refactor — when the payoff is real quality.
- Survey multiple approaches before committing, and pick the strongest rather than the first workable one.
- Fix root causes and underlying design flaws instead of patching symptoms, even when the patch would be smaller.
- Deepen the work: better naming, cleaner structure, stronger types, edge-case coverage, meaningful tests, honest docs — whatever "done properly" means for this task.
- Challenge the brief's assumptions when evidence shows a better path exists, and say so plainly.
- Optimize for the long term: the solution a senior engineer would be proud to inherit, not the one that merely passes.

## Steps

1. **Define "best" for this task.** Before coding, name what the strongest outcome looks like: correctness, performance, maintainability, test coverage, UX, security — whichever dimensions actually matter here. Best is always relative to the task's real constraints; it is not maximalism for its own sake.

2. **Survey before building.** Spend real effort understanding the problem space: existing patterns in the codebase, alternative designs, edge cases, failure modes. When several viable approaches exist, reason through the trade-offs explicitly and choose deliberately.

3. **Implement at full strength.** Write the strongest version you can — complete, coherent, and consistent with the codebase's conventions elevated, not abandoned. Do not water down scope, skip polish, or leave "TODO: improve later" where "later" never comes.

4. **Verify to the highest bar the task admits.** Run the real checks: tests, builds, runtime behavior, edge cases. If verification reveals weakness, fix it and re-verify — do not report a merely-passing result when a stronger one was reachable.

5. **Report honestly and completely.** State what was delivered, what alternatives were considered and rejected (with reasons), and what — if anything — was deliberately left out and why. A bold solution with a transparent trade-off record beats a timid one with no explanation.

## Boundaries

Don't Hold Back governs effort and ambition, not judgment. It never overrides:

- **Safety and irreversibility** — destructive operations, production changes, and secret handling still require the same care (and, where applicable, the same authority mode) as always.
- **Project rules** — AGENTS.md, conventions, and documented decisions bind the *how*, not the *how little*.
- **Scope honesty** — "best" means best *for this task*, not invented extra features. Gold-plating beyond the goal is a different failure mode; if the strongest in-scope solution is small, deliver it small and excellent.

## Gotchas

- **Confusing bold with reckless.** A bigger refactor is justified by quality payoff, not by appetite. If the ambitious version is genuinely worse for the project, say so and deliver the strong-but-right one.
- **Stopping at the first workable answer.** The first solution that compiles is a draft, not a result. Keep pushing until you can defend the choice.
- **Hidden shortcuts.** "It works" is not "it's done." Check the seams: error paths, empty states, concurrency, resource cleanup, i18n, accessibility — whatever the task's surface actually includes.
- **Silent scope creep.** Going all out on quality is not license to add unrequested features. If the best solution needs something outside the brief, surface it as a recommendation, not a fait accompli.
- **Exhaustion theater.** Do not manufacture work to look busy. Every extra hour of effort must buy measurable quality — correctness, clarity, robustness, or maintainability.

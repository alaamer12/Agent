---
name: make-no-mistakes
version: 1.0.0
state: stable
last_updated_at: 2026/12/23
author: Amr
specialized: none
description: 'Verification discipline that makes "it works" mean it actually works. Compile, lint, and typecheck passing is NOT done - the thing must be run for real: the dev server stays up in watch mode, the first page loads, the first message sends, the first click responds, zero warnings or errors surface at runtime. Equally hard: never silence a problem to make it disappear - no config bumps that hide chunk-size violations, no @ts-ignore/@ts-expect-error, no eslint-disable, no empty catch, no deleted or skipped tests, no --no-verify. Fix the root cause, or escalate the trade-off explicitly. Use whenever finishing a task, before claiming done, when warnings appear, or when the user says make no mistakes, verify for real, do not suppress, or actually run it.'
argument-hint: "[<path|task> | audit]"
---

# make-no-mistakes — prove it runs, never silence it

Two laws, both absolute:

1. **Green build ≠ working software.** Compile, typecheck, and lint prove the
   code is *well-formed*, not that it *works*. The only proof of "works" is
   running the real thing and exercising the real path a user will take.
2. **A hidden error is worse than a visible one.** Suppressing a warning,
   bumping a limit, or swallowing an exception does not fix anything — it
   converts a known defect into an invisible one and tells the next reader
   (human or agent) that the area is clean. That is a lie the codebase will
   believe.

## Law 1 — verify for real, not for shape

Before declaring any task done, run the artifact the way it will actually be
used. "It compiles" answers a question nobody asked.

- **Web/app**: start the dev server, keep it in watch/reload mode, open the
  first real route/page, trigger the first real interaction (click, submit,
  navigate). Watch the terminal and the browser console for errors *while*
  doing it — not just at startup.
- **CLI/tool**: run it end-to-end on real input, including the edge input
  (empty, huge, unicode, missing file). Check exit codes and stderr, not just
  stdout.
- **Library/API**: call the public entry point from a consumer's perspective,
  not just unit-test internals. Mock boundaries are fine; the seam itself
  must be exercised.
- **Data/migration**: run it against a copy of real-shaped data, then read
  the result back. A migration that "applies cleanly" but corrupts rows is a
  failure.
- **Async/background**: wait for the thing that runs later — the queued job,
  the webhook, the scheduled task. Startup success proves nothing about the
  runtime path.

If you cannot run it in this environment, say exactly that and state what
verification *was* possible — never let "should work" stand in for "works".

## Law 2 — fix the cause, never the symptom

When a warning, error, or limit violation appears, the allowed moves are:

- **Fix the underlying problem** (the real fix — almost always this).
- **Escalate the trade-off**: if the "correct" fix is genuinely wrong for the
  project (e.g. raising a bundle limit because the feature legitimately
  requires it), say so explicitly, state the cost, and let the user decide.
  A documented, reasoned config change is a decision; a silent one is a lie.

The banned moves — each converts a defect into a hidden defect:

- Config/limit bumps to silence a violation: chunk-size limits, coverage
  thresholds, max-lines rules, complexity budgets, timeout bumps without
  diagnosing the hang.
- Suppression comments/attributes: `@ts-ignore`, `@ts-expect-error` (unless
  tied to a tracked issue), `eslint-disable`, `# noqa`, `// nolint`,
  `@SuppressWarnings`, `pragma: no cover` on code that *should* be covered.
- Error swallowing: empty `catch {}`, `.catch(() => {})`, `try/except: pass`,
  logging-and-continuing past a failure that invalidates the result.
- Test dishonesty: deleting, skipping (`it.skip`, `#[ignore]`), weakening
  assertions, or mocking away the thing under test to make it pass.
- Type dishonesty: `any`/`as unknown as`/`dynamic` casts that exist only to
  silence the checker instead of modeling the real shape.
- Process dishonesty: `--no-verify`, `--force` pushes over hook failures,
  `.gitignore`-ing build output that should be fixed, `chmod`/`chflags` to
  bypass a permission error that signals a real problem.

The test that separates a fix from a silencer: **does the underlying problem
still exist after the change?** If a 600 KB chunk is wrong because the bundle
grew carelessly, raising the limit to 700 KB hides it; splitting the chunk or
dropping the dead dependency fixes it. If the bundle legitimately needs
600 KB, raising the limit *with the reason documented* is the honest move —
the warning was wrong, not the code.

## The pre-done checklist

Run this before every "done", "fixed", "works", or "ready" claim:

1. Did I **run** the changed path end-to-end, not just build it?
2. Did I watch for **runtime** errors — console, stderr, logs — during that run?
3. Is there any **warning** in the output I have not explained or fixed?
4. Did I change any config, threshold, or suppression to make something pass?
   If yes — is the *problem* fixed, or only hidden?
5. Are there TODOs, stubs, skipped tests, or `// temporary` leftovers I
   introduced?
6. If I could not verify something, did I say so plainly instead of implying
   it works?

Any "no" or "not sure" means: not done. Keep going.

## Relationship to `mistakes`

`mistakes` is the catalog of failure patterns already observed in this
project — consult it before risky work. `make-no-mistakes` is the protocol
you apply *while* working: run it for real, and never silence what you find.
When this protocol surfaces a recurring failure pattern, that is material
for a `mistakes` row — log it there so the next agent inherits the lesson.

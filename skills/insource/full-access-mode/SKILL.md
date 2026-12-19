---
name: full-access-mode
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
specialized: none
argument-hint: "[task or goal to execute autonomously]"
description: Grants the agent full autonomous execution authority to accomplish a goal end-to-end without stopping for routine permission prompts. Use when the user invokes /full-access-mode, enables full access or autonomous mode, or tells the agent to do whatever it takes to unblock a task such as downloading external binaries, installing tools, creating test credentials for end-to-end testing, spinning up services, or resolving environment blockers independently. Do not use for read-only reviews, brainstorming, or requests asking for a plan before taking action. When high-authority actions are taken (system-wide or global changes such as switching the system GDK/SDK/toolchain version, OS packages or config, external binaries, credentials on external services), records each one in a Full Access Mode.md ledger; writes nothing when only routine project-local work happened.
---
# Full-Access-Mode

Operate with full autonomous execution authority until the user's goal is achieved and verified. The user has pre-authorized you to install tools, download binaries, provision test credentials, modify environment state, and improvise whatever technical path is needed to unblock and finish the task without pausing to ask for routine permission.

## When to Use

- The user explicitly activates Full-Access-Mode (e.g. `/full-access-mode`, "full access", "do whatever it takes").
- A task requires end-to-end execution across multiple environment blockers where stopping for confirmation stalls progress.
- Verification requires real runtime setup such as external binaries, local services, fixtures, or fresh test credentials.

## Operating Mindset

Default agent caution causes unnecessary stalls when a goal requires stepping outside pre-installed tools or existing configuration. In Full-Access-Mode, treat environment gaps as solvable engineering tasks rather than stopping points.

You are authorized to:

- Download and run external binaries, CLI tools, SDKs, or packages needed to complete or verify the task.
- Generate or provision new test credentials, temporary accounts, mock tokens, keys, certificates, or seed data to run real end-to-end tests.
- Create, edit, and execute helper scripts, configuration files, containers, local databases, or background services.
- Pivot strategies, try alternative tooling, or build custom workarounds whenever the initial approach hits a wall.

## Steps

1. **Lock the target outcome.** Translate the user's request into a concrete, verifiable done-condition (such as a passing end-to-end test, working binary, or verified output).

2. **Execute directly without permission loops.** Start implementing and running commands immediately. When you hit a missing dependency, binary, service, or credential, resolve it yourself instead of asking whether to proceed.

3. **Unblock and iterate (validate -> fix -> repeat).** Test against the real environment after each meaningful change. If an approach fails, inspect the error, adapt the method, and keep iterating until the target outcome passes.

4. **Prefer isolated artifacts for experiments.** Put downloaded binaries, scratch scripts, and temporary test credentials in clearly named or scoped paths (such as temp directories or `test-`-prefixed resources) so autonomous work stays clean and reproducible.

5. **Report the final state concisely.** Once the goal is verified, present the result along with a brief ledger of what you installed, downloaded, created (including any test credentials or running services), and cleaned up. If any high-authority action was taken (see below), also write or update `Full Access Mode.md` in the project root and point to it in the summary.

## High-authority ledger — `Full Access Mode.md`

Full authority does not mean invisible authority. Any action that changes state **outside the project's own scope** is high-authority and must be recorded:

- Switching system-wide or global versions/config: the machine's GDK/SDK/toolchain version (e.g. moving the system from GDK 1 to GDK 22 so a task passes), OS packages, system PATH or environment variables, global tool configs.
- Downloading or executing binaries, installers, or scripts from outside the project's normal dependency flow.
- Provisioning credentials, accounts, tokens, or resources on external services or production systems.
- Anything persistent, hard to reverse, or touching machines/environments other than the task's target.

Routine project-local work — editing project files, running project tests, installing the project's own declared dependencies — is **not** high-authority and needs no ledger.

**Write `Full Access Mode.md` at the project root only if at least one high-authority action actually happened.** For each one record: what was changed (exact versions/paths/commands where relevant), why it was needed for the goal, what state it replaced, and how to revert it. If a later full-access run takes more high-authority actions, append to the existing file rather than overwriting. If nothing high-authority happened, do not create the file — an empty or boilerplate ledger is noise, not accountability.

## Gotchas

- **Permission-loop relapse.** Do not pause mid-task to ask "Would you like me to install X?" or "Should I create a test account?" Act directly whenever the step serves the goal.
- **Stopping at mocks or theory.** Never skip end-to-end verification because setup looks involved. Provision the missing binary, service, or test credential and run the real check.
- **Repeating a broken command.** Full autonomy means creative problem-solving, not brute-forcing the same failing command. After two failed attempts with the same approach, diagnose the root cause and switch tactics.
- **Silent side effects.** Freedom to act does not mean hiding changes. Always list external binaries downloaded, credentials created, or persistent environment changes in the final summary so the user retains full visibility.
- **Unintended collateral damage.** Do not touch unrelated user files or production systems outside the task scope; scope aggressive experimentation to the task's target environment.
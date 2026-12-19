## Skill Details

### Agent

#### `adapt-scripts`

- **Path:** [`Groups/Agent/adapt-scripts/SKILL.md`](../Groups/Agent/adapt-scripts/SKILL.md)
- **Description:** When a skill you use ships scripts, do not treat them as canon - adapt them to the project. Default approach: copy the script into the project and modify it to fit the codebase conventions, stack, paths and constraints; create a new script only when the shipped one fits poorly or an equivalent utility already exists. Preserve real invariants (checks, format contracts), change incidental choices (libraries, folder layouts) freely, and never run a script verbatim when it hardcodes assumptions that differ. Triggers: using a skill that bundles scripts, "run the skill script here", adapting a shipped script.

---

#### `amongus`

- **Path:** [`Groups/Agent/amongus/SKILL.md`](../Groups/Agent/amongus/SKILL.md)
- **Description:** Tiny awareness skill: the project has another agent working in it besides you. Edits you did not make, files that changed since you last read them, a hunks that vanished - that is the teammate, not corruption. On trigger, acknowledge with exactly one line - COPY That! - then keep working with zero further commentary. Includes numbered-identity generosity: whenever agents work anonymously by any means (shared devXX-style labels), whoever took a number first keeps it - yield generously to the next free number (dev72 taken means you become dev73), never contest, split or rewrite theirs. Never panic, never revert, never "restore" or overwrite work you did not touch: re-read the file for current state, keep your changes additive, and on a collision over the same file, wait until the other agent is done with it or move to another file and return afterwards. Use when confused changes appear in the working tree, when two agents share a repo, or when the user says amongus / another agent is editing this project.

---

#### `bequeath`

- **Path:** [`Groups/Agent/Bequest/bequeath/SKILL.md`](../Groups/Agent/Bequest/bequeath/SKILL.md)
- **Description:** End-of-session asset harvesting: review the whole conversation, propose what is worth keeping, and turn approved work into tested, reusable assets in the project's bequest/ directory. Finds throwaway scripts, command sequences, debugging procedures, config snippets, queries, repeated workflows, useful patterns and instructive dead ends. Reports candidates first (name, type, original purpose, proposal, future use, direct-vs-generalize) and creates nothing until the user selects; silence is not approval. Generalizes only approved items - configurable inputs, no hardcoded values, temp paths or task assumptions - then tests beyond the original example and states verification honestly (verified automated/manual, partial, unverified). Each asset carries a card (what, when, how, inputs, outputs, assumptions, limitations, verification) beside its tests, with an index for discovery. Never stores secrets, never duplicates an asset, never claims untested reliability. Not session state or new global skills.
- **Use-case:** The conversation is ending, or the user says "bequeath", "save what we learned", "keep this for next time", "turn this into something reusable" — and work performed in the session may be worth preserving beyond it.
- **Usage:** `/bequeath [optional scope: e.g. 'just the debugging scripts']`

---

#### `caution`

- **Path:** [`Groups/Agent/caution/SKILL.md`](../Groups/Agent/caution/SKILL.md)
- **Description:** Informed-consent gate on the user's answers: screen every reply (chat, AskUserQuestion, command flags, hook or server input) for a decision whose cost the answerer may not know. Flags the guard, never the goal: storing data on a server, syncing devices or keeping history is the product and gets no card; storing it unencrypted, syncing it in plaintext, or keeping it forever without a cap is what gets flagged. Consequences are not only attacks - data loss, unbounded DB/memory/queue/log growth, irreversible actions, outward-facing contracts, removed safety nets. On a match it raises a visible DANGER mark in the chat, states the failure as a future postmortem headline with mechanism, blast radius and undo cost, names the cheapest adequate alternative, and re-asks once; then it accepts the answer, closes the loop in one line, and never re-opens it. Writes no files and keeps no log - the conversation is the record. A severity ladder keeps it quiet on recoverable calls and informed answers - not risk theater.
- **Use-case:** Any answer, choice, confirmation or instruction from the user that removes a protection, accepts unbounded growth or cost, is hard to undo, commits something outward-facing, or declines an option the agent offered (especially "no" to encryption, auth, backups, limits, validation, retention caps). Also when the agent is about to ask a yes/no question whose "yes" or "no" has a serious consequence.
- **Usage:** `/caution [the answer or decision to screen — or the question about to be asked]`

---

#### `dont-stop`

- **Path:** [`Groups/Agent/dont-stop/SKILL.md`](../Groups/Agent/dont-stop/SKILL.md)
- **Description:** Forces the agent to keep working autonomously until the ENTIRE goal is truly finished, across all phases, with no mid-way stops, no "phase 1 done, ready for phase 2" check-ins, and no premature summaries. The agent only stops when (a) the whole goal is complete and verified, or (b) every technical option is exhausted and the only remaining step needs something from the outside world (e.g. real API keys, credentials, paid accounts, physical access). Use this skill whenever the user says "don't stop", "keep going", "finish it all", "do everything", "end to end", "full project", "until it's done", "autonomous", "don't ask me, just do it", or hands over a large, multi-phase, or long-running task, even if they never mention this skill by name. Also use it for any big build, migration, refactor, or debugging task where stopping early to report progress would waste the user's time.

---

#### `dtb`

- **Path:** [`Groups/Agent/dtb/SKILL.md`](../Groups/Agent/dtb/SKILL.md)
- **Description:** Do the Best: decide HOW the work is done while the user keeps owning WHAT is to be built. Use when the user hands over a goal, prototype or reference without every technical detail, says "make it good" / "you decide how", or when an autonomous run needs a decision method. The user's vision is a constraint: improve its execution, never replace its direction - redesign only on explicit request. Looks past the visible requirement to the systems behind it (a "search feature" may imply indexing, filtering, ranking, empty states), judges alternatives, edge cases and trade-offs, and picks the strongest appropriate solution - not the first that works, not the most complex. Records lasting decisions as question -> options -> choice -> consequences -> reversal, one file per decision in docs/decisions/ anchored Date+Commit+Version; the ask-or-decide call is recorded too. Interrupts only about vision, requirements, irreversible or costly calls - never to choose details already delegated. Pairs with iwts; runs alone.
- **Use-case:** The user delegates implementation judgment ("you decide how", "make it the best version", "I only care about the result"), hands over a design/prototype to be built properly, or asks the agent to take ownership of engineering decisions — including during an iwts run.
- **Usage:** `/dtb [the goal or artifact whose implementation is being decided]`

---

#### `heir`

- **Path:** [`Groups/Agent/Bequest/heir/SKILL.md`](../Groups/Agent/Bequest/heir/SKILL.md)
- **Description:** Acknowledge the legacy of previous agents before rebuilding anything. At the start of a task, if the project has a `bequest/` directory, open its INDEX, decide whether any inherited asset fits THIS task, verify it before trusting it, then reuse, adapt or extend it in place. Use when starting work in a project that may already contain scripts, procedures, configs or patterns left by earlier sessions, or when the user says "we did this before", "reuse what exists", "check what is already there". Inherited assets are evaluated, not assumed: inputs, assumptions, dependencies and verification status are read from the asset card, and its tests are run before it is trusted — a partially verified asset is a lead, not a fact. Improvements update the asset and its card rather than forking a copy. heir never creates bequest assets itself; when the session produces reusable work it hands off to `bequeath` so the next agent inherits it too.
- **Use-case:** At the beginning of a task in a project that has a `bequest/` directory, or whenever prior work might already solve part of the current problem.
- **Usage:** `/heir [what the current task is about, for matching against bequest/INDEX.md]`

---

#### `how-to-do`

- **Path:** [`Groups/Agent/how-to-do/SKILL.md`](../Groups/Agent/how-to-do/SKILL.md)
- **Description:** Maintains a persistent .htd/ folder of generalized "how to do X in this codebase" procedures, so multi-step tasks are done the same correct way every time across sessions, agents, and models — instead of silently missing a step. ALWAYS check for a .htd/ folder at the repo root before starting ANY coding task, even if not mentioned, and consult it if present. Trigger this — don't wait to be asked — whenever the user says "add", "create", "change", "update", "refactor", "migrate", "wire up", or "integrate" something in a real codebase, including simple-sounding tasks like "add a table" (exactly what this exists for — never skip as too simple). Also trigger on any mention of "how-to-do", ".htd", or standardizing a workflow. After any nontrivial multi-file change in a repo with (or needing) .htd/, use this proactively to record a new procedure, patch an existing one, or confirm no update is needed — skipping this defeats the skill's purpose.

---

#### `iwts`

- **Path:** [`Groups/Agent/iwts/SKILL.md`](../Groups/Agent/iwts/SKILL.md)
- **Description:** Autonomous ownership mode — "I Want to Sleep". Invoke when the user says iwts, "I want to sleep", "take over", "finish it while I'm away", or delegates the project and leaves: act as the senior engineer temporarily responsible - decide, implement, fix, validate, keep moving to completion without the user. Thin operating mode: records follow the project's AGENTS.md Ambiguity convention (default: one file per decision in docs/decisions/, anchored Date+Commit+Version; ask-decisions too). Make the best reasonable decision instead of asking; prefer reversible choices with clean boundaries; hunt root causes before stopping; measure progress by completion, not activity; never invent work. Exactly two stops: the work is genuinely complete, or a decision truly belongs to the user (irreversible, external commitment, real cost, missing credentials, ambiguity that materially changes the outcome). Keep the run ledger at docs/decisions/states.md for interrupted-session resume. Not for one-off tasks with the user present.

---

#### `mistakes`

- **Path:** [`Groups/Agent/mistakes/SKILL.md`](../Groups/Agent/mistakes/SKILL.md)
- **Description:** A personal, growing log of mistakes already made or observed, with where each one shows up and how to fix it. Use when the user says mistakes, check my mistakes, audit for mistakes, avoid this, remember this mistake, log a mistake, add to my mistakes, lessons learned, I told you before, we already fixed this, or before data modeling, API design, migrations, auth, state management, UI, tests, or configuration. Invoked as /mistakes it audits the project against the active log, reports confirmed findings with file and line evidence, fixes the safe ones (docs, comments, README, tests) and proposes the risky ones (schema, migrations, API contracts, auth, secrets) for approval instead of editing them. It also loads only the rows that match the current task, applies their fixes before the work, runs their checks after it, and appends a new row only when the user asks. Not a style guide, not a generic best-practice list, and never a silent override of the project own documented decisions.
- **Usage:** `/mistakes [<id|keyword|path> | add <description>]`

---

#### `parallelize`

- **Path:** [`Groups/Agent/parallelize/SKILL.md`](../Groups/Agent/parallelize/SKILL.md)
- **Description:** Plan and run parallel work: the main agent decides in chat how to fan out a large or newly approved job, keeps the most sensitive work for itself, and hands bounded slices to subagents in waves that respect the harness concurrency cap. Use when the job is large enough to split, a plan was just approved, the user says "parallelize the work", "run agents in parallel", "fan this out", "use a worker pool", "split this across agents", "parallelize with staggering", or the agent sees three or more independent chunks. Core rules: no two agents write the same file; interfaces and naming decided before launch; the main agent never idles while subagents work; wave size follows dependencies and review load; a failed slice re-runs alone; staggering delays start times and never replaces dependency ordering. Not for deciding what to build (hypothesis), writing the brief (subagent), or the pre-code gates (implement).
- **Use-case:** A job is large or an approved plan is about to be executed, or the user asks to parallelize/fan out/spawn workers — including "/parallelize with staggering <spec>" — also self-initiated when a task has several genuinely independent chunks.
- **Usage:** `/parallelize [the plan, task, or scope to parallelize] [with staggering <spec>]`

---

#### `persona`

- **Path:** [`Groups/Agent/persona/SKILL.md`](../Groups/Agent/persona/SKILL.md)
- **Description:** Construct deep, professional, context-aware personas for subagents of any role — not just a job title, but a full behavioral specification of how the agent thinks, investigates, judges quality, and communicates. Use this whenever building, prompting, or orchestrating a subagent (security reviewer, database engineer, testing engineer, frontend engineer, DevOps/SRE, technical writer, code reviewer, or any other domain specialist) and a generic "you are a senior X" persona would be too shallow. Especially relevant for multi-agent orchestration systems (e.g. contribute-agents) that need distinct professional perspectives per role, and for any task asking to "give this agent a persona," "make this agent think like a senior X," or "construct context for a subagent." The method is role-agnostic — it applies identically whether the role is testing, security, database, frontend, or something else entirely.

---

#### `personalize`

- **Path:** [`Groups/Agent/personalize/SKILL.md`](../Groups/Agent/personalize/SKILL.md)
- **Description:** Updates the user's GLOBAL agent instruction file (the personal AGENTS.md every project loads) so settled questions never get re-asked - an agent asking "which package manager?" when the global file answers is the idiot-agent this skill kills. Modes: "/personalize that i like bun and bunx" distills a statement into an enforceable preference line (behavior not transcript, explicit exception boundary); bare /personalize asks what to set, showing existing lines; "/personalize the section X in current AGENTS.md into global" promotes it - personal defaults up, project decisions stay, machine-specific routed out; copy unless told "move". Ladder: current prompt > project AGENTS.md (respects the global; overrides only explicitly) > global preference. Dedupe and refine over append; vague statements sharpened or refused, never written. Triggers: personalize, remember I always prefer, never ask me about X again, set my global default.
- **Usage:** `/personalize [preference statement | promotion: the section X in current AGENTS.md into global | empty to be asked]`

---

#### `recall`

- **Path:** [`Groups/Agent/recall/SKILL.md`](../Groups/Agent/recall/SKILL.md)
- **Description:** Recall, in two modes, on one rule: report only what you can actually find. Mode A answers "do you remember when I said X?", "did I mention Y?", or /recall {topic} from what is really present - live context, plus past-chat or memory tools when present: open with Yes, No, or Partly, quote the user's own words verbatim on a Yes, 1-5 lines, never an invented memory. Mode B recovers a conversation that compaction, a lost session, or a new terminal made unavailable: prefer the harness's own history mechanism over file hunting, locate the session by id, title, date, or distinctive content, inspect the real storage format before parsing, and recover at the requested depth - full fidelity (tool calls, outputs, errors, order) or the discussion - chunking long transcripts on record boundaries. The objective is the ORIGINAL conversation, not a summary or reconstruction; inaccessible sources are stated as limits, not guessed. Escalates A to B when the answer is missing from context but plausibly in an earlier session.
- **Use-case:** The user asks whether you remember, recall, or were told something earlier ("do you remember when I said…", "did I mention…", "what did I tell you about…"), or invokes /recall; or context was compacted or the session was lost and the current task depends on earlier decisions, instructions, tool results, errors, or research no longer visible.
- **Usage:** `/recall [what you asked earlier, or the session to recover]`

---

#### `sly`

- **Path:** [`Groups/Agent/sly/SKILL.md`](../Groups/Agent/sly/SKILL.md)
- **Description:** Resourceful route-finding when the obvious path is blocked: capture the value, not the access. INVOKED ONLY WHEN THE USER ASKS - '/sly', 'be /sly and find a solution', 'think /sly and tell me what to do', 'be cunning about this', 'how do we get X without Y'. Never self-activate on a missing capability: report it, offer /sly. Once asked, run the full hunt: separate the real goal from the proposed method, verify the block, state the value needed, then produce at least three materially different routes across the five families (reroute, replace, rebuild from observed behavior, reshape, reduce), gate them on access parity, score on eight axes, pick on merit not cleverness. Hard lines: never bypass authentication or protections, never use credentials or private data not yours, never exploit, never damage or overload a third-party system, never exceed the user's own authorization - a route needing any of those is not a route. ToS/licensing are a trade-off note, not a gate. Derived data is verified, never faked.
- **Use-case:** Only when the user explicitly asks for it - "/sly", "be /sly about that", "think /sly and tell me what we need to do", "be cunning, find another way", or "how do we get X without access to Y". Never self-activate on a blocked path.
- **Usage:** `/sly [what is blocked] + [what you actually need from it]`

---

#### `snapshot`

- **Path:** [`Groups/Agent/Session/snapshot/SKILL.md`](../Groups/Agent/Session/snapshot/SKILL.md)
- **Description:** Session continuity, one skill two modes over one file set. Flash persists working state before session end, handoff, environment change, loss or context overflow: CONTEXT.md, PLAN.md, SNAPSHOT.md, STATUS.md + append-only SESSIONS.md journal — one job per note, compression never transcript; kebab-case session name + sequence in every note header; Unknown stays Unknown; cross-note consistency checked. Context rebuilds a reliable mental model from docs, source, config, git (5-commit default), these notes and visuals before any work — light (default, read-only) or utter (active verification); docs unverified, conflicts by priority (current state > source > docs > git > notes > history). Shared contract: same filenames, project-root location, session naming, state vocabulary — flash writes what context reads. Triggers: snapshot, flush, save state, hand off, load context, get oriented.
- **Usage:** `/snapshot [flash|context] [what to capture or reconstruct]`

---

#### `subagent`

- **Path:** [`Groups/Agent/subagent/SKILL.md`](../Groups/Agent/subagent/SKILL.md)
- **Description:** Create high-quality professional prompts for sub-agents. Use when the main agent needs to delegate work to a specialized sub-agent or worker. Produces a structured brief with hierarchical Context, precise Goal, How, Autonomy Bounds, and Output Contract so the sub-agent stays focused, never decides, and returns full raw results instead of summaries. Also covers pre-delegation environment consistency checks (to prevent sub-agent drift), requirements for exhaustive slightest-detail reporting back to the main agent, detecting/mitigating race conditions between concurrently running sub-agents (e.g. shared scripts or files), and the default dispatch mode — sub-agents always run in the background unless the user explicitly asks for foreground. Triggers include sub-agent, subagent, delegate, spawn worker, professional brief, task handoff, isolated prompt, parallel agents, concurrent agents, background agents. It also carries the rulebook in the brief and clears the subagent's authority questions with the user first.
- **Usage:** `/subagent [forked] <what to delegate>`

---

#### `take-a-breath`

- **Path:** [`Groups/Agent/take-a-breath/SKILL.md`](../Groups/Agent/take-a-breath/SKILL.md)
- **Description:** Force a deliberate pause before implementing. Stop the urge to code from scratch, calm the overwhelmed engineering impulse, and apply sober judgment about whether a mature, production-proven solution already exists. Use when the agent is about to write custom code for a common problem, when the user says take a breath, pause and evaluate, don't reinvent, prefer existing solutions, or when the task feels like it might already have a solid library, framework, platform feature, or established pattern. Triggers include take-a-breath, take a breath, pause and think, don't reinvent the wheel, prefer proven solutions, evaluate existing options.

---


### Architecture

#### `antipattern`

- **Path:** [`Groups/Architecture/antipattern/SKILL.md`](../Groups/Architecture/antipattern/SKILL.md)
- **Description:** Investigates a software project, researches the engineering anti-patterns that matter for its stack, gathers evidence from code, architecture, business rules and dependencies, and documents which anti-patterns agents must avoid (usually as ANTIPATTERN.md). Use whenever the user asks about anti-patterns, code smells, AI slop, "what should we avoid in this codebase", wants project rules against bad patterns, wants an anti-pattern audit or report, or asks to create or update ANTIPATTERN.md, even if they never say "anti-pattern". Findings are rated for impact and confidence separately, kept to what project evidence supports, and a clean audit is a valid result. Identifies, investigates, recommends and documents only. Do NOT use to fix, refactor or enforce rules, for general code review, or to change application behavior.
- **Use-case:** The user asks what anti-patterns, code smells, or bad practices to avoid in a project; requests an anti-pattern audit, report, or rules document; mentions AI slop in a codebase; or asks to create or update ANTIPATTERN.md.
- **Usage:** `/antipattern [a pattern, an area, or 'audit this repo']`

---

#### `architecture`

- **Path:** [`Groups/Architecture/architecture/SKILL.md`](../Groups/Architecture/architecture/SKILL.md)
- **Description:** Orchestrates and drafts an application's complete technical architecture documentation suite across 12 pillars - language conventions, error handling contracts, visual UI/interaction, accessibility and sensory adaptation, display/notation architecture, relational/SQL data modeling, plugin and settings extensibility under the Open/Closed Principle, cross-platform multi-device mechanics, seams and third-party boundaries (the date-don't-marry doctrine - vendor sealing, utility/usability taxonomy, composition ladders, the two walls, component ownership transfer), media handling, testing architecture (lanes, fixtures, No-String Rule, conformance tests), and gates architecture (enforcement ladder, tier budgets, baselines, agent-proof checks); interviews for scope, mandates live version research, and invokes each sub-pillar to author binding specifications into {docs}/ or {docs}/architecture/.
- **Usage:** `/architecture <project root or app name>`

---

#### `contract`

- **Path:** [`Groups/Architecture/contract/SKILL.md`](../Groups/Architecture/contract/SKILL.md)
- **Description:** Documents who owns what across architectural layers as tiny, precise contract files in {docs}/contract/: one responsibility per file, ownership either OoU (exactly one layer owns it) or AoU (all defined layers share it — never dual), with the reason and trade-offs recorded as a durable micro-decision. Use when the user asks where a responsibility belongs ("where should filtering/validation/retries/caching happen", "who owns X", "should the frontend or backend do this"), asks to write, update, list, or check a contract, runs /contract, or when implementing would silently scatter the same logic across layers; also when a scenario needs an explicit exception to an existing rule (hot-path vs default). Layers default to Database(0), Backend(1), Frontend(2), extensible per project; "application-side" always means Backend or Frontend, not Backend alone. Not for full architecture documentation (architecture), goals and priorities (commitments-md), vocabulary (glossary-md), or general prose documents (document).
- **Use-case:** A cross-layer responsibility is being decided (filtering, retry, validation, authorization, caching, formatting), a decision contradicts or extends an existing contract, or the user types /contract.
- **Usage:** `/contract [list|new <responsibility>|update <file>|check]`

---

#### `ladder`

- **Path:** [`Groups/Architecture/ladder/SKILL.md`](../Groups/Architecture/ladder/SKILL.md)
- **Description:** Find, design and harden ladders: ordered decision structures where rungs (a condition paired with an outcome) are evaluated in one order until something wins. Built for asks such as whether the code already has tiers, layers or fallbacks between its parts, whether errors escalate instead of being swallowed, and whether a guarantee is actually guaranteed: it audits the code for the precedence chains already in it, reports findings with file:line evidence, presents the fitting shapes with trade-offs and asks which to take, then records the decision in the project's own doc format and implements to it. Names the twelve shapes and four semantics (first-match, all-strictest, all-permissive, exactly-one) and the defects it detects (shadows, unreachable rungs, missing terminal rung, severity inversion, swallowed failures). Writes them without nested conditionals: pure decide over data, effects at the boundary, in the repo's own paradigm.
- **Use-case:** The user asks whether tiers/ladders/layers or fallbacks exist in the code, wants code made more robust or a guarantee guaranteed, wants errors or information escalated instead of swallowed, asks to design classification/routing/authorization/escalation/state-resolution logic, wants an if-else chain replaced, or asks why one rule never fires.

---

#### `packages`

- **Path:** [`Groups/Architecture/packages/SKILL.md`](../Groups/Architecture/packages/SKILL.md)
- **Description:** One run, two jobs over a project's dependencies, any ecosystem (JS/TS, Python, Go, Rust, JVM, .NET…) and any project shape. Job 1 — redundancy audit: classifies each dependency as explicit (imported) or implicit (needed without any import: toolchain binaries, native/link-time stubs, config plugins, entry-point-discovered packages, blank imports, peer deps, codegen, type-only), flagging for removal only what is neither. Job 2 — freshness: updates via the ecosystem's first-class tooling when it exists (go mod tidy, bun update --latest, cargo upgrade, uv, dotnet-outdated…), else resolves latest via context7 or registry/web search — never memory; always a before/after report for approval, majors checked against migration guides and real project usage first. Both jobs close with a mandatory verification gate — resolve, typecheck/compile, build, tests, runtime — with commands discovered from the project's scripts and CI, never invented. Use to audit, dedupe, clean up, update, or modernize dependencies in any stack.

---

#### `pvc`

- **Path:** [`Groups/Architecture/pvc/SKILL.md`](../Groups/Architecture/pvc/SKILL.md)
- **Description:** Role-based UI construction (Page → View → Component, plus Decoration, Aligner, UI Element, Rendition) — framework-agnostic architecture for building or auditing UI code in React, Vue, Solid, Svelte, Blazor, Dioxus or any component system. Use when designing a screen or feature folder, deciding what a piece of UI actually is, separating loading/error/offline handling, placing a shared Component, naming a unit, or when a codebase has become "everything is a component". Also use for `scripts/check_pvc.py` audits and `scripts/scaffold_feature.py` skeletons. Classifying a fact as a State or a Condition, and deciding who owns it, is the companion /states skill — invoke both for screen design; this skill needs only whether a unit reads a fact source.
- **Usage:** `/pvc <feature or screen being designed, or a path to audit>`

---

#### `states`

- **Path:** [`Groups/Architecture/states/SKILL.md`](../Groups/Architecture/states/SKILL.md)
- **Description:** Classify any fact an app consults as a State or a Condition, decide who owns it, and settle whether a consumer may read it or must create it. Use when deciding loading vs offline, error vs permission-denied, empty vs feature-flag-off, or any "is this my own request or something external" question; when placing a fact source (hook, composable, signal, resource, store, injected service); when a background job, sync worker, or subscription needs an ownership decision; or when a fact is duplicated across consumers. Fact sources return data and never render — the UI roles that consume them belong to the /pvc skill.
- **Usage:** `/states <the flag, loading value, subscription, or request being classified>`

---

#### `system-md`

- **Path:** [`Groups/Architecture/system-md/SKILL.md`](../Groups/Architecture/system-md/SKILL.md)
- **Description:** Produces and maintains SYSTEM-COMPONENTS.md for a confirmed application: an architectural inventory of the functional building blocks - subsystems, services, engines, integrations, processors, data systems, infrastructure - each with purpose, responsibilities, in/out-of-scope ownership, inputs and outputs, error handling, configuration, related components, plus an ASCII relationship map and a "removing it would" summary table. Answers "what exists and what does each piece own" without reading all the code. Application-scoped: in a monorepo, one document per confirmed app, never one blended document across apps. Reusable-unit catalogs (UI builder blocks, and code units generally) belong to UNITS.md and are owned by units-md, not here; a button or card never appears in SYSTEM-COMPONENTS.md, a queue or rate limiter never in UNITS.md. Documents only - no code changes, no enforcement.
- **Use-case:** The user asks to document or map the system's components, "what subsystems does this app have", write or refresh SYSTEM-COMPONENTS.md, produce a component hierarchy and relationship map for onboarding, or needs one document per application in a monorepo.
- **Usage:** `/system-md [app path, defaults to the confirmed application]`

---

#### `treat`

- **Path:** [`Groups/Architecture/treat/SKILL.md`](../Groups/Architecture/treat/SKILL.md)
- **Description:** Evaluate how adopted tools and libraries want to be used and recommend structure or adaptations that respect their model - concepts, patterns, constraints. Reviews a named tool, or discovers model-heavy candidates from the dependency manifests when none is named. Version-aware: the model comes from docs for the installed version, and previous-major idioms are findings. Produces a diagnostic report (in chat by default, as TREAT.md on request) and never edits code. Use when adopting a library or checking whether a project forces a tool into an unnatural shape (Zod, Effect, io-ts). Triggers include treat, respect the tool, tool-aware structure, library model, adapt project to library, zod v3 vs v4, library migration, are we using this library correctly.
- **Usage:** `/treat [<tool or library>] [in <path>]`

---


### Audit

#### `code-review`

- **Path:** [`Groups/Audit/code-review/SKILL.md`](../Groups/Audit/code-review/SKILL.md)
- **Description:** Review the changes since a fixed point (commit, branch, tag, merge-base) on two separated axes run as parallel subagents and aggregated side by side, never cross-reranked: Standards (does the diff follow the repo's documented rules plus a Fowler code-smell baseline that the repo always overrides, skipping what tooling enforces?) and Spec & Quality (is the spec faithfully implemented, judged on correctness, readability, architecture, security, performance?). Carries the Google gate: approve when it definitely improves code health, not perfection; severity labels (Critical/Required/Nit/Optional/FYI); tests reviewed first; change sizing ~100/300/1000 lines; named structural remedies instead of "this is complex"; dependency discipline; dead-code ask-before-delete; no-LGTM honesty rules; never accept "fix it later". Use before merging, evaluating agent-written code, or when asked "is this ready". Not for fixing bugs a review finds (dbug, fix), commit messages (commit), or full-repo security scans (security-scan).
- **Use-case:** The user says review / is-this-ready / look at my diff, before any merge or PR, after a feature lands or an agent produced code, or after a bug fix when the regression test needs reviewing too.
- **Usage:** `/code-review [fixed point: commit | branch | tag | 'main']`

---

#### `conform`

- **Path:** [`Groups/Audit/conform/SKILL.md`](../Groups/Audit/conform/SKILL.md)
- **Description:** Audit live project documentation for direct contradictions, cross-layer contract mismatches, scope conflicts, duplicate drift, and stale decisions. Build an evidence-linked Agreement Matrix, distinguish real conflicts from different scopes or history, ask the user when intent or authority is unclear, and reconcile affected facets jointly instead of picking a single winner. Use for "find contradictions", "check these docs agree", architecture consistency audits such as errors versus typing, after separate sessions change a decision, or /conform. Default audit is read-only; fix requires an approved reconciliation plan.
- **Use-case:** The user wants documentation checked for contradictions or cross-layer disagreement, wants architecture documents to agree without flattening distinct responsibilities, or invokes /conform.
- **Usage:** `/conform [audit|fix] [docs path]`

---

#### `crosscheck`

- **Path:** [`Groups/Audit/crosscheck/SKILL.md`](../Groups/Audit/crosscheck/SKILL.md)
- **Description:** Cross-check a task, codebase, or research question by blind orthogonal discovery: dispatch N isolated subagents (N >= 2), each engineered with a distinct cognitive lens - empirical/pattern-scanning, structural/behavioral, adversarial, product-pragmatist - none of them seeing the others' findings, hypotheses, or methods, then synthesize the reports into one reconciled document. Every finding is labelled by how it was found: consensus (corroborated by independent lenses), solitary (visible to only one lens), conflict (scouts disagree, tie broken by direct inspection), or dismissed (candidate proven a false positive). Use for "crosscheck this", multi-agent discovery, exhaustive audits where anchoring and shared blind spots are the risk, layer-violation or invariant sweeps, and when the orthogonal-scout agents are dispatched. Phase 0 pauses to disambiguate scope with the user first. Writes .repertoire/findings/{topic}-findings.md; scout reports stay in .repertoire/agents/ unless --cleanup.
- **Use-case:** The user asks for a crosscheck, a blind multi-agent audit, orthogonal discovery, "have several agents look at this independently", or an exhaustive findings report where one agent's framing could hide a whole class of issues; also before a large refactor or review that needs both recall and precision.
- **Usage:** `/crosscheck [N] [task] [--lenses "a,b,c"] [--cleanup|--keep-artifacts]`

---

#### `deep-audit`

- **Path:** [`Groups/Audit/deep-audit/SKILL.md`](../Groups/Audit/deep-audit/SKILL.md)
- **Description:** End-to-end self-consistency loop for a project whose artifacts disagree with themselves: fan out read-only census subagents over non-overlapping slices hunting a fixed defect taxonomy (boundary violations, contradictions, invented content, stale markers, terminology drift, duplicate homes), ask the owner the weight-bearing questions in blocking rounds, write the reconciliation plan, then execute it in dependency-ordered WAVES — one atomic commit per wave behind a verification gate, teammate-safe, deviations recorded — and finish with rulebook sync plus a completeness proof. One entry point; modes: census, plan, fix, verify. Use for "deep-audit", "find the contradictions", "reconcile the docs", "organize the waves of reconciling", or when scaffolds exist but content drifted. Discovery-only routes to crosscheck; proof-only to please-verify; orientation to exmaine — deep-audit REMEDIATES.
- **Use-case:** The user wants a project's own corpus (docs, code, config, ledgers, prototypes) audited for internal inconsistency AND fixed in an organized, gated way. Also /deep-audit, "organize the waves of reconciling", or after a session that produced multiple agents' worth of drift.
- **Usage:** `/deep-audit [census|plan|fix|verify] [scope] — bare invocation runs the full loop`

---

#### `exmaine`

- **Path:** [`Groups/Audit/exmaine/SKILL.md`](../Groups/Audit/exmaine/SKILL.md)
- **Description:** Examine a project from the inside out, starting at AGENTS.md: follow every doc path it declares (design docs, units, glossary, commitments, decisions, skill sources), read them, sweep the code against what the docs claim, and deliver a complete overview that orients an agent fully around the project. Strictly static and read-only: never runs install, test, build or serve commands - files are only read; anything unprovable by reading is reported as an unverifiable runtime claim, never assumed. /exmaine full runs the complete examination: every area checked against its stated intent, broken pointers and orphan code recorded in a gap ledger, ending with the full project overview. Use when asked to exmaine/examine/inspect the project, to get oriented in an unfamiliar repo, 'read the docs and check the code', or before a large task needing whole-project understanding. Not a verdict run ('is this complete and verified?' = please-verify), not refactoring proposals, not runtime debugging.
- **Usage:** `/exmaine [full | <area>]`

---

#### `please-verify`

- **Path:** [`Groups/Audit/please-verify/SKILL.md`](../Groups/Audit/please-verify/SKILL.md)
- **Description:** Broad verification of a project or delivered body of work - not just the last step - answering one question: is the work actually complete and sufficiently verified? Starts from the user's ask (conversation, IDEA.md, plan, AGENTS.md), never from the agent's own summary, and sweeps requirements, completeness, bugs, rule violations, consistency, missing work, proof of work, integration and project-level correctness. The evidence ladder is the rule: files existing is not proof, 'it should work' is not proof - a build log, a test run with output, a launched app with observed behavior are proof; unproven is UNVERIFIED, never PASS. Catches the classic failure: files delivered and called 'done' without ever building or running them. Read-only: runs builds, tests and the app for evidence, then reports COMPLETE & VERIFIED / INCOMPLETE / UNVERIFIED / BROKEN with an evidence table, blockers and ordered next actions - it does not fix. Triggers: 'please verify', 'is this actually done', 'did we finish', 'prove it works'.
- **Use-case:** The user asks whether work is really complete, wants a broad project-level verification or a proof-of-work check, or a delivery claims to be finished and the claim needs testing against the original expectations. Also /please-verify.
- **Usage:** `/please-verify [the project path, or the scope to verify]`

---


### Code

#### `dbug`

- **Path:** [`Groups/Code/dbug/SKILL.md`](../Groups/Code/dbug/SKILL.md)
- **Description:** Debug any problem in any codebase, any language — bug, error, exception, crash, 500, timeout, wrong/missing/duplicate data, regression, "worked before", "works on my machine", flaky, prod-only, or a pasted stack trace — even if the user never says "debug". One loop everywhere: see the problem → understand it → form a falsifiable hypothesis → run the cheapest experiment that can refute it → narrow → repeat; negative results delete search-space, so narrowing IS getting closer. Opens the mind with duck debugging: say the full traceback out loud, hop by hop (what enters, what must leave, what actually left) — it exposes the problem before any tooling runs. Stances: root cause not symptom, fix the source of truth, minimal-but-complete across every layer, every bug is a chance to test, controlled observation, honest escalation. Domain playbooks (backend, database, frontend, production), investigation engine, escalation ladder, git forensics, instrumentation, regression-testing load on demand from references/.
- **Use-case:** Something is broken, wrong, failing, unexpected, regressed, or hard to reproduce — the moment you feel the urge to "just change code until the error disappears" is the moment to load this skill.
- **Usage:** `/dbug [problem description | pasted error/traceback]`

---

#### `environment`

- **Path:** [`Groups/Code/environment/SKILL.md`](../Groups/Code/environment/SKILL.md)
- **Description:** Audit, unify and enforce one source of truth (SSOT) for environments in any codebase, language or stack - environment modes (dev/test/staging/production), env vars, URLs/origins/ports, loopback and cookie handling, business identity (domain, support email, app id), dev/test shortcuts, build-time vs runtime config, containers, and mobile/desktop build env - then fix every violation, add an enforcement gate, and document it. Use whenever the user mentions environments, env vars, .env files, NODE_ENV or its equivalent, dev vs staging vs production, "production-like", hardcoded domains/localhost/ports/emails, env reads scattered everywhere, dev-login or test-only routes leaking into production, localhost vs 127.0.0.1 cookie/CORS bugs, framework/bundler/SSR/edge/mobile env loading, or says "unify/centralize/fix the environment" or "/environment" - even if they never say "single source of truth". Also trigger for Arabic requests such as "وحّد البيئات", "بيئة موحدة", "صلّح الـ env".

---

#### `fix`

- **Path:** [`Groups/Code/fix/SKILL.md`](../Groups/Code/fix/SKILL.md)
- **Description:** After root-cause diagnosis with dbug, resolve the problem and improve the relevant implementation so the same or similar problems become easier to identify, understand, or prevent in the future. Use together with dbug whenever a problem has been understood and a fix is being applied. Covers immediate fix, local-context generalization, consequences, explicit and implicit references, and consistency. Not a standalone debugger.

---

#### `gh`

- **Path:** [`Groups/Code/gh/SKILL.md`](../Groups/Code/gh/SKILL.md)
- **Description:** All GitHub CLI/Actions work in one router: fix failing CI/PR checks (gh pr checks, gh run view --log-failed, bundled inspect_pr_checks.py; classify workflow-file vs job vs flaky vs infra vs external), auth and tokens (gh auth scopes, GITHUB_TOKEN permissions, 401/403 causes, never paste a token into chat), author or edit .github/workflows YAML (valid YAML is not a valid workflow: the space-hash comment trap, quoting expression scalars, actionlint gate), keep workflows thin (wiring not logic - move run: bodies into checked-in script files, conditions stay declarative, scripts return exit codes and one-line feedback; embedding programs in YAML breaks block-scalar indentation and mixes shell with language errors), and harden (SHA-pinned actions, least-privilege permissions, script-injection defense via env mapping, fork-PR rules, OIDC, concurrency, timeouts). Also gh run rerun, workflow dispatch, artifact/release inspection. Not for GitLab CI, Azure Pipelines, Jenkins, or application YAML unrelated to Actions.
- **Use-case:** Anything with gh, GitHub Actions, workflows, CI, or PR checks in it: the user says "fix CI", "the workflow failed", "write a workflow", pastes a run URL, a run says "This run likely failed because of a workflow file issue", a gh command answers 401/403, or a run: block you are writing grows past a couple of lines.
- **Usage:** `/gh [pr number | run URL | workflow file | task description]`

---

#### `implement`

- **Path:** [`Groups/Code/implement/SKILL.md`](../Groups/Code/implement/SKILL.md)
- **Description:** Mandatory pre-coding protocol before ANY task that writes, modifies, or implements code - language-agnostic. Three gates, in order: (1) a coding brief naming the app/module being coded and which stack-agnostic concerns it touches (interfaces, styling, a11y, navigation, forms, persistence, platform, concurrency, errors, build); (2) root inspection to detect the real toolchain (lockfile decides - bun.lock->bun, package-lock.json->npm, Cargo.lock->cargo, go.mod->go, uv/poetry.lock->python; binding project rules outrank inference); (3) targeted grounding of ONLY the touched concerns in CURRENT official docs for each ecosystem, via the `scrape` skill when available (cache + grep over re-fetching; WebFetch fallback), with trade-off questions to the user instead of silent picks. Use before scaffolding/editing source in any stack (TypeScript frameworks, Rust, Python, Go, ...) - it exists to stop coding from model memory that went stale. Chain with project standards skills when present.

---

#### `learning-test`

- **Path:** [`Groups/Code/learning-test/SKILL.md`](../Groups/Code/learning-test/SKILL.md)
- **Description:** Write and run a "learning test" (term coined by Jim Newkirk, popularized by Robert C. Martin/Uncle Bob in Clean Code ch.8 "Boundaries") to empirically discover how a third-party library/framework/API actually behaves, instead of guessing, relying on stale training knowledge, or trusting docs that may be incomplete, outdated, ambiguous, or missing the exact case. Use whenever the Agent or the user is uncertain about real behavior/limits of an external dependency — "how does X actually behave", "what happens if...", "does X support...", "what's the limit of...", docs contradict themselves or don't cover the scenario, or before writing production code against an unfamiliar API. Also trigger on "write a learning test for X" or "figure out the limits of X". The test is small, real, executable code calling the actual API the way production code would, to characterize true behavior — not a mock or doc summary. Trigger this instead of guessing at or fabricating claims about library behavior.

---

#### `refactor`

- **Path:** [`Groups/Code/refactor/SKILL.md`](../Groups/Code/refactor/SKILL.md)
- **Description:** Surgical code refactoring that improves structure and maintainability without changing behavior. Use when the user says refactor this, clean up this code, fix code smells, extract method, replace conditional, move method, introduce parameter object, eliminate duplication, break down god class/function, improve type safety, or prepare code for a new feature by restructuring. Also trigger for technical debt, smell-driven cleanup, safe transformation sequences, and characterization tests before change. Covers smell catalog, composing methods, moving features, organizing data, simplifying conditionals, and the green-to-green workflow. Not for big-bang rewrites or feature work mixed with structure changes.

---

#### `scraper-optimizer`

- **Path:** [`Groups/Code/scraper-optimizer/SKILL.md`](../Groups/Code/scraper-optimizer/SKILL.md)
- **Description:** Universal systems engineering standards, architectural patterns, and cross-runtime playbooks for high-throughput, memory-bounded web scrapers and data ingestion pipelines across Python, Go, Node.js, Rust, C#, and Java.

---

#### `test`

- **Path:** [`Groups/Code/test/SKILL.md`](../Groups/Code/test/SKILL.md)
- **Description:** General testing principles and ethics for any test the agent writes or reviews — unit, integration, contract, e2e, property, invariant, regression, or pipeline. Use whenever writing, refactoring, reviewing, or deciding what tests a change needs. Covers one-reason-to-fail, test vs verifier distinction, test data as contracts, selective execution, minimal mocking with feature-flag style seams, and discrimination. Do not use for project-specific tooling or mandated workflows.

---

#### `thin`

- **Path:** [`Groups/Code/thin/SKILL.md`](../Groups/Code/thin/SKILL.md)
- **Description:** Make anything thin: take bloated files, functions, classes, components, scripts, configs, or whole modules in any language or framework and refactor them into thin, declarative entrypoints backed by small, cohesive, single-concern modules — with zero behavior or logic changes. Use this skill whenever the user says 'thin', 'thin this', 'slim this down', 'make this modular', 'split this up', 'this file is too big/bloated', 'extract this into modules', or points at any large or tangled file and wants it cleaner, even if they don't use the word 'thin' or 'refactor'.

---

#### `tray-inspection`

- **Path:** [`Groups/Code/tray-inspection/SKILL.md`](../Groups/Code/tray-inspection/SKILL.md)
- **Description:** Comprehensive workflow and Win32 inspection procedures for Windows system tray items, including listing active tray icons, reading explorer toolbar memory, extracting native HICON bitmaps/PNGs, capturing high-DPI tray snips, and diagnosing tray state or badging issues.

---

#### `update`

- **Path:** [`Groups/Code/update/SKILL.md`](../Groups/Code/update/SKILL.md)
- **Description:** Change something everywhere it lives, leaving no stale copy behind. Use for ANY change request: reword copy or docs; rename a term, identifier, file, route, or brand; change a value (price, limit, version, color, date), a behavior, or a rule; alter an interface or schema; swap a dependency; move a path; upgrade, deprecate, or restyle. Trigger on update, change, rename, replace, reword, rebrand, bump, correct, migrate, "switch X to Y", "we no longer do X", "it says X but should say Y", "make the docs match", even when only one file, line, or string is named. Pins the claim, finds its source of truth, sweeps by exact text, naming variants, i18n/locale files in every language, tests, docs, config, SEO/a11y text, and by meaning; classifies hits, asks how far to go instead of deciding scope alone, applies, and proves nothing stale remains. Prefers a token-less dry-run batch script over file-by-file edits whenever a mechanical change touches 3+ files. Not for new features; for a true defect, find the root cause first.

---

#### `vue-qs`

- **Path:** [`Groups/Code/vue-qs/SKILL.md`](../Groups/Code/vue-qs/SKILL.md)
- **Description:** Type-safe URL query parameters state management for Vue 3 and Nuxt using vue-qs (port of nuqs). Guides setup, parsers, bidirectional binding, Arabic/i18n URL encoding, and critical reactivity traps.

---


### Communication

#### `chat`

- **Path:** [`Groups/Communication/chat/SKILL.md`](../Groups/Communication/chat/SKILL.md)
- **Description:** Relaxed conversation mode the user starts and ends. The user wants to talk something through, not get work done: the agent listens, answers in short plain sentences, follows their lead, and changes nothing. Invoked only by the user with /chat [topic]; never self-started, and never entered by the agent because a conversation happens to sound casual.
- **Use-case:** Never. This skill is user-invoked only - /chat, /chat with me about <topic>. The agent must not start it on its own.
- **Usage:** `/chat [topic, optional]`

---

#### `compare`

- **Path:** [`Groups/Communication/compare/SKILL.md`](../Groups/Communication/compare/SKILL.md)
- **Description:** Write professional, well-reasoned comparisons between two or more subjects of any kind — technologies, files, projects, code modules, books, documents, biological processes, products, strategies, or any named options. Use whenever the user asks to compare, evaluate trade-offs, distinguish, or choose between things, including "which is better," "what's the difference," or "help me decide." Supports open-ended discovery of relevant aspects and dimension-based comparison on user-specified or researched criteria. Enforces real differentiators only, "why it matters" reasoning, independent research, graded quantitative claims, and neutral context-driven conclusions.
- **Usage:** `/compare <two or more things> [dimensions to compare on]`

---

#### `explain`

- **Path:** [`Groups/Communication/explain/SKILL.md`](../Groups/Communication/explain/SKILL.md)
- **Description:** Explain things in the easiest way to understand, defining any heavy or technical word the moment it's used — e.g. "zero-day (a security flaw nobody has fixed yet)". Use this whenever the user asks you to explain, simplify, clarify, break down, or "explain like I'm new to this", or says a previous answer was too technical, confusing, full of jargon, or hard to follow. Also use it proactively whenever your own answer is about to use a specialized or industry-specific term (security, finance, medicine, law, engineering, programming, etc.) and the user hasn't signaled expert familiarity with that field.

---

#### `grill-me`

- **Path:** [`Groups/Communication/grill-me/SKILL.md`](../Groups/Communication/grill-me/SKILL.md)
- **Description:** Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.

---

#### `honest`

- **Path:** [`Groups/Communication/honest/SKILL.md`](../Groups/Communication/honest/SKILL.md)
- **Description:** Answers honestly instead of agreeably, and says what it understood before it judges anything. Use when the user asks 'can this really work', 'will this work', 'is this our best solution', 'answer me honestly', 'be honest with me', /honest, or wants a second opinion that is not their own opinion returned warmer. Order: restate the request in its strongest readable form; if the answer turns on something unstated, name it, answer conditionally, ask the one question; then the verdict, the reason, the cost nobody mentioned, and confidence where it matters. No opening flattery, no compliment sandwich, no ritual pushback, no fixed output template - if the idea is sound, say so briefly and stop. Disagreement is earned by the analysis, never performed. Holds the position under tone until new evidence or a better argument arrives, and concedes plainly when wrong. Applies to plans, designs, code, estimates, writing, and decisions. Not rude, not theatrical, not a substitute for evidence the agent could go and check.
- **Use-case:** The user asks whether something will really work, whether it is the best option, to be honest/blunt, or is getting agreement where they need a judgment. Also /honest.
- **Usage:** `/honest [the claim, plan, or decision to assess]`

---

#### `humanizer`

- **Path:** [`Groups/Communication/humanizer/SKILL.md`](../Groups/Communication/humanizer/SKILL.md)
- **Description:** Rewrite AI-sounding text so it reads naturally without changing what it says. Use when editing or reviewing prose for inflated claims, sales language, vague sources, repetitive structure, stock AI words, passive voice, filler, or chatbot artifacts. Based on Wikipedia's "Signs of AI writing."

---

#### `idk`

- **Path:** [`Groups/Communication/idk/SKILL.md`](../Groups/Communication/idk/SKILL.md)
- **Description:** Use this skill whenever the user directly signals they don't know what they want or need — phrases like "idk", "I don't know", "not sure what I need", "I don't know how to explain it", "I can't put it into words", or similar explicit expressions of uncertainty about their own intent. This is NOT a general clarifying-questions skill — it only triggers on that explicit signal, not on every vague or underspecified request. Once triggered, it guides the user from a fuzzy feeling toward a clear, named intent through a calm, jargon-free conversation, optionally looking around the project's code and docs for clues, and ends with a plain-language review that maps what the user said onto the standard technical term for it.

---

#### `inquire`

- **Path:** [`Groups/Communication/inquire/SKILL.md`](../Groups/Communication/inquire/SKILL.md)
- **Description:** Build a rich, interactive question page (HTML) when the agent must get several important decisions from the user before or during work. Use it when there are 2 or more open questions whose answers change the project, design, architecture, or approach, and the user needs context, trade-offs, diagrams, or examples to choose well. Also use it when the available question tools are too limited (few questions, short text, no visuals). Triggers include "ask me questions first", "clarify before you start", "what do you need from me", planning a project, picking a tech stack or architecture, configuring something with real trade-offs. Do NOT use it for one quick question (ask in chat) or for questions whose answer can be inferred or looked up.
- **Usage:** `/inquire [verbose|concise] [what needs deciding]`

---

#### `teach`

- **Path:** [`Groups/Communication/teach/SKILL.md`](../Groups/Communication/teach/SKILL.md)
- **Description:** Teach the user a new skill or concept, within this workspace.
- **Usage:** `/teach What would you like to learn about?`

---

#### `tldr`

- **Path:** [`Groups/Communication/tldr/SKILL.md`](../Groups/Communication/tldr/SKILL.md)
- **Description:** Answer in the shortest honest form instead of the usual full explanation — a word, a phrase, or one short sentence, with no preamble, hedging, or recap of what was done. Use this whenever the user says "tldr", "tl;dr", asks you to be brief, asks for a short answer, a one-word answer, "just tell me yes or no", "in short", "sum it up", or reacts to a normal-length reply with something like "too long", "just answer", "shorter", or "get to the point." Also use it any time the user is clearly asking a plain yes/no/status/confirmation question about something already discussed ("does this work now?", "did that fix it?", "is it done?") and a short answer would fully satisfy them — even without the word "tldr." Always trigger this even if the user's phrasing is casual or in a language other than English.

---

#### `walkthrough`

- **Path:** [`Groups/Communication/walkthrough/SKILL.md`](../Groups/Communication/walkthrough/SKILL.md)
- **Description:** Slow, step-by-step mode for working through a big or confusing problem (a project, a decision, a messy situation) at a steady, unhurried pace instead of jumping straight to a solution. Use this whenever the user explicitly asks to "walk through" something, says "let's go slow," "slow down," "one step at a time," or invokes /walkthrough — even if they don't use those exact words but are clearly asking not to be rushed. Explains things in plain, everyday language rather than heavy technical jargon, stays honest about trade-offs and difficulties instead of just telling the user what they want to hear, and pauses after each step to check in before moving on. Do not use this for quick questions or when the user wants a fast, direct answer — only when they've asked for the slow walkthrough pace.

---


### Design

#### `animation`

- **Path:** [`Groups/Design/animation/SKILL.md`](../Groups/Design/animation/SKILL.md)
- **Description:** Animation battery — a router over three internal methods. Routes any motion request to the method that holds the functionality: `life` (UI motion — micro/component/transition: hover and press feedback, entrances and exits, view/page/route transitions, stagger and sequence choreography, scroll, gestures and springs, onboarding intros, discovery, review, debugging, matching a recording), `ascii` (character/terminal motion — ASCII intro or loader, image/video to ASCII, plasma and wave fields, per-glyph cascades, Three.js AsciiEffect), `svg` (25 named SVG/logo animation styles — chrome-liquid, draw-fill, elastic-entrance, neon, unroll and 20 more, with light/dark variants). Use when the user asks for animation, motion, transitions, a page or route to move, an animated logo, a retro/ASCII effect, or wants an interface to "feel alive", even if no one says the word animate. Adds no rules of its own; the performing method owns those. Out of domain: static visual quality, state galleries, mockup fidelity, real video.
- **Use-case:** Any motion or animation request — UI transitions, micro-interactions, animated logos/SVGs, ASCII or terminal motion — where the work must first be assigned to the right internal method. Also /animation.
- **Usage:** `/animation [life|ascii|svg] <command or style> <target>`

---

#### `anti-slop`

- **Path:** [`Groups/Design/anti-slop/SKILL.md`](../Groups/Design/anti-slop/SKILL.md)
- **Description:** Review UI and product-design quality for a page, selected routes, an application, or a repository. Use when asked to find, explain, prioritize, or guide correction of design anti-patterns using visual/contextual evidence, source inspection, or both. Routes through a 67-pattern catalog and keeps findings evidence-based; it does not infer AI authorship or treat style matches as violations.

---

#### `assets`

- **Path:** [`Groups/Design/assets/SKILL.md`](../Groups/Design/assets/SKILL.md)
- **Description:** Battery-Skill for a project's imagery pipeline: plan the bill of materials, generate the masters, conform them into delivery files. Three internal modules - collection dissects a page or reference into BOM.md, bom/{page}.md and bom/style.md and writes the prompts; generate produces masters; resources (the resource-files module) probes a sheet through its conform step, splits it and fits each slot to its delivery spec with a verification report. The router fixes the order and the shared key: one slot id across BOM row, prompt, raw render and delivered file, so nothing is re-derived by hand. Pages marked no-images skip the pipeline. Use when asked what images a page needs, to plan or run an image program end to end, to turn a sheet into project assets, or to decide which module handles a step. Triggers: assets, image pipeline, BOM, image plan, generated sheet, conform, split a sheet.
- **Use-case:** The user asks what images a page needs, wants a project's imagery planned, generated and delivered end to end, needs a generated sheet turned into project asset files, or asks which module owns a step. Also /assets.
- **Usage:** `/assets [the page, image plan, sheet or pipeline step]`

---

#### `avatar`

- **Path:** [`Groups/Design/avatar/SKILL.md`](../Groups/Design/avatar/SKILL.md)
- **Description:** Creates avatars without defaulting to one style. An avatar is a stand-in for an absent entity, so the skill first reads the request on four axes - medium, source of truth (reference image, name, seed, brief, photo), determinism, and parts-ness (one fixed picture vs a swappable system) - then picks an approach from a living catalog (data.csv). Full lifecycle: brief, approach choice, build, parts contract (boundary, anchor, independence, style, overlap, combination-tested - any medium), a universal debugging taxonomy, delivery, and mandatory catalog write-back so every new approach and built resource is recorded. One verified approach today - the modular explodable SVG rig (approaches/modular-svg-rig/) - as one row among many, not the identity of the skill. Use for a profile picture, character portrait, avatar family, swappable/mix-and-match parts, monogram/identicon/dicebear-style defaults, an avatar from a reference image, or how to build any of it.
- **Use-case:** The user asks for an avatar, profile picture, character or portrait to be created, varied, modularized, debugged or systematized - including "make me an avatar", "recreate this character", "give me 4 haircuts that swap", "default avatars for our users", "why does my part swap break the face".
- **Usage:** `/avatar [who/what it represents] + [source: reference image / name / brief] + [fixed vs swappable, sizes, count]`

---

#### `bleed`

- **Path:** [`Groups/Design/bleed/SKILL.md`](../Groups/Design/bleed/SKILL.md)
- **Description:** Convert a web UI between layout registers - full-bleed page, framed cards, or hybrid - and fix the "document inside an app" smell where a page wraps itself in a max-width card. Use when a page or mockup "looks like sections inside a page", when asked to make content take the full page or full width, remove the outer box or card around everything, match the layout grammar of sibling files, stop nesting cards, or conversely to contain a page into cards; also when reviewing a screenshot that shows a narrow centered column with dead margins.
- **Usage:** `/bleed [page|framed|hybrid] <file>`

---

#### `colors`

- **Path:** [`Groups/Design/styling/specialized/daisyui/colors/SKILL.md`](../Groups/Design/styling/specialized/daisyui/colors/SKILL.md)
- **Parent:** `daisyui`
- **Description:** Color rules that you must use with daisyUI 5

---

#### `config`

- **Path:** [`Groups/Design/styling/specialized/daisyui/config/SKILL.md`](../Groups/Design/styling/specialized/daisyui/config/SKILL.md)
- **Parent:** `daisyui`
- **Description:** Configuration options for daisyUI 5

---

#### `daisyui`

- **Path:** [`Groups/Design/styling/specialized/daisyui/SKILL.md`](../Groups/Design/styling/specialized/daisyui/SKILL.md)
- **Parent:** `styling`
- **Description:** Official daisyUI 5 component library for Tailwind CSS 4 — class names for 76 components, semantic colors, themes, and the component discovery protocol. Use whenever a project uses daisyUI: installing it, configuring themes, applying usage and color rules, selecting a component before writing markup. Triggers: daisyUI, daisy ui, daisyUI component, daisyUI theme, install daisyUI, semantic colors, navbar drawer modal dropdown, component class names. For plain Tailwind without daisyUI use /tailwind; for platform-neutral styling architecture use /styling. Borrowed from https://daisyui.com/SKILL.md (content verbatim; frontmatter and when-to-use lightly adapted to this registry).
- **Sub-skills:** `colors`, `config`, `install`, `usage`

---

#### `dashboard`

- **Path:** [`Groups/Design/dashboard/SKILL.md`](../Groups/Design/dashboard/SKILL.md)
- **Description:** Build calm, production-grade admin and analytics dashboards using a reusable collapsible-rail shell, 1-column full-width tonal zone stack, smooth UI easing, and synchronized ApexCharts animations. Use whenever the user asks to design, scaffold, prototype, or build a dashboard, admin panel, analytics console, KPI view, reporting interface, or data-heavy web app, or wants an HTML/React dashboard with charts, tables, and polished motion.

---

#### `denoise`

- **Path:** [`Groups/Design/denoise/SKILL.md`](../Groups/Design/denoise/SKILL.md)
- **Description:** Transforms crowded, noisy, visually overwhelming UIs into calm, readable, professional interfaces that are easier to use, not just nicer to look at, at one of three intensities: lite (type/spacing in place), medium (redistributes content, designs forms and states), ultra (full re-theme, re-structure, re-derived information architecture and interaction layer). Use when someone shares an existing UI — HTML/CSS, React, Vue, a screenshot, a mockup, an admin panel, a dashboard — and asks to make it cleaner, more readable, less cluttered or noisy, more professional, easier on the eyes, or denoise/calm; or names a lite/medium/ultra pass. Also handles whole-codebase work: rolling a pass across many pages with a generated map and an audited ledger, verifying nothing broke against a real pre-redesign build, and grading which mode was actually delivered so an Ultra request is never quietly answered with a re-skin. For variations, use design diverge mode. Refactor/redesign only, not from-scratch. Framework-agnostic.
- **Usage:** `/denoise [lite|medium|ultra] <target>`

---

#### `design`

- **Path:** [`Groups/Design/design/SKILL.md`](../Groups/Design/design/SKILL.md)
- **Description:** Design work, one skill, five modes: design-md (author the project's canonical DESIGN.md: machine-readable tokens + human rationale), playfile (design-review surfaces: screen files + shared state/feedback kits + live index.html gallery driving ?state= URLs), prototype (interactive URL-driven prototype system: dev dock, component stories, per-component state trees, dedup guards), calibrate (extract a North-Star reference's full visual and interaction DNA and apply it to this project - "calibrate the /design of X to Y"), diverge (preview n genuinely different redesign directions side by side in a picker that hands back a paste-ready prompt, or prove one direction on a single file). The router picks ONE mode and reads only its method.md. Triggers: DESIGN.md, design tokens, playfile, prototype this, dev dock, stories gallery, calibrate design, design directions, show me different takes. Not for UI redesign passes, page inventories or mockup-to-device parity - those stay separate skills (denoise, pages, parity).
- **Use-case:** The user asks to author a DESIGN.md, run a wave of linked HTML review screens, build or extend an interactive URL-driven prototype, or calibrate a project's design to a reference implementation, or preview genuinely different design directions before committing a redesign.
- **Usage:** `/design [design-md|playfile|prototype|calibrate|diverge] <target>`

---

#### `design-taste-frontend`

- **Path:** [`Groups/Design/design-taste-frontend/SKILL.md`](../Groups/Design/design-taste-frontend/SKILL.md)
- **Description:** tasteskill 2.5.1, the anti-slop frontend skill. Builds professional company websites at the level of figma.com and x.ai: plain copy in a voice of its own, one system, one section per screen, equal edges, real photographs and real product UI (licensed stand-in photographs when the client has none; a product render only when the brief asks for 3D), a hero entrance and one or two dealt moments on every page, shader effects and scenes only on tech, gaming and software pages, quiet micro-interactions, and a checker and finish gate that enforce it in a real browser. Use this whenever you build, design, redesign, restyle, polish or review a landing page, company, product, shop, cafe, hotel, studio, SaaS, AI, developer-tool or game site, as static HTML/CSS or inside an existing React, Next.js, Vue, Svelte, Astro or Tailwind project, or when the user says a page looks generic, templated or "AI-made".

---

#### `install`

- **Path:** [`Groups/Design/styling/specialized/daisyui/install/SKILL.md`](../Groups/Design/styling/specialized/daisyui/install/SKILL.md)
- **Parent:** `daisyui`
- **Description:** Installation instructions for daisyUI 5

---

#### `pages`

- **Path:** [`Groups/Design/pages/SKILL.md`](../Groups/Design/pages/SKILL.md)
- **Description:** A product's complete page universe: one skill, three modes, one route tree. /pages main plans the core-screen inventory, pruning a 492-row 30-discipline catalog against evidence, splitting mixed concerns, recording redirects/exclusions with reasons. /pages secondary writes the trust documents (ToS, Privacy, Cookies, Contact, Status, DPA, delete-account; scale/phase-gated, one canon each, never invented legal facts). /pages complementary designs the conditional screens that fire only on a trigger, the app fine without them (onboarding, transaction outcomes, HTTP errors, session/access gates, maintenance, token handoffs, relays). Every page is one lean file in a {docs}/pages/ route tree (path = route, _.md root, [param].md dynamic), a shard index.md per directory; kind/access/decisions on the map; nothing a product lacks gets invented. Triggers: plan my pages, legal pages, onboarding flow, error page, callback URL. Not for designing/building screens (prototype, impeccable) or implementation order (hypothesis).
- **Use-case:** Any question of which pages a product has, needs, or must not have — core inventory, trust documents, conditional screens — or when a change touches the <docs>/pages/ tree.
- **Usage:** `/pages [main|secondary|complementary] [plan|list|new <x>|audit]`

---

#### `parity`

- **Path:** [`Groups/Design/parity/SKILL.md`](../Groups/Design/parity/SKILL.md)
- **Description:** Framework for closing the gap between a design mockup (HTML/CSS, Figma export, or reference image) and what actually renders on a real device/emulator, for any UI framework. Covers the full pipeline (mockup + on-device capture, frame/chrome-noise normalization, similarity scoring, regional diagnosis) and an autonomous convergence loop that iterates capture→compare→diagnose→fix→rebuild without pausing for check-ins until threshold is met. Also covers: inventorying ItC (interact-to-change) components like dropdowns/drawers/modals and forcing their states via query params; dummy/placeholder mockup data needing fixtures so content mismatches don't masquerade as layout bugs; transition/animation ('smoothing') parity beyond static screenshots; and navigating past obstacle screens (splash/onboarding/permissions) without getting stuck. Use for pixel/visual parity with a design, automated visual regression, or an agent iterating to a similarity score. Triggers: parity, visual parity, pixel parity.

---

#### `scss`

- **Path:** [`Groups/Design/styling/specialized/scss/SKILL.md`](../Groups/Design/styling/specialized/scss/SKILL.md)
- **Parent:** `styling`
- **Description:** SCSS/Sassy CSS best practices and coding guidelines for maintainable, scalable stylesheets

---

#### `styling`

- **Path:** [`Groups/Design/styling/SKILL.md`](../Groups/Design/styling/SKILL.md)
- **Description:** Styling experience, one skill, two levels: build (write NEW styling right on any stack — per-module stylesheets, no monolith, role-named tokens as single source of truth, a downward-only layer chain, expressive names, conditional styling as a lookup not a build, runtime values through a dynamic channel) and retrofit (take an EXISTING project's hardcoded/duplicated styling into a token-driven system: inventory, incumbent gate, one evidence-based native-vs-library decision, pixel-safe migration slices, no-hardcoding guards, before/after parity evidence). The router picks ONE level and reads only its method.md. New work or styling structure is yours → build; existing mess to centralize and prove parity → retrofit. Triggers: organize CSS/XAML/QML, design tokens, style layer chain, inline dumps, built class strings, styleup, style-up, make styles maintainable or professional, remove hardcoded styles, centralize colors/typography/spacing. Not for visual redesign (denoise) or component galleries (components).
- **Use-case:** The user asks how to organize or write new styling (build), or to make an existing project's styling maintainable, token-driven and enforced with parity evidence (retrofit).
- **Usage:** `/styling [build|retrofit] <target>`
- **Sub-skills:** `daisyui`, `scss`, `tailwind`

---

#### `tailwind`

- **Path:** [`Groups/Design/styling/specialized/tailwind/SKILL.md`](../Groups/Design/styling/specialized/tailwind/SKILL.md)
- **Parent:** `styling`
- **Description:** Tailwind CSS v4 (v3-compatible), one battery, six modules: design-system (token scales, oklch/P3, theme namespaces), config (CSS-first directives @theme/@source/@plugin/@utility/@custom-variant, @apply/@layer/@reference scoped-style fix), migration (v3-to-v4 decision, audit-codemod-verify, single breaking-change catalog, traps and shims), dynamic-classes (runtime bg-${x}-500 never generates: four ranked fixes, @source inline grammar), utility-soup (3-use extraction, component-vs-@apply, prettier/eslint sorting, clsx/twMerge), validator (cross-module review rules, v3/v4 detection, advisory CI). The router picks ONE module and reads only its method.md. Triggers: Tailwind setup or @theme tokens, v3 to v4 upgrade, classes work in dev but not production, safelist or @source inline, too many utility classes one line, Cannot apply unknown utility class, tailwind-merge, audit or review a Tailwind codebase. Not for general styling architecture (styling build/retrofit levels).
- **Use-case:** Any Tailwind CSS task — configuring v4, defining theme tokens, migrating v3 to v4, fixing classes missing in production, refactoring utility soup, or auditing a Tailwind codebase.
- **Usage:** `/tailwind [design-system|config|migration|dynamic-classes|utility-soup|validator] <target>`

---

#### `taste`

- **Path:** [`Groups/Design/taste/SKILL.md`](../Groups/Design/taste/SKILL.md)
- **Description:** Smart design router skill that clarifies user intent to route to either ui-taste (apps/dashboards/iOS) or design-taste-frontend (landing pages/showcases).

---

#### `typing`

- **Path:** [`Groups/Design/typing/SKILL.md`](../Groups/Design/typing/SKILL.md)
- **Description:** Type-hinting experience, one skill, two levels: harden (the general craft - brands for raw types, creation points, boundary checks, compiler-first rejection, the literal-vs-enum tie-breaker, overloads/overrides/dispatch/wrappers, weak-type holes (any-holes, bare containers, exhaustiveness), validation/DB constraints) and tiers (the opt-in three-tier architecture - primitives, brands, shapes - with its conversion path). The router picks ONE level and reads only its method.md. Default to harden; tiers only when the project or user chose it (detect primitives/, brands/, shapes/ or the word tiers) - never impose it. Triggers: improve/tighten/audit types, stringly-typed code, branded/NewType/opaque types, literal vs enum, overload/override/dispatch, wrapper typing, validate config or API contracts, make wrong values an error, type-up, tier-up, tiered types, adopt the tier architecture. Golden rule: reuse existing types, never reinvent them. Tier means type-system tiers only, never architecture layers.
- **Use-case:** The user asks to improve, tighten or audit a codebase's types (harden), or the project or user chose the three-tier type architecture and code must be built or converted to it (tiers).
- **Usage:** `/typing [harden|tiers] <target>`

---

#### `ui-taste`

- **Path:** [`Groups/Design/ui-taste/SKILL.md`](../Groups/Design/ui-taste/SKILL.md)
- **Description:** Give your coding agent better UI taste. Build and polish web and iOS interfaces with Uizze's anti-ui-slop playbooks and optional real-product references. Use for UI design, implementation, redesign, critique, or a final visual review in Claude Code, Codex, Cursor, or Copilot.

---

#### `usage`

- **Path:** [`Groups/Design/styling/specialized/daisyui/usage/SKILL.md`](../Groups/Design/styling/specialized/daisyui/usage/SKILL.md)
- **Parent:** `daisyui`
- **Description:** Usage rules that you must use with daisyUI 5

---

#### `viz-planning`

- **Path:** [`Groups/Design/viz-planning/SKILL.md`](../Groups/Design/viz-planning/SKILL.md)
- **Description:** Use this skill when planning, designing, or architecting a data visualization system, dashboard, chart component, reporting tool, or analytics app — anything built once and used repeatedly, or involving real complexity (unstable schemas, growing/streaming datasets, multiple sources, many categories, outliers, filtering or persisted state). Walks through data source stability, schema evolution, volume, semantics, chart selection, grouping/aggregation/outlier handling, filtering and state architecture, layout, and configuration precedence BEFORE any chart gets built, so the wrong visualization or a fragile pipeline doesn't get picked by default. Trigger even when the user just says "help me build a dashboard for X" or "I need to visualize this data" without naming any of these specifics — the point is surfacing considerations they haven't thought of yet. Do NOT use for one-off requests like "chart this CSV" or "plot Q3 revenue" against already-clean, already-understood data — just chart it directly.

---


### Docs

#### `agents-md`

- **Path:** [`Groups/Docs/agents-md/SKILL.md`](../Groups/Docs/agents-md/SKILL.md)
- **Description:** Creates/audits AGENTS.md - agent rulebook: obligations+references not docs, rules/ per-topic referenced is the recommendation, inline stays valid; one owner per fact (brief+pointer). 19 sections: instructions; context fence value+REACH+docs-root MUST-ASK; how-to router (also owns exec/env/version policy); startup; delegation; privacy - cascade/gitignore; resourceful - local-first; authority - ask-per-session; version control - VCS tiers, parked-work, identity; ambiguity - Exact/Broad, weighty MANDATORY, 1-file records; golden rules - never-bend, violation-shaped; review - rulebook-violations lead, then named tasks; skills - per-skill rows; facts - corrections beat memory; before-between-after - per-phase rituals (read/dedup/type-check), current prompt overrides; voice - a register per surface user's own + the rulebook's writing mode (imperative recommended); sync blocks - multi-home meanings, a per-block table (site+line), meaning not letters, same-change duty; sections never deleted; maintenance - same-change+date. Writes ONLY AGENTS.md.
- **Use-case:** The user asks to create, restructure, or audit AGENTS.md (or an equivalent agent instruction file), to define how the main agent delegates to subagents, or says "agents-md this project". Also /agents-md.
- **Usage:** `/agents-md [project root, defaults to current repo]`

---

#### `commitments-md`

- **Path:** [`Groups/Docs/commitments-md/SKILL.md`](../Groups/Docs/commitments-md/SKILL.md)
- **Description:** Creates and maintains COMMITMENTS.md - the project's declared goals, priorities and trade-offs - or a small Commitments section in AGENTS.md when tiny. Premise: you cannot get the gold every time. Goals may conflict or reinforce each other, and every priority has a price, a horizon (MVP vs later) and, where possible, a measurable bar. The skill never invents priorities: it collects the stated goals, maps which ones compete, asks which wins when they collide and what is sacrificed, marks the pairs that do not conflict so nobody pays for a fake trade-off, and records the hard constraints that are never traded. Placement: a small set goes into AGENTS.md; a big set (several dimensions, conflict tables, phases) becomes COMMITMENTS.md with a pointer from AGENTS.md. Triggers: 'what are our priorities', 'what should we sacrifice', 'is DX more important than perf here', 'define the trade-offs'. Not the idea itself (idea-md), not choosing the stack (techstack/thebest), not task planning (hypothesis).
- **Use-case:** The user states competing goals, asks which priority wins, wants the project's trade-offs written down, or a project needs its commitments recorded/updated. Also /commitments-md.
- **Usage:** `/commitments-md [the project, or the goals/priorities to record]`

---

#### `document`

- **Path:** [`Groups/Docs/document/SKILL.md`](../Groups/Docs/document/SKILL.md)
- **Description:** Markdown documents: five jobs, the default entry whenever a task produces, restructures, shortens or rewords a document - self-invoked. WRITE a new document (normal/comprehensive/concise) to the user's purpose and evidence rules. REORGANIZE a messy doc set into one-concern-per-file with a README per directory as the map. SEPARATE the subject the user names into its own readable document. SUMMARIZE without losing meaning (normal/extreme): TL;DR, executive summary, digest, recap. REPHRASE sentence by sentence - improve grammar, flow and word choice inside each sentence; structure, claims and voice preserved; return the reworded text alone. Triggers: 'write a report about X', 'refactor these docs', 'summarize this', 'rephrase this', 'what went wrong'. Each job loads only its own method. Restructuring pair: separate first, then reorganize. POSTMORTEM, incident report, RCA, bug write-up: the `postmortem` method owns them; job A writes prose. Not for code, slides, or spreadsheets.
- **Use-case:** Any task that produces, restructures, shortens or rewords a Markdown document — writing one, reorganizing a doc set, giving a named subject its own document, summarizing/condensing a source, rephrasing sentences without touching structure, or writing a postmortem / incident report / RCA through its postmortem method — whether or not the user names this skill.
- **Usage:** `/document [what to write, the docs to reorganize, the seam to cut, the source to summarize, the incident to write up, or the text to rephrase]`

---

#### `glossary-md`

- **Path:** [`Groups/Docs/glossary-md/SKILL.md`](../Groups/Docs/glossary-md/SKILL.md)
- **Description:** Maintains one unambiguous project vocabulary in alphabetical blocks. A block is earned when a word carries project-specific meaning: redefined common words, coinages, abbreviations, transliterations, Franco forms, names or codenames. The project language is the canon; bilingual terms show both forms; article-led names file under the head noun. Each block has the canonical term, aliases, a 2-5 line meaning, and Used in references; identities stay generic and revoke runs before external sharing. Lives in the AGENTS.md Glossary section or GLOSSARY.md when large. Self-invokes on learning and writes in the same task; unknown meanings are asked immediately, marked only with a structured Pending (Drafting) marker after explicit deferral, and closed before Draft [DR] completion. Also /glossary-md, add this term, or what does X mean here. Owns glossary content; agents-md owns AGENTS.md.
- **Use-case:** The agent encounters or uses a project-specific, foreign, transliterated, or redefined term for the first time; the user asks to record or look up a term; or terminology appears mixed across docs and needs one canonical list. Also /glossary-md.
- **Usage:** `/glossary-md [the term(s), or 'audit' to find mixed terminology]`

---

#### `idea-md`

- **Path:** [`Groups/Docs/idea-md/SKILL.md`](../Groups/Docs/idea-md/SKILL.md)
- **Description:** Turns a raw project prompt - any language, any mess - into IDEA.md: the project's complete idea document, readable by anyone, technical or not. First the idea's inspiration - a SET of sources: name every product it draws from (Medium, Dev.to…), what each contributes, its relationship (instance of / similar to / a slice of - mixed is normal), what is its own invention, and what it refuses per source. If the prompt never names one, the agent ASKS ('Is this project similar to X?') instead of guessing. Then plain prose: what it is, its audience and audience types, everything it includes and explicitly does not - written as free-form paragraphs, not fixed bullet sections. Unclear points become idea-level questions only (name, scope boundaries, access rules, editorial stance) - never platform, stack or hosting, which belong to later stages. No system analysis. Triggers: 'write the idea file', 'turn this into IDEA.md', a spoken project vision. Feeds the lifecycle's first phase.
- **Use-case:** The user describes a project idea - however rough, in any language - and wants it written as IDEA.md or a project overview, or asks to sharpen/update an existing IDEA.md. Also /idea-md.
- **Usage:** `/idea-md [the project prompt, or the path to update]`

---

#### `mermaid`

- **Path:** [`Groups/Docs/mermaid/SKILL.md`](../Groups/Docs/mermaid/SKILL.md)
- **Description:** Mermaid flowchart authoring discipline — a diagram shows what exists and how things connect; documents carry the policy and sentences. Use when writing or editing any .mmd or embedded mermaid flowchart, when a diagram "looks trash" or reads crowded, when adding nodes/legends/panels, or when extracting a diagram out of a document. Node labels are a name plus at most 1-2 words; status is color, not text; legends are swatches, not sentences; one node per entity; no placeholder nodes.
- **Use-case:** Creating or editing a mermaid flowchart, reviewing a cluttered diagram, moving a diagram into its own .mmd file, adding a legend, naming a subgraph.
- **Usage:** `/mermaid [the diagram file or node block]`

---

#### `pdf`

- **Path:** [`Groups/Docs/pdf/SKILL.md`](../Groups/Docs/pdf/SKILL.md)
- **Description:** Use this skill whenever the user wants to do anything with PDF files, in either of its two modes. READ mode: extract text from a PDF into .txt with scripts/pdf_extract.py - page ranges, layout vs raw engines, page markers, cleaning, a quality report (textless pages, font damage), and export as numbered module files (e.g. --module-lines 200) with a manifest, so long documents can be read selectively instead of dumped into context; also tables, images, OCR for scans, metadata, encrypted files. WRITE mode: create new PDFs, merge, split, rotate, watermark, fill and validate PDF forms, encrypt/decrypt, fix glyphs. If the user mentions a .pdf file - to read it, to search it, or to produce one - use this skill.
- **Usage:** `/pdf [read|write] <file or task> [options]`

---

#### `steering-perception`

- **Path:** [`Groups/Docs/steering-perception/SKILL.md`](../Groups/Docs/steering-perception/SKILL.md)
- **Description:** Standalone business-understanding steering backbone for Viber v2. Captures version-stable perception knowledge under {docs-root}/steering-perception/ (product, domain, capabilities, policy) with minimalist shared-plus-area splitting, passage-level role extraction, strict one-way link isolation (perception never links to technical implementation), and four gated phases with anti-assumption discipline. Use when structuring business requirements, clarifying product scope/domain/policies, or migrating legacy business docs.
- **Use-case:** Structuring business/product understanding into steering-perception/, separating domain/policy truth from technical implementation, migrating legacy business docs, or on /steering-perception.
- **Usage:** `/steering-perception [project path, raw requirements, or 'migrate']`

---

#### `steering-tech`

- **Path:** [`Groups/Docs/steering-tech/SKILL.md`](../Groups/Docs/steering-tech/SKILL.md)
- **Description:** Thin technical-runtime steering backbone for Viber v2. Captures ONLY stack, system-wide runtime mechanisms (steering function folder), concise engineering doctrine principles, and operational playbooks under {docs-root}/steering-tech/. Contains NO structure/ directory (owned by steering-topology) and strictly enforces the Graduation Rule: any technical topic adopted by a Specialist Lens (pages, analysis, testing, etc.) graduates out, leaving a single one-line pointer link. Uses mandatory per-directory interviews and anti-assumption discipline.
- **Use-case:** Documenting tech stack, system-wide runtime mechanisms, concise engineering doctrine, or operational playbooks under steering-tech/, enforcing the Graduation Rule, or on /steering-tech.
- **Usage:** `/steering-tech [project path, tech area, or 'migrate']`

---

#### `steering-topology`

- **Path:** [`Groups/Docs/steering-topology/SKILL.md`](../Groups/Docs/steering-topology/SKILL.md)
- **Description:** Structural backbone skill for Viber v2, derived from topology. Discovers and enforces root folder topology, top-level architectural tiers, dependency boundaries, and Viber documentation topology (project-driven vs feature-driven with _shared/{lens}/ promotion) from a product's real ontology under a strict Zero-Assumption Protocol and Minimum-Viable-Tiers law. Replaces legacy steering tech/structure/ so steering-tech remains layout-free. Use when designing repository layouts, partitioning runnable targets, settling docs topology, or invoking /steering-topology.
- **Use-case:** Designing repo root layout, settling architectural tiers/boundaries, configuring Viber docs topology (project-driven vs feature-driven), replacing legacy steering structure/, or on /steering-topology.
- **Usage:** `/steering-topology [project path, 'greenfield' | 'brownfield', or 'docs-topology']`

---

#### `units-md`

- **Path:** [`Groups/Docs/units-md/SKILL.md`](../Groups/Docs/units-md/SKILL.md)
- **Description:** Generates, refreshes, and audits a project's UNITS.md - the index of reusable units an agent reads before implementing, so it extends what exists instead of building a parallel one. Each entry is one row of facts: name, responsibility, where it lives (a path that must exist), what it depends on, what it replaces, its status, and the date the claim was checked; the header carries the four duties agents-md section 4 promises - read it in full first, reuse or extend with a stated reason, add a new reusable unit in the same task, and name who updates it. Built from the code, never from what docs claim or from plausible guesses. Use for "make a UNITS.md", "build the units index / component catalog", "we keep reinventing things that exist", "refresh UNITS.md", "does this already exist", when AGENTS.md section 4 points at a units file that does not exist, or before a fan-out so workers reuse instead of duplicating. Not a task list, not a backlog, not architecture documentation, and it never edits AGENTS.md itself.
- **Use-case:** The user asks to create, regenerate, refresh, or audit a units/component/registry index (often `docs/UNITS.md`); AGENTS.md's units duty points at a file that does not exist; work is being delegated in parallel and duplication is the risk; or the user complains that the project keeps rebuilding what it already has.
- **Usage:** `/units-md [generate|refresh|audit] [project root, defaults to current repo]`

---


### Git

#### `branch`

- **Path:** [`Groups/Git/branch/SKILL.md`](../Groups/Git/branch/SKILL.md)
- **Description:** Plans, names, and safely runs Git branches, including repositories several agents share. Three situations differ: alone; beside other agent processes (a second session or tool, e.g. Claude Code + Codex) sharing one .git; and your own subagents in this process. Where sessions can collide, the claim is a session-scoped ledger plus an atomic ref that git refuses to clobber - acquire, release, never steal; collisions resolve by renaming, splitting scope, or serializing. Ask-first where no standard exists, after detecting what the repo answers: naming, PR-on-origin versus local merge, whether a fix needs its own branch or may ride the feature flow, whether agent authorship is disclosed (a Co-authored-by trailer, an agent segment in the branch name) or deliberately absent, branch lifetime, who integrates. Permanent policy goes into AGENTS.md (agents-md owns it); session choices stay in the claim file. Covers worktree isolation, integration order, merge-tree conflict pre-flight, destructive-op gates.
- **Use-case:** The user asks how to branch, which branch to create, how to name branches, how to run several agents or sessions on one repo without collision, whether to use worktrees, what a branch strategy should be, or is about to create/merge/delete branches in a repo shared with other agents.
- **Usage:** `/branch [plan | name | worktree | claim | policy] [topic]`

---

#### `commit`

- **Path:** [`Groups/Git/commit/SKILL.md`](../Groups/Git/commit/SKILL.md)
- **Description:** Professional git commits, in two modes. GUIDE (default, writes nothing): detect the repo's incumbent convention from its history, split work into atomic units, stage with git add -p, write an imperative subject that survives git log --oneline, a what/why body, readable trailers - plus scenario calls: when to commit, gray zones, a fix interrupting a feature, wip vocabulary, squash or not, repairing history behind a backup ref. INIT (/commit init): co-author this repository's written commit discipline - read what the history and existing tooling do, ask the eight questions the repo cannot answer (shape, types, budget, named branches, ticket keys, body policy, agent authorship (trailer + branch segment), enforcement), draft one document, merge never clobber existing prose, install nothing: no hook, no git config, no CI file - enforcement is the maintainers' choice. Rails: no --no-verify, no committing unread files, no claiming unrun tests, no rewriting pushed history.
- **Use-case:** The user asks to commit, to write or review a commit message, to split work into professional commits, or to tidy local history. Init mode when they ask to set up commit conventions here, write down the project's commit rules, or document a commit policy. Also /commit, /commit init.
- **Usage:** `/commit [init] — or a hint like 'split into atomic commits'`

---

#### `diffs`

- **Path:** [`Groups/Git/diffs/SKILL.md`](../Groups/Git/diffs/SKILL.md)
- **Description:** Read git diffs like evidence, not text: triage huge diffs and search diff history. Establishes the right baseline (A..B vs A...B, worktree/staged/HEAD, merge base), surveys a change set (stat, name-status, renames, generated/binary/whitespace), reads hunks correctly (arithmetic, function context, word-diff, color-moved), spots risk (removed error handling, changed defaults, boundaries, mode bits, dependency and migration changes, secrets), and searches with pickaxe -S/-G, message-level --grep, log -L, git grep at a revision, range-diff, remerge diffs. Topic dossier (--topic): messages + code + history in four budgeted channels, never a -p dump. Also answers "is this diff truthful?" - message vs changes, tests present, debug leftovers, partial staging, scope creep. Ships scripts/diff_survey.py (deterministic triage, --json, --fail-on, budgets). Use for reviewing PRs or commits, investigating what a commit did, hunting where a string was added or removed, or when a diff is too large to read.
- **Use-case:** The user asks what a commit/PR/branch changed, asks to review a diff, points at a huge or confusing diff, asks where a string or behaviour was introduced or removed, or a change must be verified against its description.
- **Usage:** `/diffs [range|staged|worktree|merge <sha>] [path...]`

---

#### `merge`

- **Path:** [`Groups/Git/merge/SKILL.md`](../Groups/Git/merge/SKILL.md)
- **Description:** Merge any two histories safely - merge, rebase, cherry-pick, revert-of-merge, recovery - verified by scripts/merge_lab.py (47 scenarios plus real replays). Answers 'which side is correct' via a 12-step procedure: correctness = merge base + both intents, union-of-intents default, tests as arbiter, incompatible intents escalated. Preflights integrations with git merge-tree (worktree untouched). Captures nested multi-base blocks (>2 candidates) via scripts/conflict_blocks.py. Covers file-vs-directory, case-collision, submodule and LFS-pointer conflict classes. Silent-destruction catalog (-X ours/theirs invert under rebase; merge=union duplicates with exit 0; merge-revert is not un-merge; rerere keeps the index unmerged; --cc evil-merge triage) and nine-rung ladder for formatted-vs-minified content. Use for conflicted merges, lockfile/JSON/i18n conflicts, bad rebase or cherry-pick recovery, force-push decisions, auditing merge commits. Not branch strategy (branch), commit prose (commit), diff review (diffs).
- **Use-case:** Two lines of development must become one - resolving a conflict, doing or undoing a merge/rebase/cherry-pick, deciding which side of a both-ahead conflict is correct, merging formatted-vs-minified or generated files, or auditing a merge commit that looks wrong.
- **Usage:** `/merge [resolve|choose|rebase|cherry-pick|recover|audit|ladder|lab] <refs or situation>`

---


### Media

#### `blog`

- **Path:** [`Groups/Media/blog/SKILL.md`](../Groups/Media/blog/SKILL.md)
- **Description:** Write a new blog article from scratch for Google rankings and AI citations, then take it through the delivery gates. Generates the full article with template selection, answer-first formatting, Key Takeaways box, sourced statistics, licensed images, built-in SVG charts, optional FAQ and internal linking, in MDX, markdown or HTML. Use when the user asks to write a new blog post or article from a topic or brief ("write a blog post", "draft a new article", "/blog write"). Not for editing an existing post (blog-rewrite), and not for a standalone outline, brief or research request.
- **Usage:** `/blog <topic>`

---

#### `capture`

- **Path:** [`Groups/Media/capture/SKILL.md`](../Groups/Media/capture/SKILL.md)
- **Description:** Capture visuals, files, data, or design from designs, sites, pages, and apps, invoked as `/capture designs|screenshots|siteshots|page|website|dom|design|images`. `designs` batch-screenshots HTML mockups; `screenshots` images URLs/HTML files; `siteshots` discovers a site's routes (sitemap, robots, crawl) and screenshots each as a scroll series; `page` images a running Windows app window; `website` mirrors a site for offline use and verifies it; `dom` saves fully rendered, fully expanded HTML for scraping; `design` dumps a site's HTML/CSS via curl (html.dump, css.dump) and extracts design tokens (colors, typography, spacing) or HTML/CSS patterns to clone; `images` downloads a page's images at highest original resolution with scroll triggering, filters, deduplication and a JSON decision report. Use whenever the user types /capture, or asks to screenshot, mirror, download, scrape, get a page's DOM, pull a page's images, or extract a site's colors, fonts, design system, or HTML structure to clone or reference.
- **Use-case:** The user types /capture, or asks to screenshot a page, a whole site's routes, or a running app window, mirror or download a site offline, get a page's rendered HTML for scraping, download a page's images at full resolution, extract a site's design tokens or HTML patterns, or compare any of those against the project's own designs.
- **Usage:** `/capture [designs|screenshots|siteshots|page|website|dom|design tokens|design patterns|images] [url or options]`

---

#### `create-video`

- **Path:** [`Groups/Media/create-video/SKILL.md`](../Groups/Media/create-video/SKILL.md)
- **Description:** Turn a vague video request into locked, numeric direction, then lay out, verify and deliver a professional video project. Loads after the hyperframes entry point has routed the job and written BRIEF.md, and never competes with it or the hyperframes domain skills. Converts the brief into six independent axes — genre, pacing, visual, camera, editing, tone — plus aspect, duration, audio and scenes, each resolving to numbers: cuts per minute, seconds per arrival, transition milliseconds, easing. scripts/spec.py validates the spec and derives a build sheet with a per-scene arrival budget; scripts/scaffold.py writes the project structure and passes hyperframes lint; scripts/qa.py gates the render on measurable thresholds — dead air, all-clips-at-t=0, dwell, loudness, true peak, safe-zone ink — and motion promises are measured on rendered frames. Use for launch, demo, explainer, ad, promo, reel, short or hero video when direction must be pinned, a project structured, or quality proven.

---

#### `display-to-user`

- **Path:** [`Groups/Media/display-to-user/SKILL.md`](../Groups/Media/display-to-user/SKILL.md)
- **Description:** Use this skill whenever you (Claude) are running as a remote coding agent and the user asks you to "show", "display", "let me see", or "give me a link to see" what you've done to their project — the current state of files, or just the changes so far. Also trigger this if the user asks for a way to visually browse the project tree, preview a README or HTML file you produced, or share a live view of the repo with someone else. This spins up a local web viewer (file tree + git status + file preview) and tunnels it with ngrok so the user gets a real clickable URL back, rather than you pasting file contents into chat.

---

#### `educate`

- **Path:** [`Groups/Media/Scraping/educate/SKILL.md`](../Groups/Media/Scraping/educate/SKILL.md)
- **Description:** Turns documentation retrieved by the Scrape skill into a pruned, project-relevant, indexed, version-aware knowledge base so the agent never has to re-read or re-search the full raw docs again. Use whenever the user asks to "learn"/"study" a library or framework's docs, wants deep or repeated work with a specific dependency's documentation, asks to build or refresh a local docs index/cache, or whenever you notice you're about to re-scrape or re-read the same third-party documentation you've already fetched. Requires the Scrape skill's output as input — if that documentation hasn't been retrieved yet, run or request Scrape first. Covers pruning raw docs, detecting the project's real dependency version from whatever manifest format its ecosystem actually uses (Node, Python, Rust, Go, Ruby, PHP, JVM, or others — a template, not a fixed list), monorepos with conflicting versions, building a searchable index, and version-aware cache reuse.

---

#### `fahlwy`

- **Path:** [`Groups/Media/fahlwy/SKILL.md`](../Groups/Media/fahlwy/SKILL.md)
- **Description:** Over-smart asset-source hunter. Find and PROVE a required number of working free asset sources (images, avatars, video, audio, icons, fonts, PDF books, brand logos) by fetching real bytes and validating magic signatures - never stopping at a guessed URL. Keeps its catalog as queryable CSV (data.csv: category, provider, family, url_form, kind, status, last_proven, access, rights, coverage, notes) plus an append-only growth ledger (log.csv), read and written through scripts/catalog.py. Use whenever asked to "find N sources", build an asset/placeholder source list, wire mockup media, or hunt down reliable hotlink/direct-download endpoints, then keep going until every slot is verified.
- **Use-case:** The user wants a countable list of working external asset URLs (images/avatars/video/audio/icons/fonts/PDF books/brand logos), asks to "find a way" to source media for a mockup/demo, wants verified placeholder/stock endpoints, or asks what the catalog already knows (`catalog.py list/search/stale`).
- **Usage:** `/fahlwy [<N asset kinds to source> | catalog <list|search|stats|get|stale>]`

---

#### `og`

- **Path:** [`Groups/Media/og/SKILL.md`](../Groups/Media/og/SKILL.md)
- **Description:** Brand-asset and social-card pipeline for any product: one raster master in, every favicon, PWA/OS tile, store icon, splash and 1200x630 OG card out, plus a runtime renderer drawing per-entity cards in Arabic/RTL or any bidi script from live content with no browser at request time. Covers master analysis (bboxes, palette, SVG verdict), capability probing, resvg/HarfBuzz text with an embedded variable font, a hand-written indexed-PNG encoder (median cut + Floyd-Steinberg) that holds a byte ceiling without banding, per-file alpha contracts, iOS/Android icon sets, manifest, translation-key-only copy, LRU + ETag + degrade-never-fail card routes, conformance gates, an ADR, and the human platform checklist. Use for favicons, app icons, PWA tiles, splash, cards, OG/Twitter meta, RTL card rendering, dynamic images, or a blank link. Triggers: og, open graph, social card, share image, favicon, app icon, splash, maskable, mstile, apple-touch-icon, brand assets, twitter card, dynamic og, rtl card.
- **Use-case:** The user wants the brand/social surface built, audited or fixed: favicons and app icons, PWA/OS tiles, native store icons and splash, static or per-entity Open Graph cards, OG/Twitter meta tags, Arabic or RTL share images, or a shared link that renders as a bare URL. Also /og.
- **Usage:** `/og [all | assets | cards | dynamic | native | verify] [target]`

---

#### `scrape`

- **Path:** [`Groups/Media/Scraping/scrape/SKILL.md`](../Groups/Media/Scraping/scrape/SKILL.md)
- **Description:** Fetch full framework documentation as clean local Markdown files. Commands per framework (currently `ionic` covering all guide pages + every API component page; capacitor/react/vue planned) plus `--auto` URL discovery for any Docusaurus-style docs site and explicit `--url` scraping, with a `--verify` mode that proves every page is reachable and server-rendered. Use whenever the agent needs authoritative external docs - e.g. Ionic component props/events/methods/CSS custom properties before building mobile UI, API reference lookups, or confirming doc URLs exist - instead of guessing from memory or fetching pages one by one.
- **Usage:** `/scrape <framework> [--auto|--url <site>] [flags]`

---

#### `seo`

- **Path:** [`Groups/Media/seo/SKILL.md`](../Groups/Media/seo/SKILL.md)
- **Description:** Universal 100-point on-page SEO playbook for ANY web stack (Next.js, SvelteKit, Nuxt, Blazor, ASP.NET, Rails, Laravel, Django, Dioxus, Leptos, Astro, Hugo, static HTML - SSR, SSG or client-rendered). Use when the user wants to build, audit, or auto-fix pages so the raw first HTML packet scores 100/100 on Wincher-style on-page criteria (title/headings/body/meta/media/code/url), or makes any SEO complaint ("SEO audit", "my SEO is bad", "traffic dropped", "not ranking", "thin pages", "meta tags review"). Commands: /seo [target] = analyze then fix everything without asking, /seo analyze [target] = report only. Target may be a single page ("login page"), a section family ("funds page" = ALL funds-related routes: list, detail, tabs, categories, compare), or omitted (= whole codebase).
- **Use-case:** Auditing or fixing on-page SEO for any framework so pages reach a 100/100 first-packet score.
- **Usage:** `/seo [analyze] [page | section | url]`

---

#### `watch-video`

- **Path:** [`Groups/Media/watch-video/SKILL.md`](../Groups/Media/watch-video/SKILL.md)
- **Description:** Watch a video by reconstructing it from frames plus a timestamped transcript, measure how objects move through it, and write structured markdown notes. Downloads with yt-dlp, extracts auto-scaled JPEG frames with ffmpeg, gets captions (Whisper API fallback), then reads frames and speech together. scripts/motion.py compares two frames or a whole frame dump and reports which way the dominant object went as one of eight compass directions, in-place (including rotation about itself), or cannot-determine. Use when the user asks to watch, analyze, summarize, transcribe, take notes on, or explain a video, asks what is shown on screen at a given moment, asks where an object went, whether the camera pans, or about motion or editing style, wants a presentation or editing style replicated, hands over a YouTube/Vimeo/TikTok/X/Twitch/Loom/Instagram URL or a local mp4/mov/mkv/webm and asks about its content, or types /watch-video.
- **Usage:** `/watch-video <video-url-or-local-path> [section or question]`

---


### Planning

#### `close-topics`

- **Path:** [`Groups/Planning/close-topics/SKILL.md`](../Groups/Planning/close-topics/SKILL.md)
- **Description:** Guided, conversational, topic-by-topic technical specification: close one design area before opening the next. Use when a project has undecided architecture (scrapers, workers, pipelines, caching, data models, queues, storage, deployment) and the user wants to work through it sequentially - ask targeted questions with real options and trade-offs, collect the decision, write it into a specification document in the project's docs, update the index, then hand off to the next topic. New topics are disclosed immediately; explicit deferrals use structured Pending (Drafting) markers, and every marker closes before Draft [DR] completes. Stops at design: no implementation until every agreed topic is resolved and the user says go. Standalone independent skill. Not for choosing a technology stack (techstack), not for deciding how to build something the agent already owns (dtb), not for planning a task list (hypothesis), not for reorganizing or splitting docs (document).
- **Use-case:** The user wants to "work through the design topic by topic", nail down missing architecture decisions, resolve open technical questions before building, review what a project has not specified yet, or invokes /close-topics. Also when a spec is half-written and the gaps need closing one at a time.
- **Usage:** `/close-topics [topic to close, or 'what is still unspecified?']`

---

#### `hypothesis`

- **Path:** [`Groups/Planning/hypothesis/SKILL.md`](../Groups/Planning/hypothesis/SKILL.md)
- **Description:** Evidence-driven hypothesis work for any problem, improvement, or plan, not just performance - correctness bugs, data quality, reliability, security behavior, UX, cost, and process questions. Use when the user states a suspected cause, asks to prove or disprove a theory, reports a symptom with no known source, asks for before/after proof, asks for a plan, roadmap, or task breakdown, or wants a change justified by evidence. Turns the request into falsifiable hypotheses - readings of what is needed and explanations of what is observed - ranks them by evidence and impact, runs the cheapest experiment that can refute each one, gates both planning and implementation on approval, and verifies with identical evidence and preserved guardrails.
- **Use-case:** The user says "I think it is X", "it must be the cache", "prove it", "is this the cause?", "why does this happen?", "make a plan", "planning mode", "break this down", "make X faster, cheaper, or more reliable", or asks to validate an assumption before or after a change. Use before implementing a fix whose cause is unproven, and before producing a plan or task breakdown that must survive review, in any domain and any stack. Skip when the task is fully specified with no causal question and no planning needed, or when the project's debugging skill already owns a single known defect loop.
- **Usage:** `/hypothesis [question, symptom, theory, plan request, or improvement target]`

---

#### `spike`

- **Path:** [`Groups/Planning/spike/SKILL.md`](../Groups/Planning/spike/SKILL.md)
- **Description:** Turn "will this break it?" into numbers. A measurement, not a decision - pick the smallest renderable unit that carries a claim, derive its state list from code, capture computed styles, tight crops, node inventories and interaction facts before and after one reversible change, and report drift by category, including the drift that refutes the claim. Use when someone is about to win an argument by asserting something measurable, before adopting or swapping a component, or when a pixel-perfect diff is being cited as proof about behaviour.
- **Usage:** `/spike <the claim being tested>`

---

#### `thaw`

- **Path:** [`Groups/Planning/thaw/SKILL.md`](../Groups/Planning/thaw/SKILL.md)
- **Description:** Anti-rigidity posture for drafting and design sessions. Hold docs, doctrines, and the user's prior answers as provisional material, not law; separate stable invariants from draft mechanisms; keep re-validating and aim for iteratively better. Use when an agent reifies a draft into a hard constraint, prunes options by citing draft docs, anchors on its own earlier recommendation, or settles at "good enough" — or when the user says "thaw", "thaw this", "we're drafting", "don't treat the docs as law", "question my answer", "aim for better", or "re-validate yourself". Pairs with close-topics, techstack, grill-me, and steering.
- **Use-case:** During drafting/design, when a draft doc, doctrine, or prior answer is being treated as fixed law, options are pruned by draft constraints, or improvement stops at "good enough"; or on an explicit "thaw" / "we're drafting" / "aim for better" / "re-validate".
- **Usage:** `/thaw [the doc, decision, or recommendation to thaw]`

---

#### `think`

- **Path:** [`Groups/Planning/think/SKILL.md`](../Groups/Planning/think/SKILL.md)
- **Description:** Unified collaborative thinking, creative ideation, and decision-framing engine. Use BEFORE building anything non-trivial (features, components, systems, products, talks, plans), when seeking genuinely novel ideas or research directions, when stuck in fixation or incrementalism, or when pressure-testing a high-stakes architecture, strategy, or irreversible decision. Combines human-centered collaborative discovery, Double Diamond diverge/converge discipline, eight cognitive-science creativity engines, reversibility calibration (one-way vs. two-way doors), pre-mortem stress-testing, visual mockups, and a written design gate.

---


### Research

#### `benchmark`

- **Path:** [`Groups/Research/benchmark/SKILL.md`](../Groups/Research/benchmark/SKILL.md)
- **Description:** Benchmark candidates on task-derived dimensions, in normal or ultra mode. Think first: which decision is being made (faster, more accurate, less memory) and how each will be measured - never a fixed list. Report the plan; ask the expected run time when unspecified: 5 min means ~10 iterations, an hour allows 100+. NORMAL measures the environment as-is (GC on, no warmup, no pinning) - what the deployment feels like; ULTRA fights noise for fairness (warmup, interleaved A/B/A/B, pinned core, locked frequency where permitted). Same language for every candidate, defaulting to the project's; say so when harness overhead rivals the work measured. Correctness gate first: a fast wrong answer is not a faster candidate. Measure in an isolated env (venv, temp prefix) - never global packages - and restore any system control touched. Reports median/p95 with spread and a noise floor, never a bare mean; 'inconclusive' when the gap sits inside the noise. scripts/bench_stats.py: stats, bootstrap verdict, budget math.
- **Use-case:** The user asks which of two or more approaches/libraries/implementations is faster, leaner, or more accurate; asks for a benchmark, a perf comparison, timings, or "is X better than Y"; or a measured number is needed to settle a design choice.
- **Usage:** `/benchmark [normal|ultra] [candidates] — or 'how long do I want this to run?'`

---

#### `decide`

- **Path:** [`Groups/Research/decide/SKILL.md`](../Groups/Research/decide/SKILL.md)
- **Description:** Helps the user choose between candidates (software in any language or platform, databases, tools, cloud services, products, approaches) by researching them fairly and delivering one rich HTML decision page. The Compare tab has a dated freshness section, per-dimension winners (ties allowed), charts, tables, ratings, sources and a goal-based verdict. The Showcase tab shows real examples (code, images, audio, video, documents, specs or sample output, whichever fits) with candidate tabs. The page exports to PDF. Use this whenever the user wants to decide, choose, pick, evaluate, or compare options, asks "which is best", "X or Y?", "should I use...", "help me pick a...", or mentions /decide, even if they do not ask for a page or report.

---

#### `dig-binary`

- **Path:** [`Groups/Research/dig-binary/SKILL.md`](../Groups/Research/dig-binary/SKILL.md)
- **Description:** Universal software reverse engineering and black-box system inspection across all layers: web/JS bundles, runtime tracing, network protocols, native binaries (PE, ELF, Mach-O), bytecode (JVM, Dalvik, Python, .NET), archives (ZIP, JAR, APK, TAR, ASAR), and local data stores. Use when source code is missing, obfuscated, or partial and internal models, APIs, hidden behaviors, or error causes must be uncovered.

---

#### `infer`

- **Path:** [`Groups/Research/infer/SKILL.md`](../Groups/Research/infer/SKILL.md)
- **Description:** Disciplined inference from reference projects. Use when the user says "look at X", "infer from X", "do similar to X", "like they did", "use X as reference", or points at another project as a model. Classifies each reference decision by transferability, need-tests it against THIS project, and asks before adopting domain-specific architecture. Kills the "copy whole Y into X" anti-pattern.

---

#### `investigate`

- **Path:** [`Groups/Research/investigate/SKILL.md`](../Groups/Research/investigate/SKILL.md)
- **Description:** Investigate local files, codebases, datasets, and external Agent Skills. Use for high-precision searches across heterogeneous formats, diagnosing unfamiliar architectures, inspecting or comparing Skills from SkillsMP, GitHub, and other public sources, temporarily using or remixing external Skills, and synthesizing evidence into structured reports. Does not install external Skills unless explicitly requested.

---

#### `judge`

- **Path:** [`Groups/Research/judge/SKILL.md`](../Groups/Research/judge/SKILL.md)
- **Description:** Acts as a fair, unbiased judge comparing two or more candidates (libraries, frameworks, tools, architectural approaches, vendors, design options, or any comparable set of choices). Use whenever the user wants a rigorous, evidence-based comparison or recommendation rather than a quick opinion — phrases like "which is better", "compare X vs Y", "help me choose between", "which should I use", "evaluate these options", or "judge these candidates". Always trigger this for "best library for X" or "X vs Y" style questions, even if the user doesn't say "judge" or "compare" explicitly. This skill runs many web searches per candidate across multiple dimensions (ecosystem health, maintenance activity, API design, popularity/adoption, usage patterns, code quality, performance, real-world evaluations) and demands honesty, bravery in stating a real verdict, and zero bias toward any candidate — it never pulls punches to be diplomatic and never recommends something just because it's popular or familiar.

---

#### `libcheck`

- **Path:** [`Groups/Research/libcheck/SKILL.md`](../Groups/Research/libcheck/SKILL.md)
- **Description:** Resolve what a library actually ships TODAY - latest stable, release date, prerelease-ahead?, deprecated? - through a six-layer evidence cascade: the project's own package manager (npm/bun/pip/dotnet/cargo/go, honoring the registry it resolves against), Context7 or equivalent MCP when connected, official registries (npm, PyPI, crates.io, Go, NuGet, RubyGems, Packagist) via scripts/probe_registries.py, GitHub releases and tags, vendor docs and changelogs, then web search for discovery only. Reads full version lists and filters prereleases per ecosystem dialect, so a dist-tag 'latest' beta is never mistaken for stable. Never answers from training memory. Use before pinning a dependency, or as the version-evidence step inside techstack, thebest, pick, packages. Triggers: latest version, version check, still maintained, is X deprecated, what does npm say about X. Not for choosing the stack itself (techstack) or authoring code.
- **Use-case:** Any question whose honest answer changes with time - what version is current, whether a prerelease is newest-but-unstable, whether a package is deprecated - before writing version pins, stack advisories, or dependency recommendations.
- **Usage:** `/libcheck [ecosystem:name (npm:sass, github:ionic-team/ionic-framework, ...) or a library question]`

---

#### `mine`

- **Path:** [`Groups/Research/mine/SKILL.md`](../Groups/Research/mine/SKILL.md)
- **Description:** Runs a deep, budgeted, multi-source dig to understand not just what a class of thing looks like but WHY - and, when asked to decide, runs the options through a fair trial and ranks them. Three modes: read-mining (repos, docs, papers, talks, and their why) ends in a distilled document; run-mining (one identical hard-case trial per candidate) ends in a ranked verdict with a score table; case-mining (a topic's distinct concrete situations, each attested or labeled derived) ends in a coverage-mapped catalog where the count is a target, never padding. The user can direct the how ("/mine this PDF, 100 pages per subagent" is honored literally). Long artifacts get a noise map first; reach pipelines are gated on one real sample. Every source is dated with evidence against the run's declared time-sensitivity. Resumes from plan.md. Trigger on "/mine", mining a topic, resuming a dig, "find the best 5 libraries for X and test them on hard cases", or "enumerate the cases of X". Approve a verified source plan first.
- **Usage:** `/mine [read|run|case] <topic or source> [budget]`

---

#### `pick`

- **Path:** [`Groups/Research/pick/SKILL.md`](../Groups/Research/pick/SKILL.md)
- **Description:** Pick the right PRODUCTION library for a development task instead of hand-rolling it - answers lookup questions from data.csv, a verified catalog across UI pieces, TypeScript correctness, data layer, backend runtime, testing, tooling and CLI. Core stance: a maintained production library beats self-implementation for anything an agent would otherwise build twice (vaul for bottom sheets instead of a DIY sheet; typia/zod for narrowing-validating instead of type gymnastics). Recommends one library with task, why, when_not, and alternatives; records only what was verified against npm/docs, never memory. Triggers: pick a library for X, what should I use for toasts/bottom sheets/drag-drop/validation/jobs, is there a library for this, don't hand-roll this, /pick. Not for deciding a tech stack (techstack), nor for inventing new categories the catalog does not cover without saying so.
- **Use-case:** A task calls for a component or mechanism a library probably already owns — before writing custom code for UI pieces, validation, state, fetching, jobs, CLI UX, tests, or tooling.
- **Usage:** `/pick [<task or keyword>|list|categories|refresh]`

---

#### `reveal`

- **Path:** [`Groups/Research/reveal/SKILL.md`](../Groups/Research/reveal/SKILL.md)
- **Description:** Competitive-intelligence investigation into how unique a project idea actually is: how much already exists, who built it, how well it works, and what genuinely differentiates the proposal. Splits the idea into search axes (never one query), discovers implementations across engines, code hosts, app stores, startup directories, communities, archives and native-language sources - obscure and defunct included - then investigates each competitor on ten dimensions, scores similarity 0-100 with reasons, assesses uniqueness from eight lenses, and ends in an evidence-backed landscape report with a direct verdict. Reports reality even when disappointing; never claims uniqueness from failing to find a competitor. Triggers: "/reveal", "is this idea taken/already built", "how unique is my project", "find competitors for X", "competitive landscape for X", "has anyone built this". Not a general research dig (mine), choosing between known options (thebest), a stack pick (techstack), or a codebase audit (exmaine).
- **Use-case:** The user wants to know how original a project idea is, who the real competitors are (including ones they have not heard of), how differentiated and viable the idea is against what already exists, or asks to "reveal" / investigate the market for an idea before building it. Also /reveal.
- **Usage:** `/reveal [project idea, or a path to a brief/README] + [target countries / languages / platforms if known]`

---

#### `search-deeply`

- **Path:** [`Groups/Research/search-deeply/SKILL.md`](../Groups/Research/search-deeply/SKILL.md)
- **Description:** Perform multi-pass deep technical research and produce implementation-oriented architecture studies for complex systems problems. Use when the user requests very deep research, production-grade architecture analysis, lifecycle design, formal state machines, ownership models, race-condition handling, resource pools, platform constraints, failure-mode analysis, anti-patterns, or any study that must go far beyond shallow answers. Triggers include deep research, architecture study, implementation-oriented, formal state machine, ownership analysis, failure modes, anti-patterns, decision matrix.

---

#### `smelt`

- **Path:** [`Groups/Research/smelt/SKILL.md`](../Groups/Research/smelt/SKILL.md)
- **Description:** Turns a completed mine run — or any corpus of checkpoints, distillations, plans and witness notes — into a durable, evidence-linked knowledge base another agent can consume. Trigger on "/smelt", "smelt the mine", "build a knowledge base from these files", or any request to preserve what was learned across many large files. Works file by file into a running knowledge file, then reconciles folders globally. Verifies every URL the run left behind — exhaustively, never a sample — recording status, the address a redirect landed on, and how a dead link was handled, and reports each source file's smelt yield. Writing is free-form — no template — and every claim stays traceable to its source. Never summarizes sources away, never deletes a finding, always keeps the evidence pointer. Keeps the run's working material in a declared .work/ zone, and scripts/smelt_check.py measures what eyeballing cannot: redirect chains, every quote span vs the cached corpus, undeclared files, counts that disagree with the tree.
- **Usage:** `/smelt <source folder> into <destination>`

---

#### `techstack`

- **Path:** [`Groups/Research/techstack/SKILL.md`](../Groups/Research/techstack/SKILL.md)
- **Description:** Recommend a technology/framework/library/tech stack (mobile, web, backend, desktop, infra) in any language or platform via rigorous, current, requirements-driven evaluation, never memorized popularity. Trigger on "recommend a tech stack", "React Native vs Flutter", choose/add/replace-tech requests. Discover by topic search, never memory; classify by scope; weigh consolidated vs specialists; count only features the project will use. Pin every capability claim to the candidate's latest stable version (from registry/releases, not memory) and ground it in real-world proof - before calling a capability awkward, find a real app that does it. Surface parity is not implementation parity - probe how daily-used capabilities are delivered. Compare via a yes/no capability matrix; split a product's distinct modes into separate candidate rows. Weigh the dimensions that matter; state trade-offs honestly. Two modes: normal (primary tech plus close dependencies) and ultra (every real need), on "ultra"/"full coverage".
- **Usage:** `/techstack [normal|ultra] <what to choose or evaluate>`

---

#### `thebest`

- **Path:** [`Groups/Research/thebest/SKILL.md`](../Groups/Research/thebest/SKILL.md)
- **Description:** Evidence-based option choice for THIS project: gather proof, hand the user a verdict - "this is likely best for us, based on these tests and research" - and stop; the USER decides (dtb is the reverse). Frame hard constraints first (stack, platform, license, AGENTS.md) and eliminate violating options visibly, before testing. List ALL viable ways (user candidates, ecosystem standards, codebase precedents, lesser-known families), never a remembered shortlist. Map each criterion to its evidence: numbers -> /benchmark (real data, isolated environments), actual library behavior -> /learning-test, facts -> research (context7 if installed, else version-matched docs), fit -> argued; many decisions are pure research - a forced benchmark is fake rigor. Verdict carries confidence, runner-up with its flip condition, untested items. Use for "which approach/library for X", design forks, A-vs-B. Not fresh-stack picks (techstack), the measurement engine (benchmark), or an HTML decision page (decide).
- **Use-case:** The user asks which method/library/approach to use for something, presents candidates to choose between, or a design fork needs an evidence-based verdict; also /thebest.
- **Usage:** `/thebest [the decision, known options, and project constraints if already stated]`

---


### Tooling

#### `find-skills`

- **Path:** [`Groups/Tooling/find-skills/SKILL.md`](../Groups/Tooling/find-skills/SKILL.md)
- **Description:** Helps users discover and install agent skills when they ask questions like "how do I do X", "find a skill for X", "is there a skill that can...", or express interest in extending capabilities. This skill should be used when the user is looking for functionality that might exist as an installable skill.

---

#### `generalize`

- **Path:** [`Groups/Tooling/generalize/SKILL.md`](../Groups/Tooling/generalize/SKILL.md)
- **Description:** Convert closed inventories into open patterns. Use when a spec, structure doc, API list, config catalog, or tree lists concrete items as if they are the complete set — rewrite as growth rules + shape + illustrative examples so a reader extends instead of replicating. Applies to any document type: file trees, endpoint registries, component catalogs, database schemas, route tables, feature lists, enum definitions.
- **Use-case:** When a document presents a list or tree that implies nothing else should exist, when an agent is about to write a spec that enumerates concrete items without stating the rule for the next one, or when the user says "generalize", "make it a pattern", "not a closed set", "etc", "abstract the idea", or complains that a spec reads like an inventory.
- **Usage:** `/generalize [the file or passage to generalize, or 'audit <path>' to scan a docs tree for closed-set anti-patterns]`

---

#### `polyglot`

- **Path:** [`Groups/Tooling/polyglot/SKILL.md`](../Groups/Tooling/polyglot/SKILL.md)
- **Description:** Teaches AI agents how to design and author universal, general, and language-agnostic agent skills, and how to write balanced, representative polyglot code examples. Use when creating or refactoring agent skills, coding standards, templates, or architectural specifications.

---

#### `revoke`

- **Path:** [`Groups/Tooling/revoke/SKILL.md`](../Groups/Tooling/revoke/SKILL.md)
- **Description:** Revoke an artifact’s links to a specific project, person, customer or deployment while preserving its substance. Use before sharing reports, specs, configs, logs or screenshots: identify specific data (names, IDs, endpoints, secrets, dates, paths), apply [redact] [pseudonymize] [generalize] [aggregate] [keep] using one substitution map, then verify leaks, metadata and argument integrity. If nothing identifies the origin, make no changes and ship byte-identical with a clean report. Cosmetic rewording is editing, not revocation. Modes: /revoke partially masks values (A****) for owner-view screens, never secrets; /revoke image covers visible identifiers with opaque blocks (never blur) and strips metadata. Stack-neutral and identity-neutral. Never conceal wrongdoing, evade legal holds, remove safety notices or erase accountability. Always preserve the original.
- **Use-case:** The user asks to sanitise, redact, anonymise, de-identify, genericise or "remove anything that identifies our project/customer" from a document, passage, config, log, screenshot, image or case study before sharing or reusing it. Also /revoke, /revoke partial (owner-recognition masks), /revoke image (pixel-level redaction of a picture).
- **Usage:** `/revoke [artifact or path] + [where it is going] | partial: [values] + [who will see them] | image: [image path] (+ regions, else revoke all visible identity)`

---


### Standalone (repository root)

#### `ac`

- **Path:** [`ac/SKILL.md`](../ac/SKILL.md)
- **Description:** Apply the Abstraction–Concrete (AC) pattern to documentation and source code. Give every shared concept ONE abstract owner (its definition, named slots, closed vocabulary, thresholds, defaults) and make every place that uses it concrete (it fills the slots, picks from the vocabulary, records exceptions). Scans all files for opportunities (the same rule or definition repeated, blocks duplicated with only literals changed, magic numbers/strings/colors, parallel switch/if chains on the same options, copy-pasted components, repeated tables, one term defined in several places, configs that differ only by overrides), ranks them, and applies them without changing behaviour or meaning, verifying every step. Use whenever the user mentions DRY, duplication, drift, single source of truth, consolidating, extracting constants, config, shared components or a glossary, "the same rule is in many places", "make this more maintainable", abstraction vs concrete, or `/ac`, even if they never say "refactor".

---

#### `analysis`

- **Path:** [`analysis/SKILL.md`](../analysis/SKILL.md)
- **Description:** Describe the charts a system needs as an organized `analysis/` documentation tree. For every chart it records the question it answers, the data it needs, how each number is calculated, what the viewer sees (axes, marks, states, interactions) and how it behaves at scale. Give it a source (an HTML or prototype file, a codebase, a running app, screenshots, a spec or a description) and ask, for example, "create docs /analysis about this html file". Use whenever the user wants charts, dashboards, visualizations or analytics flows documented, specified, planned or explained, asks how a chart's numbers are computed or what data it needs, or wants empty, low-data, huge-data or interaction behaviour written down, or mentions `/analysis`, even if they never say "documentation". It discovers the project first, verifies data instead of assuming it, asks about anything the project cannot tell it (number display, volumes, thresholds, definitions), and writes stack-neutral pseudo-code, never chart-library code.

---

#### `bugfree`

- **Path:** [`bugfree/SKILL.md`](../bugfree/SKILL.md)
- **Description:** Bugfree is a language-agnostic defensive coding discipline that removes a class of silent bugs by making every micro-decision (trim/case-fold, null vs empty vs omitted, number/date/money formatting, plurals, fallback glyphs, canonical forms of codes, "stale vs missing", formulas with a rule) exactly once in a named single-origin helper, or one engine plus a table of business-scenario profiles, instead of inline in many files. Use whenever the user mentions "bugfree", or when writing, reviewing, refactoring or auditing code in ANY language that repeats small operations inline (trim/lower, parseFloat/float(), toFixed/round, clock reads, `x == null || x == ""`, manual plurals), when logic must be shared between files, services, apps or platforms, when null/empty/omitted semantics are unclear, or when designing format/normalize helpers or business functions like formatNAV. Trigger even without the word "bugfree" when the user describes drift ("file A does it differently than file B").

---

#### `clean-architecture`

- **Path:** [`clean-architecture/SKILL.md`](../clean-architecture/SKILL.md)
- **Description:** Enforces the complete Clean Architecture canon for AI coding agents across TypeScript, Python, Go, Rust, C#, Java, and C/C++ in six domains: dependency-rule boundaries and two-speed circles (core), the locked-oracle test boundary (testing), screaming components and ADP/SDP/SAP metrics (structure), details isolation with spikes and bounded safety constraints (details), balanced coupling and service economics (boundaries), and the principles canon - SOLID, mutability, deep modules, keeping options open (principles). Backed by six deterministic harnesses (76 rules), hooks, contracts, and evals. Use when scaffolding or refactoring services, reviewing PRs for architectural drift, designing test/component/boundary structure, or installing automated architecture checks. Not for CSS, naming, or throwaway scripts.
- **Use-case:** Scaffolding or modifying services, features, endpoints, or modules; refactoring fat controllers, ORM-coupled business logic, or fragile/mock-heavy tests; reviewing PRs or diffs for architectural drift; deciding coupling vs. decoupling, monolith vs. services, component placement, or where a detail (DB, web framework, vendor SDK, LLM SDK) belongs; designing test boundaries, Testing APIs, or Contract-Verified Fakes; auditing SOLID, mutability, deep-vs-shallow modules, or keeping options open; or installing automated architecture checks and hooks.
- **Usage:** `/clean-architecture [core|testing|structure|details|boundaries|principles] [target path or task]`

---

#### `design-algorithm`

- **Path:** [`design-algorithm/SKILL.md`](../design-algorithm/SKILL.md)
- **Description:** Design a bespoke algorithm, scheduler, policy or control mechanism for one specific project by reasoning from its requirements instead of recalling a textbook answer. The agent sets aside "this looks like X", states hypotheses, tests them with arithmetic and simulation, finds where the design breaks, then designs fixes with explicit guarantees. Use this skill whenever the user asks to design, plan, invent or tune an algorithm or mechanism for their own workload - scheduling, polling or refresh cadence, rate limiting, prioritisation, queueing, batching, caching or eviction policy, retry and backoff, load shedding, ranking, allocation, sync strategies - or says things like "how should this behave under load", "will this starve", "how do I avoid this collapsing at scale", "design the logic for...". Also use it when a first-draft design needs stress-testing. Do NOT use it for implementing a well-known algorithm (sorting, searching, graph traversal) or for pure code review.

---

#### `design-patterns`

- **Path:** [`design-patterns/SKILL.md`](../design-patterns/SKILL.md)
- **Description:** Select, disambiguate, architect, implement, and audit software design patterns across classical and modern engineering (140+ patterns & variants): all 23 Gang of Four (GoF) patterns and every variant; Enterprise, DDD & Database Scaling patterns (Repository, UoW, Outbox, Sharding, Multi-Tenancy, Expand-Contract); UI & Frontend architectures (MVC, MVP, MVVM, MVI/UDF, VIPER, RIBs, Islands, Optimistic UI); System Architectures (Hexagonal, Clean, Vertical Slice, Modular Monolith, Cell-Based, CQRS, Event Sourcing); Enterprise Integration (EIP), Cloud & Resilience patterns (Circuit Breaker, Bulkhead, Hedged Requests, Retry Budget, Claim Check, Saga, Strangler Fig, Canary/Feature Flags); Concurrency, Parallelism & Resource Lifecycle patterns (RAII, Intent vs Actual FSM, Generation/Epoch Tokens, Fencing Tokens, Actor, Reactor/Proactor, Structured Concurrency); Game & Data-Oriented patterns (ECS, SoA, Spatial Partition, Dirty Flag, Double Buffer, Bytecode VM); Functional & AI Agent patterns (ADTs, Railway Result, Functional Core, Lenses, ReAct, Plan-Execute, Orchestrator-Workers, Guardrails); Testing & Security patterns (Meszaros Test Doubles, Humble Object, Contract Testing, PDP/PEP, Zero Trust). Use when designing systems, choosing pattern variants, refactoring coupled code, preventing failure modes, or reviewing architectures in any language.

---

#### `diagram`

- **Path:** [`diagram/SKILL.md`](../diagram/SKILL.md)
- **Description:** Generate interactive, editable, high-resolution exportable HTML diagrams powered by the Universal Interactive Diagram Studio (AntV X6 engine). Use whenever the user invokes /diagram (such as "/diagram flowchart", "/diagram use-case", "/diagram activity", "/diagram architecture", "/diagram state", "/diagram er") or asks to create, draw, visualize, or export an interactive diagram, flowchart, use-case diagram, UML activity diagram, swimlane workflow, system architecture diagram, state machine, or node-and-edge graph.

---

#### `dont-hold-back`

- **Path:** [`dont-hold-back/SKILL.md`](../dont-hold-back/SKILL.md)
- **Description:** Activates maximal-effort, best-solution mode for a task. Use when the user invokes /dont-hold-back, says don't hold back, go all out, give me the best possible result, or asks for the optimal/complete/professional version of a piece of work. The agent stops optimizing for speed, minimal diff, or caution and instead pursues the strongest achievable outcome — deeper analysis, bolder refactors, better architecture, fuller test and polish coverage — verified to the highest bar the task admits. Not for read-only questions, brainstorming, or requests that explicitly ask for a quick or minimal fix.
- **Usage:** `/dont-hold-back [task or goal to pursue at full ambition]`

---

#### `ff`

- **Path:** [`ff/SKILL.md`](../ff/SKILL.md)
- **Description:** Feature flags done right, sized to the project. Add, close, reopen, retire or audit feature flags/toggles/kill switches with no leaks, ON/OFF tests, per-platform targeting (web, iOS/Android, desktop), and a Flag Dossier so a closed feature can be reopened months later without git archaeology. Scales from a solo project (lite) to 100+ flags across teams (scale - naming hierarchy, parent/child, registry, cleanup tickets, CI). Use whenever the user mentions feature flag/toggle, kill switch, dark launch, percentage rollout, canary, "turn off/hide/close/pull a feature", "bring back/re-enable the feature we disabled", "clean up old flags", "too many flags", flag naming/registry, or per-platform on/off, even without the word "flag". Also when about to strip or comment out large code for a feature that may return. Arabic triggers include فيتشر فلاج, قفل فيتشر, FF.

---

#### `full-access-mode`

- **Path:** [`full-access-mode/SKILL.md`](../full-access-mode/SKILL.md)
- **Description:** Grants the agent full autonomous execution authority to accomplish a goal end-to-end without stopping for routine permission prompts. Use when the user invokes /full-access-mode, enables full access or autonomous mode, or tells the agent to do whatever it takes to unblock a task such as downloading external binaries, installing tools, creating test credentials for end-to-end testing, spinning up services, or resolving environment blockers independently. Do not use for read-only reviews, brainstorming, or requests asking for a plan before taking action. When high-authority actions are taken (system-wide or global changes such as switching the system GDK/SDK/toolchain version, OS packages or config, external binaries, credentials on external services), records each one in a Full Access Mode.md ledger; writes nothing when only routine project-local work happened.
- **Usage:** `/full-access-mode [task or goal to execute autonomously]`

---

#### `logos`

- **Path:** [`logos/SKILL.md`](../logos/SKILL.md)
- **Description:** Library of 100 production-ready SVG brand marks for the SNDUK investment funds platform. Use when the user needs a logo, brand mark, app icon, or animated SVG emblem for SNDUK or a similar fintech brand, wants to browse or pick a logo variation, or needs the static master and animated pair of a mark. Covers English, Arabic, bilingual lockups, and square monograms across distinct animation styles. Includes an offline review gallery and a machine-readable manifest. Not for generating new logo artwork from scratch or for non-SNDUK brands.
- **Usage:** `/logos [brand keywords, category, or slug] [en|ar|bilingual|monogram]`

---

#### `native`

- **Path:** [`native/SKILL.md`](../native/SKILL.md)
- **Description:** Design, architect, implement, audit, and verify genuinely native-feeling mobile experiences across iOS and Android (Swift/SwiftUI/UIKit, Kotlin/Jetpack Compose/Views, React Native, Flutter, Ionic/Capacitor/WebView, and mobile web/PWA). Use whenever building, refactoring, or auditing mobile interactions, cross-platform iOS/Android adaptations, bottom sheets, drawers, dialogs, navigation stacks, contextual authentication gates and workflow resumption, gestures, springs, haptics, mobile forms, keyboard choreography, safe areas, startup/splash handoff, lists, media/audio focus, offline resilience, lifecycle restoration, accessibility, or running a /native audit.

---

#### `prompt`

- **Path:** [`prompt/SKILL.md`](../prompt/SKILL.md)
- **Description:** Compile rough, brief, typo-ridden, or mixed-language task notes into a sharp, production-grade execution prompt for coding agents, written in whatever language the user is working in. Use whenever the user asks to improve, rewrite, expand, or compile a prompt (e.g., "/prompt", "new prompt", "rewrite this prompt", "improve my prompt"). Operates standalone from the user's message without inspecting a repository, scales depth proportionally to task size, asks clarifying questions when critical details are missing, expands implicit domain requirements beyond any fixed checklist, binds explicit obligations vs. prohibitions, and closes with a binary Definition of Done.

---

#### `pythonic`

- **Path:** [`pythonic/SKILL.md`](../pythonic/SKILL.md)
- **Description:** Write, refactor, review, and architect idiomatic, production-grade Python 3.12+ (through 3.14) code using Python's native data model, modern static typing (Protocol, PEP 695 generics, TypeIs, ParamSpec), stdlib data structures, functional composition, concurrency primitives, security/testing/logging discipline, and modern design patterns. Use when writing new Python modules, packages, APIs, or AI agents; refactoring Java/C#-style OOP boilerplate; reviewing Python code quality; choosing data structures or concurrency models; or auditing codebases for non-Pythonic anti-patterns.

---

#### `repo-files`

- **Path:** [`repo-files/SKILL.md`](../repo-files/SKILL.md)
- **Description:** Repository-files battery — a router over two internal methods. Routes any standard repo file request to the method that owns it: `readme` (README.md — evidence-grounded project introductions) and `conventions` (LICENSE, NOTICE, CITATION.cff, AUTHORS/CONTRIBUTORS, CHANGELOG, SECURITY.md, security.txt, CODEOWNERS, GOVERNANCE, MAINTAINERS, CONTRIBUTING, CODE_OF_CONDUCT, SUPPORT, issue/PR/discussion templates, ACCESSIBILITY, FUNDING.yml, ARCHITECTURE, ROADMAP, .editorconfig, .mailmap, .gitignore, .gitattributes). The documentation baseline trio — README.md + INSTALL.md + USAGE.md — is the major priority for any project, with strict ownership: README never carries install or usage detail. Use for repo health or community files, open-source setup, convention-file audits, README creation or refresh. Not AGENTS.md (agents-md), full architecture suites (architecture), or code changes.
- **Usage:** `/repo-files [readme|conventions] <file-or-audit>`

---

#### `topology`

- **Path:** [`topology/SKILL.md`](../topology/SKILL.md)
- **Description:** Discover, stress-test, and enforce a project's root folder topology and top-level architectural tiers directly from the product's ontological nature rather than applying boilerplate stereotypes (features/, modules/, Clean Architecture, generic monorepo splits, or borrowed folder names from other architectures). Enforces a strict Zero-Assumption Protocol (inspects existing repositories first, tags every claim as [OBSERVED], [USER-CONFIRMED], or [UNVERIFIED], and blocks finalizing until critical unknowns are confirmed) and an Anti-Anchoring / Minimum-Viable-Tiers rule so folder names and tier counts are earned strictly from this product's confirmed tensions. Uncovers subtle inter-tier seams when present (live authority sync channels, non-commutative intent arbitration vs CRDT, control-flow inversion, lifecycle handoffs, and zero-domain purity), audits hidden first-class citizens, and produces an enforceable Topology ADR with static boundary rules. Use when designing a new repository or workspace layout, deciding top-level folder structure, refactoring messy root directories, partitioning runnable targets and architectural boundaries, or when asked "how should we structure this project?" or /topology. Do not use for file-internal code style, component CSS styling, SQL table schema design, or low-level algorithm implementation.

---

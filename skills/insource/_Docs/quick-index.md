## Quick Index

### Agent

- [amongus](../Groups/Agent/amongus/SKILL.md) â€” Tiny awareness skill: the project has another agent working in it besides you. Edits you did not make, files that changed since you last read them, a hunksâ€¦
- [bequeath](../Groups/Agent/Bequest/bequeath/SKILL.md) â€” End-of-session asset harvesting: review the whole conversation, propose what is worth keeping, and turn approved work into tested, reusable assets in theâ€¦
- [context](../Groups/Agent/Session/context/SKILL.md) â€” Project-context reconstruction â€” build a reliable mental model of a project from all available artifacts (docs, source, config, git history with a 5-commitâ€¦
- [flush](../Groups/Agent/Session/flush/SKILL.md) â€” Agent continuity capture, manual â€” persist working state before session end, environment change, loss, milestone, handoff, or when the conversation grew tooâ€¦
- [heir](../Groups/Agent/Bequest/heir/SKILL.md) â€” Acknowledge the legacy of previous agents before rebuilding anything. At the start of a task, if the project has a `bequest/` directory, open its INDEX, decideâ€¦
- [how-to-do](../Groups/Agent/how-to-do/SKILL.md) â€” Maintains a persistent .htd/ folder of generalized "how to do X in this codebase" procedures, so multi-step tasks are done the same correct way every timeâ€¦
- [mistakes](../Groups/Agent/mistakes/SKILL.md) â€” A personal, growing log of mistakes already made or observed, with where each one shows up and how to fix it. Use when the user says mistakes, check myâ€¦
- [persona](../Groups/Agent/persona/SKILL.md) â€” Construct deep, professional, context-aware personas for subagents of any role â€” not just a job title, but a full behavioral specification of how the agentâ€¦
- [recall](../Groups/Agent/recall/SKILL.md) â€” Recall, in two modes, on one rule: report only what you can actually find. Mode A answers "do you remember when I said X?", "did I mention Y?", or /recallâ€¦
- [subagent](../Groups/Agent/subagent/SKILL.md) â€” Create high-quality professional prompts for sub-agents. Use when the main agent needs to delegate work to a specialized sub-agent or worker. Produces aâ€¦

### Audit

- [anti-slop](../Groups/Audit/anti-slop/SKILL.md) â€” Review UI and product-design quality for a page, selected routes, an application, or a repository. Use when asked to find, explain, prioritize, or guideâ€¦
- [antipattern](../Groups/Audit/antipattern/SKILL.md) â€” Investigates a software project, researches the engineering anti-patterns that matter for its stack, gathers evidence from code, architecture, business rulesâ€¦
- [crosscheck](../Groups/Audit/crosscheck/SKILL.md) â€” Cross-check a task, codebase, or research question by blind orthogonal discovery: dispatch N isolated subagents (N >= 2), each engineered with a distinctâ€¦
- [deep-audit](../Groups/Audit/deep-audit/SKILL.md) â€” End-to-end self-consistency loop for a project whose artifacts disagree with themselves: fan out read-only census subagents over non-overlapping slicesâ€¦
- [exmaine](../Groups/Audit/exmaine/SKILL.md) â€” Examine a project from the inside out, starting at AGENTS.md: follow every doc path it declares (design docs, units, glossary, commitments, decisions, skillâ€¦
- [ladder](../Groups/Audit/ladder/SKILL.md) â€” Find, design and harden ladders: ordered decision structures where rungs (a condition paired with an outcome) are evaluated in one order until something wins.â€¦
- [packages](../Groups/Audit/packages/SKILL.md) â€” One run, two jobs over a project's dependencies, any ecosystem (JS/TS, Python, Go, Rust, JVM, .NETâ€¦) and any project shape. Job 1 â€” redundancy audit:â€¦
- [please-verify](../Groups/Audit/please-verify/SKILL.md) â€” Broad verification of a project or delivered body of work - not just the last step - answering one question: is the work actually complete and sufficientlyâ€¦
- [pvc](../Groups/Audit/pvc/SKILL.md) â€” Role-based UI construction (Page â†’ View â†’ Component, plus Decoration, Aligner, UI Element, Rendition) â€” framework-agnostic architecture for building orâ€¦
- [seo](../Groups/Audit/seo/SKILL.md) â€” Universal 100-point on-page SEO playbook for ANY web stack (Next.js, SvelteKit, Nuxt, Blazor, ASP.NET, Rails, Laravel, Django, Dioxus, Leptos, Astro, Hugo,â€¦
- [states](../Groups/Audit/states/SKILL.md) â€” Classify any fact an app consults as a State or a Condition, decide who owns it, and settle whether a consumer may read it or must create it. Use when decidingâ€¦
- [treat](../Groups/Audit/treat/SKILL.md) â€” Evaluate how adopted tools and libraries want to be used and recommend structure or adaptations that respect their model - concepts, patterns, constraints.â€¦

### Code

- [code-review](../Groups/Code/code-review/SKILL.md) â€” Review the changes since a fixed point (commit, branch, tag, merge-base) on two separated axes run as parallel subagents and aggregated side by side, neverâ€¦
- [dbug](../Groups/Code/dbug/SKILL.md) â€” Debug any problem in any codebase, any language â€” bug, error, exception, crash, 500, timeout, wrong/missing/duplicate data, regression, "worked before", "worksâ€¦
- [fix](../Groups/Code/fix/SKILL.md) â€” After root-cause diagnosis with dbug, resolve the problem and improve the relevant implementation so the same or similar problems become easier to identify,â€¦
- [gh](../Groups/Code/gh/SKILL.md) â€” All GitHub CLI/Actions work in one router: fix failing CI/PR checks (gh pr checks, gh run view --log-failed, bundled inspect_pr_checks.py; classifyâ€¦
- [implement](../Groups/Code/implement/SKILL.md) â€” Mandatory pre-coding protocol before ANY task that writes, modifies, or implements code - language-agnostic. Three gates, in order: (1) a coding brief namingâ€¦
- [refactor](../Groups/Code/refactor/SKILL.md) â€” Surgical code refactoring that improves structure and maintainability without changing behavior. Use when the user says refactor this, clean up this code, fixâ€¦
- [test](../Groups/Code/test/SKILL.md) â€” General testing principles and ethics for any test the agent writes or reviews â€” unit, integration, contract, e2e, property, invariant, regression, orâ€¦
- [update](../Groups/Code/update/SKILL.md) â€” Change something everywhere it lives, leaving no stale copy behind. Use for ANY change request: reword copy or docs; rename a term, identifier, file, route, orâ€¦

### Crawl

- [capture](../Groups/Crawl/capture/SKILL.md) â€” Capture visuals, files, data, or design from designs, sites, pages, and apps, invoked as `/captureâ€¦
- [educate](../Groups/Crawl/Scraping/educate/SKILL.md) â€” Turns documentation retrieved by the Scrape skill into a pruned, project-relevant, indexed, version-aware knowledge base so the agent never has to re-read orâ€¦
- [fahlwy](../Groups/Crawl/fahlwy/SKILL.md) â€” Over-smart asset-source hunter. Find and PROVE a required number of working free asset sources (images, avatars, video, audio, icons, fonts, PDF books, brandâ€¦
- [scrape](../Groups/Crawl/Scraping/scrape/SKILL.md) â€” Fetch full framework documentation as clean local Markdown files. Commands per framework (currently `ionic` covering all guide pages + every API componentâ€¦

### Decision

- [contract](../Groups/Decision/contract/SKILL.md) â€” Documents who owns what across architectural layers as tiny, precise contract files in <docs>/contract/: one responsibility per file, ownership either OoUâ€¦
- [decide](../Groups/Decision/decide/SKILL.md) â€” Helps the user choose between candidates (software in any language or platform, databases, tools, cloud services, products, approaches) by researching themâ€¦
- [dtb](../Groups/Decision/dtb/SKILL.md) â€” Do the Best: decide HOW the work is done while the user keeps owning WHAT is to be built. Use when the user hands over a goal, prototype or reference withoutâ€¦
- [iwts](../Groups/Decision/iwts/SKILL.md) â€” Autonomous ownership mode â€” "I Want to Sleep". Invoke when the user says iwts, "I want to sleep", "take over", "finish it while I'm away", or delegates theâ€¦
- [thebest](../Groups/Decision/thebest/SKILL.md) â€” Evidence-based option choice for THIS project: gather proof, hand the user a verdict - "this is likely best for us, based on these tests and research" - andâ€¦

### Design

- [bleed](../Groups/Design/bleed/SKILL.md) â€” Convert a web UI between layout registers - full-bleed page, framed cards, or hybrid - and fix the "document inside an app" smell where a page wraps itself inâ€¦
- [denoise](../Groups/Design/denoise/SKILL.md) â€” Transforms crowded, noisy, visually overwhelming UIs into calm, readable, professional interfaces that are easier to use, not just nicer to look at, at one ofâ€¦
- [pages](../Groups/Design/pages/SKILL.md) â€” A product's complete page universe: one skill, three modes, one route tree. /pages main plans the core-screen inventory, pruning a 492-row 30-disciplineâ€¦
- [parity](../Groups/Design/parity/SKILL.md) â€” Framework for closing the gap between a design mockup (HTML/CSS, Figma export, or reference image) and what actually renders on a real device/emulator, for anyâ€¦

### Favor

- [design-taste-frontend](../Groups/Favor/design-taste-frontend/SKILL.md) â€” tasteskill 2.5.1, the anti-slop frontend skill. Builds professional company websites at the level of figma.com and x.ai: plain copy in a voice of its own, oneâ€¦
- [taste](../Groups/Favor/taste/SKILL.md) â€” Smart design router skill that clarifies user intent to route to either ui-taste (apps/dashboards/iOS) or design-taste-frontend (landing pages/showcases).
- [ui-taste](../Groups/Favor/ui-taste/SKILL.md) â€” Give your coding agent better UI taste. Build and polish web and iOS interfaces with Uizze's anti-ui-slop playbooks and optional real-product references. Useâ€¦

### Files

- [document](../Groups/Files/document/SKILL.md) â€” Markdown documents: five jobs, the default entry whenever a task produces, restructures, shortens or rewords a document - self-invoked. WRITE a new documentâ€¦
- [pdf](../Groups/Files/pdf/SKILL.md) â€” Use this skill whenever the user wants to do anything with PDF files, in either of its two modes. READ mode: extract text from a PDF into .txt withâ€¦

### Generalize

- [generalize](../Groups/Generalize/generalize/SKILL.md) â€” Convert closed inventories into open patterns. Use when a spec, structure doc, API list, config catalog, or tree lists concrete items as if they areâ€¦
- [polyglot](../Groups/Generalize/polyglot/SKILL.md) â€” Teaches AI agents how to design and author universal, general, and language-agnostic agent skills, and how to write balanced, representative polyglot codeâ€¦
- [revoke](../Groups/Generalize/revoke/SKILL.md) â€” Sanitise an artifact by revoking what ties it to a specific project, person, customer or deployment: the substance survives, the identity does not. Use when aâ€¦

### Git

- [branch](../Groups/Git/branch/SKILL.md) â€” Plans, names, and safely runs Git branches, including repositories several agents share. Three situations differ: alone; beside other agent processes (a secondâ€¦
- [commit](../Groups/Git/commit/SKILL.md) â€” Professional git commits, in two modes. GUIDE (default, writes nothing): detect the repo's incumbent convention from its history, split work into atomic units,â€¦
- [diffs](../Groups/Git/diffs/SKILL.md) â€” Read git diffs like evidence, not text: triage huge diffs and search diff history. Establishes the right baseline (A..B vs A...B, worktree/staged/HEAD, mergeâ€¦
- [merge](../Groups/Git/merge/SKILL.md) â€” Merge any two histories safely - merge, rebase, cherry-pick, revert-of-merge, recovery - verified by scripts/merge_lab.sh (47 scenarios plus real replays). Aâ€¦

### Prospecting

- [mine](../Groups/Prospecting/mine/SKILL.md) â€” Runs a deep, budgeted, multi-source dig to understand not just what a class of thing looks like but WHY - and, when asked to decide, runs the options tâ€¦
- [smelt](../Groups/Prospecting/smelt/SKILL.md) â€” Turns a completed mine run â€” or any corpus of checkpoints, distillations, plans and witness notes â€” into a durable, evidence-linked knowledge base anâ€¦

### Search

- [dig-binary](../Groups/Search/dig-binary/SKILL.md) â€” Universal software reverse engineering and black-box system inspection across all layers: web/JS bundles, runtime tracing, network protocols, native binariesâ€¦
- [investigate](../Groups/Search/investigate/SKILL.md) â€” Investigate local files, codebases, datasets, and external Agent Skills. Use for high-precision searches across heterogeneous formats, diagnosing unfamiliarâ€¦
- [search-deeply](../Groups/Search/search-deeply/SKILL.md) â€” Perform multi-pass deep technical research and produce implementation-oriented architecture studies for complex systems problems. Use when the user requestsâ€¦

### Special

- [display-to-user](../Groups/Special/display-to-user/SKILL.md) â€” Use this skill whenever you (Claude) are running as a remote coding agent and the user asks you to "show", "display", "let me see", or "give me a link to see"â€¦
- [scraper-optimizer](../Groups/Special/scraper-optimizer/SKILL.md) â€” Universal systems engineering standards, architectural patterns, and cross-runtime playbooks for high-throughput, memory-bounded web scrapers and dataâ€¦
- [tray-inspection](../Groups/Special/tray-inspection/SKILL.md) â€” Comprehensive workflow and Win32 inspection procedures for Windows system tray items, including listing active tray icons, reading explorer toolbar memory,â€¦
- [viz-planning](../Groups/Special/viz-planning/SKILL.md) â€” Use this skill when planning, designing, or architecting a data visualization system, dashboard, chart component, reporting tool, or analytics app â€” anythingâ€¦

### Talk

- [chat](../Groups/Talk/chat/SKILL.md) â€” Relaxed conversation mode the user starts and ends. The user wants to talk something through, not get work done: the agent listens, answers in short plainâ€¦
- [explain](../Groups/Talk/explain/SKILL.md) â€” Explain things in the easiest way to understand, defining any heavy or technical word the moment it's used â€” e.g. "zero-day (a security flaw nobody has fixedâ€¦
- [grill-me](../Groups/Talk/grill-me/SKILL.md) â€” Grill the user relentlessly about a plan, decision, or idea. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrases.
- [honest](../Groups/Talk/honest/SKILL.md) â€” Answers honestly instead of agreeably, and says what it understood before it judges anything. Use when the user asks 'can this really work', 'will this work',â€¦
- [idk](../Groups/Talk/idk/SKILL.md) â€” Use this skill whenever the user directly signals they don't know what they want or need â€” phrases like "idk", "I don't know", "not sure what I need", "I don'tâ€¦
- [inquire](../Groups/Talk/inquire/SKILL.md) â€” Build a rich, interactive question page (HTML) when the agent must get several important decisions from the user before or during work. Use it when there are 2â€¦
- [judge](../Groups/Talk/judge/SKILL.md) â€” Acts as a fair, unbiased judge comparing two or more candidates (libraries, frameworks, tools, architectural approaches, vendors, design options, or anyâ€¦
- [tldr](../Groups/Talk/tldr/SKILL.md) â€” Answer in the shortest honest form instead of the usual full explanation â€” a word, a phrase, or one short sentence, with no preamble, hedging, or recap of whatâ€¦
- [walkthrough](../Groups/Talk/walkthrough/SKILL.md) â€” Slow, step-by-step mode for working through a big or confusing problem (a project, a decision, a messy situation) at a steady, unhurried pace instead ofâ€¦

### Viber

- [agents-md](../Groups/Viber/agents-md/SKILL.md) â€” Creates/audits AGENTS.md - agent rulebook: obligations+references not docs, rules/ per-topic referenced is the recommendation, inline stays valid; one ownerâ€¦
- [architecture](../Groups/Viber/architecture/SKILL.md) â€” Orchestrates and drafts an application's complete technical architecture documentation suite across 12 pillars - language conventions, error handling contracts, visual UI/interaction,â€¦
- [commitments-md](../Groups/Viber/commitments-md/SKILL.md) â€” Creates and maintains COMMITMENTS.md - the project's declared goals, priorities and trade-offs - or a small Commitments section in AGENTS.md when tiny.â€¦
- [glossary-md](../Groups/Viber/glossary-md/SKILL.md) â€” Maintains one unambiguous project vocabulary in alphabetical blocks. A block is earned when a word carries project-specific meaningâ€¦
- [idea-md](../Groups/Viber/idea-md/SKILL.md) â€” Turns a raw project prompt - any language, any mess - into IDEA.md: the project's complete idea document, readable by anyone, technical or not. First theâ€¦
- [readme-md](../Groups/Viber/readme-md/SKILL.md) â€” Create, review, and update professional README files grounded in the actual project, never in assumptions or nonexistent features. Use when asked to write,â€¦
- [steering](../Groups/Viber/steering/SKILL.md) â€” Interactive documentation architecture and steering taxonomy skill. Transforms project requirements or legacy documentation into the Two-Tier Steering Taxonomyâ€¦
- [system-md](../Groups/Viber/system-md/SKILL.md) â€” Produces and maintains SYSTEM-COMPONENTS.md for a confirmed application: an architectural inventory of the functional building blocks - subsystems, services,â€¦
- [units-md](../Groups/Viber/units-md/SKILL.md) â€” Generates, refreshes, and audits a project's UNITS.md - the index of reusable units an agent reads before implementing, so it extends what exists instead ofâ€¦

### Video

- [create-video](../Groups/Video/create-video/SKILL.md) â€” Turn a vague video request into locked, numeric direction, then lay out, verify and deliver a professional video project. Loads after the hyperframes entryâ€¦
- [watch-video](../Groups/Video/watch-video/SKILL.md) â€” Watch a video by reconstructing it from frames plus a timestamped transcript, measure how objects move through it, and write structured markdown notes.â€¦

### Standalone (repository root)

- [animation](../animation/SKILL.md) â€” Animation battery â€” a router over three internal methods. Routes any motion request to the method that holds the functionality: `life` (UI motion â€”â€¦
- [assets](../assets/SKILL.md) â€” Battery-Skill for a project's imagery pipeline: plan the bill of materials, generate the masters, conform them into delivery files. Three internal modules -â€¦
- [avatar](../avatar/SKILL.md) â€” Creates avatars without defaulting to one style. An avatar is a stand-in for an absent entity, so the skill first reads the request on four axes - medium,â€¦
- [benchmark](../benchmark/SKILL.md) â€” Benchmark candidates on task-derived dimensions, in normal or ultra mode. Think first: which decision is being made (faster, more accurate, less memory) andâ€¦
- [blog](../blog/SKILL.md) â€” Write a new blog article from scratch for Google rankings and AI citations, then take it through the delivery gates. Generates the full article with templateâ€¦
- [blockiya-pattern](../blockiya-pattern/SKILL.md) â€” Architect, scaffold, refactor, review, and diagram component UI frontends using the Blockiya Pattern (v2.2.0, including Strict Blockiya andâ€¦
- [caution](../caution/SKILL.md) â€” Informed-consent gate on the user's answers: screen every reply (chat, AskUserQuestion, command flags, hook or server input) for a decision whose cost theâ€¦
- [close-topics](../close-topics/SKILL.md) â€” Guided, conversational, topic-by-topic technical specification: close one design area before opening the next. Use when a project has undecided architectureâ€¦
- [compare](../compare/SKILL.md) â€” Write professional, well-reasoned comparisons between two or more subjects of any kind â€” technologies, files, projects, code modules, books, documents,â€¦
- [conform](../conform/SKILL.md) â€” Audit live project documentation for direct contradictions, cross-layer contract mismatches, scope conflicts, duplicate drift, and stale decisions. Build an evidence-linkedâ€¦
- [design](../design/SKILL.md) â€” Design work, one skill, five modes: design-md (author the project's canonical DESIGN.md: machine-readable tokens + human rationale), playfile (throwawayâ€¦
- [dont-stop](../dont-stop/SKILL.md) â€” Forces the agent to keep working autonomously until the ENTIRE goal is truly finished, across all phases, with no mid-way stops, no "phase 1 done, ready forâ€¦
- [hypothesis](../hypothesis/SKILL.md) â€” Evidence-driven hypothesis work for any problem or improvement, not just performance - correctness bugs, data quality, reliability, security behavior, UX, cost, and process questions. Use when the user statesâ€¦
- [infer](../infer/SKILL.md) â€” Disciplined inference from reference projects. Use when the user says "look at X", "infer from X", "do similar to X", "like they did", "use X as reference"â€¦
- [learning-test](../learning-test/SKILL.md) â€” Write and run a "learning test" (term coined by Jim Newkirk, popularized by Robert C. Martin/Uncle Bob in Clean Code ch.8 "Boundaries") to empirically discoverâ€¦
- [libcheck](../libcheck/SKILL.md) â€” Resolve what a library actually ships TODAY - latest stable, release date, prerelease-ahead?, deprecated? - through a six-layer evidence cascade: the project'sâ€¦
- [mermaid](../mermaid/SKILL.md) â€” Mermaid flowchart authoring discipline â€” a diagram shows what exists and how things connect; documents carry the policy and sentences. Use when writing orâ€¦
- [og](../og/SKILL.md) â€” Brand-asset and social-card pipeline for any product: one raster master in, every favicon, PWA/OS tile, store icon, splash and 1200x630 OG card out, plus a runtime renderer drawing per-entityâ€¦
- [parallelize](../parallelize/SKILL.md) â€” Plan and run parallel work: the main agent decides in chat how to fan out a large or newly approved job, keeps the most sensitive work for itself, and handsâ€¦
- [personalize](../personalize/SKILL.md) â€” Updates the user's GLOBAL agent instruction file (the personal AGENTS.md every project loads) so settled questions never get re-asked - an agent asking "whichâ€¦
- [pick](../pick/SKILL.md) â€” Pick the right PRODUCTION library for a development task instead of hand-rolling it - answers lookup questions from data.csv, a verified catalog across UIâ€¦
- [reveal](../reveal/SKILL.md) â€” Competitive-intelligence investigation into how unique a project idea actually is: how much already exists, who built it, how well it works, and what genuinelyâ€¦
- [seam](../seam/SKILL.md) â€” Place and enforce the one file that knows the third party - the framework, the vendor SDK, the platform driver - so every layer above it speaks the project'sâ€¦
- [sly](../sly/SKILL.md) â€” Resourceful route-finding when the obvious path is blocked: capture the value, not the access. INVOKED ONLY WHEN THE USER ASKS - '/sly', 'be /sly and find aâ€¦
- [spike](../spike/SKILL.md) â€” Turn "will this break it?" into numbers. A measurement, not a decision - pick the smallest renderable unit that carries a claim, derive its state list fromâ€¦
- [styling](../styling/SKILL.md) â€” Styling experience, one skill, two levels: build (write NEW styling right on any stack â€” per-module stylesheets, no monolith, role-named tokens as singleâ€¦
- [take-a-breath](../take-a-breath/SKILL.md) â€” Force a deliberate pause before implementing. Stop the urge to code from scratch, calm the overwhelmed engineering impulse, and apply sober judgment aboutâ€¦
- [teach](../teach/SKILL.md) â€” Teach the user a new skill or concept, within this workspace.
- [techstack](../techstack/SKILL.md) â€” Recommend a technology/framework/library/tech stack (mobile, web, backend, desktop, infra) in any language or platform via rigorous, current,â€¦
- [thaw](../thaw/SKILL.md) â€” Anti-rigidity posture for drafting and design sessions. Hold docs, doctrines, and the user's prior answers as provisional material, not law; separate stableâ€¦
- [theskills](../theskills/SKILL.md) â€” Pin skills as fixed, auto-apply behavior and persist that into the agent's memory context, so future sessions run them without being asked. Run at the start ofâ€¦
- [typing](../typing/SKILL.md) â€” Type-hinting experience, one skill, two levels: harden (the general craft - brands for raw types, creation points, boundary checks, compiler-first rejection, the liteâ€¦

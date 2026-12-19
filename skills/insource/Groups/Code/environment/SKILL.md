---
name: environment
version: 1.1.2
state: stable
last_updated_at: 2026/12/17
specialized: none
description: Audit, unify and enforce one source of truth (SSOT) for environments in any codebase, language or stack - environment modes (dev/test/staging/production), env vars, URLs/origins/ports, loopback and cookie handling, business identity (domain, support email, app id), dev/test shortcuts, build-time vs runtime config, containers, and mobile/desktop build env - then fix every violation, add an enforcement gate, and document it. Use whenever the user mentions environments, env vars, .env files, NODE_ENV or its equivalent, dev vs staging vs production, "production-like", hardcoded domains/localhost/ports/emails, env reads scattered everywhere, dev-login or test-only routes leaking into production, localhost vs 127.0.0.1 cookie/CORS bugs, framework/bundler/SSR/edge/mobile env loading, or says "unify/centralize/fix the environment" or "/environment" - even if they never say "single source of truth". Also trigger for Arabic requests such as "وحّد البيئات", "بيئة موحدة", "صلّح الـ env".
---

# Environment SSOT

Turn a repo's scattered environment handling into one validated, enforced, documented Single Source of Truth. The workflow was proven on a multi-surface monorepo, but every unit below is a **role**, not that stack's tool. Read `references/worked-example.md` for the finished shape, `references/core-module.md` for role contracts, and `references/polyglot-implementations.md` for the same contracts in several languages. `references/reference-implementation-diff.md` is one instance only: map roles, never names, frameworks or values.

**The outcome, whatever the stack:**

1. One canonical **mode** variable per exposure class, kept separate from toolchain variables.
2. One **capability matrix** that says what each mode may do (dev shortcuts, test mocks, rate limits, debug output, seeded data...).
3. One **env module** (pure, dependency-light) exposing ergonomic helpers; everything else imports from it.
4. One **seam per surface** where raw config is read; nowhere else.
5. A **gate** (static check + conformance test) that fails on any new violation, proven red-first.
6. **Docs and records** updated in the same change so code and documentation cannot drift.

Why this order matters: environment bugs are silent. A truthiness check on an unset variable, a mode check compiled out of a browser bundle, or a container override invisible to a build cache all fail quietly. The only reliable fix is to make the violation machine-detectable first, then migrate until the detector is quiet.

## Step 0 - Orient and confirm decisions

Before touching code, read the repo's governance docs if any exist (AGENTS.md, CLAUDE.md, architecture/ADR folders, steering docs, a decisions index, error catalogs). Their rules override the defaults below; this skill adapts to them, not the other way around.

Then detect the surfaces present (read `references/surfaces.md` for the surface pattern and per-ecosystem mechanics) and run the baseline audit:

```bash
python <skill-dir>/scripts/audit_env.py <repo-root> --domains example.com --emails support@example.com --out env-audit.md
```

Pass the project's real domains/emails/app ids so hardcoded business literals are caught. The audit is a heuristic map, not the gate; it tells you the shape of the problem and which surfaces to parallelize. It scans common source types across ecosystems; extend `EXTS`, `ENV_ACCESS` and `SURFACE_HINTS` for this repo's stack.

Ask the user to confirm only the decisions that change the design (batch them in one message, propose a default for each):

- **Mode names.** Default: `dev | test | staging | production`. This is a starting contract, not a closed set: add a mode only when it changes at least one capability or runtime rule; accept aliases (`development`, `prod`, `stage`) at the parsing boundary only. If the user says "production-like", map it to `staging` unless they want a distinct behavior. Two names for one behavior causes churn.
- **Who gets shortcuts.** Default: dev shortcuts (dev-login, preview flags, debug overlays) in `dev` only; test mocks (fake outbox, fake tokens) in `test` only. Some teams allow test mocks in `dev` too; ask once and record the answer.
- **Seeded/fixture data** allowed in which modes (default: dev, test, and local staging; never production).
- **Third-party upstreams** (payment, data provider, auth) that need a per-mode connection rule, e.g. "production must use live transport, never fixture, never loopback".
- **Exposure classes and platform defaults** surfaced by the audit: browser/public prefixes, SSR serialization, mobile build fragments, container/runtime injection, default locale.

If the user is unavailable, choose the defaults, state them in the plan, and continue.

## Step 1 - Core rules (apply everywhere)

**Respect system-owned variables.** Each runtime, OS or toolchain owns names: `NODE_ENV`, `TZ`, `LANG`, `CI`, `PORT`, `HOST` (Node/Bun and general); `JAVA_HOME`, `GRADLE_OPTS`, `MAVEN_OPTS` (JVM); `ASPNETCORE_ENVIRONMENT`, `DOTNET_ENVIRONMENT` (.NET); `PYTHONPATH`, `VIRTUAL_ENV`, `DJANGO_SETTINGS_MODULE` (Python); `GOOS`, `GOARCH` (Go); `CARGO_*` (Rust); `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `SDKROOT`, `DEVELOPMENT_TEAM`, `CONFIGURATION` (mobile/Apple). Never overwrite or repurpose them. The project's own mode lives in a scoped variable and maps deliberately to a toolchain flag: for example `staging` usually maps to production behavior, not to `NODE_ENV=staging`.

**Name the mode for the project, not for one tool.** Accept names such as `<APP>_ENV`, `APP_ENV`, `APP_MODE`, or `App:Mode`; the exact key is a local decision, the contract is one canonical mode. An alias is not a second mode.

**One mode variable per exposure class.** A browser bundle only sees build-time or serialized public values; a server sees private values; a build step sees build-only values; a mobile shell sees generated fragments. Mirror the same logical mode into each channel from one CLI/orchestrator flag. Public prefixes are per-ecosystem examples, not requirements: `VITE_`, `NUXT_PUBLIC_`, `NEXT_PUBLIC_`, `REACT_APP_`, `PUBLIC_` (Astro/SvelteKit), and the stack's equivalent.

**Never put secrets in client-exposed or build-time public channels**, and never read a surface's public channel on the wrong surface. The registry (Step 3) encodes exposure so it is checked, not remembered.

**Capabilities, not mode comparisons.** Call sites ask `canUseDevShortcuts()` or `shouldRateLimitAuth()`, never `mode === "dev"`. This keeps the matrix editable in one place and makes the gate simple.

**Registry first; generate the rest.** The registry is the single declaration of every variable. `.env` templates, build-cache lists, typed declarations, docs and drift checks should be generated or verified from it, never hand-maintained in parallel.

## Step 2 - Gate first (red-first proof)

Write the enforcement gate **before** migrating any application code, run it on the untouched repo, and record the baseline. A gate never observed failing is presumed broken. Read `references/gate-rules.md` for the rule pattern, language adapters and the planted-violation self-test.

The rule set is a **growth pattern**, not a closed list: one rule per violation class with a distinct detector and remedy. Start with these classes; add a rule when a new class cannot be caught by an existing one, and never merge unrelated classes into one noisy rule.

| Rule class | Catches |
|---|---|
| `RAW_BUSINESS_LITERAL` | hardcoded domains, support/noreply emails, app ids, deep-link schemes outside the env module (include locale/translation files) |
| `RAW_LOOPBACK_OR_PORT_LITERAL` | `127.0.0.1`, `localhost`, `::1`, `0.0.0.0`, known dev ports outside the env module and explicit allowlist |
| `DIRECT_CONFIG_ACCESS_OUTSIDE_SEAM` | `process.env`, `import.meta.env`, `os.environ`, `System.getenv`, `os.Getenv`, `Environment.GetEnvironmentVariable`, `env::var`, `Deno.env`, `Bun.env`, framework runtime-config calls, dotenv imports, `NODE_ENV` and equivalents - outside the one seam per workspace |
| `ENV_DRIFT` | names that differ between `.env.example`, build-orchestrator config, framework config, type declarations, container manifests, mobile config |
| `UNGUARDED_NON_PROD_ROUTE_OR_HOOK` | dev-login, test outbox, fixture feeds, fake-token hooks, cache-purge endpoints not behind a capability helper |

Also add two cheap structural checks the reference run found valuable: (a) the template `.env.example` declares the mode variable, and (b) the build orchestrator's hashed input list includes the mode variable (otherwise a cached build from one mode is reused in another - cache poisoning).

Deliverables: the gate script, a conformance test that runs it, and synthetic planted-violation tests so each rule keeps proving it can fail after the repo reaches zero. Wire the gate into the repo's existing aggregate check command. Record the baseline count; it is the headline number in the final report.

## Step 3 - Build the core env module

Place it in the shared package (or `src/env/` in a single-app repo). Keep it **pure** and use the repo's existing validator or none; no direct OS/env reads inside it, so the same logic runs in a server, browser, edge runtime, native shell or test. The module is a **pattern**: one role per file is a default, not a file tree to copy literally.

- **WHAT** it contains: the mode model and capability matrix, the registry, URL/origin builders, loopback/cookie rules, business identity, violation codes and the shorthand API.
- **WHY** it exists: one typed, testable place for configuration prevents every call site from re-deriving policy and drifting.
- **MEMBERSHIP**: a concern belongs here when it is configuration policy or a derived value used by more than one surface. A one-off script flag or a framework-specific boot file does not.
- **EXTENSION**: a new concern gets its own role in the module, a registry entry if it is a variable, a capability helper if it is behavior, and tests; a new surface reuses the module instead of reading env.

Pieces: `modes`, `registry`, `urls`, `loopback` + `cookies`, `business`, `shorthands`, `errors`, `validator/factory`. `references/core-module.md` defines each contract; `references/polyglot-implementations.md` shows them in TypeScript, Python, Go and C#.

Register the new module export in every place the repo resolves modules: package exports, root index, build/test aliases, language module path, or the equivalent include path. Missing one is the most common "works in the editor, fails at runtime" trap.

### Strict validation: fail at boot, never limp along

A validation library does not make you strict by itself. In the reference run, the wrapper was in place but still let missing keys slide (defaults on required variables, empty strings accepted, lazy checks), so a bad deployment started and failed later or silently behaved like dev. Make the validator strict on purpose:

1. **Validate eagerly at the seam, at import/boot time**, not on first property access. A missing key must stop the process (or the build) before it serves anything.
2. **Required means required.** Mark each variable required/optional **per mode** in the registry. Required-in-this-mode variables have no default and no fallback literal. Defaults are allowed only for genuinely optional, non-critical values, and the default lives in the registry, not at the call site.
3. **Treat empty string as missing** (or as its own declared state). Environment APIs differ: `os.Getenv` in Go hides unset vs empty, `os.environ["X"]` in Python raises for unset, `System.getenv` in Java returns null, `IConfiguration` in .NET merges sources. Normalize once in the seam and test both unset and empty.
4. **Never enable a validation-bypass flag** except in a clearly named build step that does not produce a deployable artifact, and have the gate flag any use.
5. **The mode variable is strict in deployed contexts.** A silent default to `dev` is dangerous: a forgotten variable in staging/production would run as dev. Allow the fallback to `dev` only when running an explicit local-dev command; in a production build or deployed runtime, a missing/invalid mode fails boot. Where a runtime literally cannot fail (a per-request edge handler), default to the safest mode (production), log it, and prefer setting it explicitly in each environment block of the deploy config.
6. **Use the platform's strict runtime map and exposure prefixes**: list every variable explicitly, set the public prefix for the surface, and wire the invalid-access hook so server-only variables read from client code throw instead of returning `undefined`/null.
7. **Forbidden-in-mode and cross-variable rules are validation rules**, not later runtime checks: fixture upstream in production, loopback URL in staging/production, missing OAuth client id in production, secret in a client-exposed prefix. Use schema refinements or a post-validation step that throws the forbidden-in-mode error.
8. **Test it**: for every required variable and every mode, a unit test deletes the variable (and separately sets it to empty) and asserts boot throws the expected violation code with the right params and no secret in the message. Add a gate rule that flags defaults on registry entries marked required.

## Step 4 - Loader, CLI runner, templates, build config

Mechanisms are stack-specific; the roles are not. Read `references/surfaces.md` for the per-ecosystem map.

- **Layered loader** (one seam per runtime): precedence `OS/process env > .env.<mode>.local > .env.<mode> > .env.local > .env`, or the platform's native equivalent (`IConfiguration` sources, Spring profiles, Pydantic settings sources, flag/env/file precedence). Honor intentionally empty shell values. In `test`, skip developer `.env` layers so a real machine config never leaks into the suite. Collapse duplicate hand-rolled parsers into this one.
- **Script env helper**: one function that runs the loader, validates through the factory, initializes the environment, and returns typed config. Every script, e2e config and test-runner config uses it instead of reading env itself.
- **CLI runner**: `--env=<mode> -- <command>` sets the mode and all public/mirror variables, maps the toolchain flag, loads layers, and works on Windows, macOS and Linux. Implement it in the repo's language or a portable script; it replaces per-OS shell hacks.
- **Templates**: `.env.example` plus one `.env.<mode>.example` per mode (or the platform's config templates); fix name mismatches discovered; update `.gitignore` so templates are tracked and real files are not.
- **Build orchestrator / cache**: build-affecting variables belong in the hashed input list, not pass-through, otherwise a cached `dev` build can be replayed for production. Cover every orchestrator family in use: Turbo/Nx, Bazel, Gradle/Maven, Cargo, Docker layers, CI caches. Remove dead entries, add missing ones. Add scripts for `dev`, `dev:staging`, `build:staging`, `build:prod`, `check:env`, and a mobile/env sync step if mobile exists.

## Step 5 - Migrate surfaces

A **surface** is an independently built or deployed execution context that reads configuration by a different mechanism. That is the membership test; a folder that shares its parent's config is not a surface. The surface list is a **growth pattern**:

- **WHAT**: server/CLI processes, SSR apps, static/browser bundles, edge/serverless functions, mobile/desktop shells, build orchestrators, test harnesses - and any new deployment target.
- **WHY**: the loading mechanism differs per surface, so one naive env helper is wrong on at least half of them.
- **MEMBERSHIP**: a target belongs when it has its own build artifact, runtime boundary, or config injection path.
- **EXTENSION**: a new surface gets a section in `surfaces.md` with mechanism, trap, seam, guard and verification, then one seam file in the repo.

Parallelize by surface when subagents are available (one worker per surface, each told: seam file path, helpers to use, gate command, and "do not edit files outside your surface"); otherwise go surface by surface. Order: server first (it owns secrets and guards), then web surfaces, then edge/scripts/tests. For every surface:

1. Create exactly one seam file that reads raw configuration and calls the initializer.
2. Replace every other raw read with a shorthand/capability call.
3. Replace hardcoded domains, emails, loopback URLs and ports with builders.
4. Guard every non-production route/hook with the matching capability, and fail boot on forbidden combinations (fixture upstream in production, loopback origin in staging/production).
5. Make guards testable: a guard reads capabilities from the injected app config first (`config.environment?.capabilities.x`) and only falls back to the global helper, so tests can exercise each mode without global state.
6. Run the gate and that surface's build/tests before moving on.

Parameterize business literals inside translation/locale files (`{domain}`, `{supportEmail}`, `{operator}`, `{year}`) and make sure bidi-sensitive tokens (URLs, ports, codes) are isolated in RTL locales.

Unify duplicated test config mocks into a single env factory in the test-support folder.

Expect the gate to surface edge-case false positives (IPv6 `::1` hostname extraction, native WebView hostnames that must stay `localhost`). Fix the rule or add a narrow, commented allowlist entry; never loosen a rule globally.

## Step 6 - Mobile, desktop and native shells (only if present)

Read `references/surfaces.md` section "Mobile / desktop / native shell". The stack examples are Capacitor, React Native/Expo, Flutter, native Android/iOS, Electron and Tauri; the rules are universal: never touch SDK/toolchain variables; sync build fragments (Gradle properties, xcconfig, plist, manifest, dart-define) from one mode; per-mode logging/debuggable flags; reject loopback API origins in staging/production; include native WebView origins in backend CORS; never rewrite native loopback hosts as if they were a dev browser; build app id, deep-link scheme and universal-link files from business identity plus build env, not literals.

## Step 7 - Documentation in the same change

Agent-instructions file first: if the repo has an AGENTS.md (or CLAUDE.md, CONTRIBUTING.md, or any file agents are told to read first), add a short environment section there in whatever format that file already uses: the modes, mode-vs-toolchain separation, the capability matrix, the rule "read env only through the seam", and any upstream-connection rule. If the file already has numbered/named rules, add one in that style; do not invent a new rule system.

Update whatever the repo uses to record decisions: an ADR describing modes, mode-vs-toolchain separation, loading lifecycles per surface, seams, mobile/desktop rules and the shorthand API; architecture/steering docs that list seams or settings; usage docs with commands for each mode; changelog; any decision or lessons-learned logs; and run the repo's doc-link/orphan checker if it has one. Add the new seams (loader, validator) to any seam/dependency register.

## Step 8 - Verify and report

Run, in this order, and fix until green: the new gate (must go from baseline N to 0), the repo's aggregate check, conformance tests, unit tests (include a mode matrix test, diagnostics tests per violation code, planted-violation tests, loopback/cookie tests), integration/contract tests, staging builds of every deployable surface via the CLI runner, mobile/desktop env sync (and a negative test: loopback under staging must fail), doc checks. Do not run a full typecheck if the user's standing preferences say not to; say so in the report.

Final report: baseline vs final violation count; files changed by area; behavioral bugs fixed (list them, they are the real value); commands run with pass/fail; pre-existing failures that are out of scope, named precisely so nobody mistakes them for regressions.

## Working style

- Plan briefly, then execute; do not stall for approval on decisions with sensible defaults.
- Prefer fixing root causes in the module over patching call sites.
- Keep the user's language for conversation; write code, docs and comments in the language the repo already uses.
- Pre-existing violations unrelated to environment (other gates) are reported, not silently "fixed".

## Guardrails for weaker or less-informed agents

If you are a smaller model or have no prior context, follow these literally; they are what makes the result reproducible.

1. **Do the steps in order and do not skip the gate.** Without the baseline you cannot tell when you are done.
2. **Checkpoint after each step**: run the gate, record the count, and write one line in your running notes ("step 5 server: gate 132 -> 71"). If the count goes up, stop and find why.
3. **Never edit by guessing names.** Read the env templates, type/config declarations, framework config and orchestrator config before choosing variable names; copy the exact names the code already reads, and fix mismatches deliberately (record each in the report).
4. **One seam file per workspace, no exceptions.** If you feel the urge to read env somewhere else, add a field to the env module and a shorthand instead.
5. **Do not widen the gate to make it pass.** Fix code, or add a single narrow commented allowlist entry.
6. **Re-run after every formatter/linter pass.** Results from before formatting are not evidence.
7. **Separate regressions from pre-existing failures** by running the failing check on a clean stash/branch or by checking whether the failing files are ones you touched. Report pre-existing ones by name.
8. **Do not invent behavior for the matrix**; use `references/mode-matrix.md` and the user's confirmed decisions. When a decision is open, pick the default, state it, continue.
9. **Large repos**: split by surface and delegate if you can; each worker gets the seam path, helper list, gate command and a boundary ("only your surface"); reconcile at the end with a full gate + test run.
10. **Keep the final report factual**: numbers, commands, pass/fail. No claims you did not run.

## Definition of done

Tick every box (or state why N/A) before reporting completion:

- [ ] Agent-instructions and governance docs read; any rule conflicts resolved in their favor
- [ ] Baseline audit + gate baseline recorded; gate observed failing red-first
- [ ] Mode variable + aliases + capability matrix implemented; toolchain flags untouched except the documented mapping
- [ ] Registry covers every variable (owner, exposure, phase, schema, accepted/rejected)
- [ ] Strict validation: eager at boot, no defaults on required vars, empty string rejected, no bypass flag, missing-var tests per mode
- [ ] Violation codes (or typed errors) cover every distinct config failure; no secret ever echoed
- [ ] Core module is pure; module export registered in every alias/resolution location
- [ ] Layered loader, script env helper, CLI runner, per-mode templates, build-cache lists, package scripts
- [ ] Every surface has exactly one seam; no other raw reads (gate proves)
- [ ] Every dev/test/fixture/purge route and hook guarded; forbidden combos fail boot
- [ ] Loopback alignment and cookie/secure rules used by every surface; CORS includes native origins if mobile
- [ ] Business literals removed from code and locale files
- [ ] Test env factory replaces duplicated mocks
- [ ] Mobile/desktop sync works in dev and rejects loopback in staging/production (if present)
- [ ] Gate at 0 with planted-violation self-tests; registered in aggregate check
- [ ] Mode matrix tests, diagnostics tests, integration tests green; staging builds of all deployable surfaces pass via the CLI runner
- [ ] ADR, architecture/steering docs, usage, changelog, agent-instructions file, decision/lessons logs updated; doc link/orphan check clean
- [ ] Final report: baseline -> final, bugs fixed, commands run, pre-existing failures named

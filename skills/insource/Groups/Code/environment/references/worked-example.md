# Worked example: the roles a finished run contains

This is a **role map**, not a stack prescription. The reference run happened to use TypeScript on Node/Bun with an SSR framework, a Vite single-page app, a Capacitor mobile shell and a Cloudflare Worker. Treat those as one instance, not the required shape. The raw diff in `reference-implementation-diff.md` preserves that instance; `polyglot-implementations.md` shows the contracts in other ecosystems.

Read the pattern first:

- **WHAT**: a core module, one seam per surface, a gate, generated templates/config, tests and documentation.
- **WHY**: each role closes one failure path; omitting a role is how environments drift back apart.
- **MEMBERSHIP**: a role belongs when it owns one of those responsibilities for more than one surface. A one-off command flag does not.
- **EXTENSION**: a new surface adds a seam and a guard; a new concern adds a module role and tests; a new stack maps the roles to its own mechanisms.

## Shape and size (one instance)

~116 files touched (+5.4k / -0.9k lines): ~20 core-module files including a large unit-test file, 11 loader/CLI/template/orchestrator files, ~21 server files, ~16 client+mobile, ~21 marketing, 5 admin+edge, 14 scripts/tests, 3 gate files, ~15 doc/ledger files. A small single-app repo is a fraction of this; do not copy the file count.

## Role inventory

| Role | Contract | Stack-neutral examples |
|---|---|---|
| Mode + capabilities | mode model, alias normalization, capability table | enum/union + map, dataclass + dict, Go type + map, C# enum + switch |
| Registry | descriptor per variable incl. upstreams | one typed record/struct per variable |
| Error mapping | codes for each distinct config failure, localized messages | error enum/class + params, no secret echo |
| Validator/factory wrapper | maps library failures to codes | Zod/valibot, Pydantic, go-playground/validator, FluentValidation |
| URLs/ports | surface ports, local host, URL builders, upstream defaults | pure functions over the registry |
| Loopback/cookies | hostname extraction, IPv6, alignment, cookie domain, secure flag | one shared module per repo |
| Business identity | product/operator/domain/contacts/legal view | schema + defaults in one place |
| Mobile/desktop | build fragments, native origins, app id/scheme | generated Gradle/xcconfig/plist/dart-define/config |
| Shorthands | init/get/create + every ergonomic helper | exported functions/namespace |
| Debug helper fix | use capabilities and port constants | no raw global reads |
| Layered loader | precedence, test skips, intentional empties | dotenv, `IConfiguration`, Pydantic settings, Viper |
| Script env | loader + factory + init for scripts | `loadScriptEnv()`, `scriptEnv()`, `AppConfig.load()` |
| CLI runner | `--env=<mode> -- cmd`, set mirrors, map toolchain flag | portable script or language CLI |
| Mobile/desktop sync | writes build fragments; rejects forbidden combos | one sync script per project |
| Templates | `.env.example` + per-mode examples | or platform config templates |
| Orchestrator | mode + build vars in cache-key inputs | Turbo/Nx/Bazel/Gradle/Cargo/Docker/CI |
| Server seam | one validated config object, per-instance | backend/API/worker |
| Surface seams | one per SSR/client/edge/admin/test surface | framework-specific boot file |
| Guards | capability checks on dev/test/fixture/purge paths | injected config first, global fallback |
| Test support | one env factory replacing duplicates | tests/support/env |
| Gate | rule script + conformance + planted tests | language of the repo |
| Docs | ADR, architecture, usage, changelog, agent rules, ledgers | same change as the code |

## Execution waves actually used

1. Gate written and run red on the untouched repo (baseline recorded).
2. Core module + errors + locales + registry + unit tests.
3. Loader, CLI runner, templates, orchestrator, mobile sync.
4. Server migrated by the main agent; docs and ledgers drafted in parallel.
5. Parallel workers: SSR/marketing; client + shared UI + mobile; admin + edge + locales; scripts + tests.
6. Reconcile: gate re-run found stragglers (loopback helper, debug helper, env factory, false positives), fixed, then full verification.
7. Re-run tests after every config fix; format touched files with the repo's linter; record outcomes in ledgers; final doc/orphan check.

Parallelism is optional: without subagents, go surface by surface in the same order.

## Test inventory pattern

- Mode normalization and aliases; capability matrix for every declared mode.
- Loopback detection incl. IPv6; alignment between localhost/127.0.0.1.
- Cookie domain and secure-flag cases.
- Mobile/desktop origins and build fragments.
- Each violation code produces the expected params and never echoes a secret.
- Registry completeness (every var has owner, exposure, phase, validation).
- Legal identity delegation is live, not a snapshot.
- Per-mode boundary tests (production rejects fixture/loopback upstream and missing tokens; dev-login/outbox/fixture routes 404 outside allowed modes).
- Conformance: planted-violation spec for the gate.
- Mobile/desktop: sync passes in dev, fails with loopback in staging.

## Verification evidence that counted as "done"

Gate baseline -> 0 across the scanned tree; aggregate seams check green except named pre-existing violations; conformance subset green; unit tests green with the new mode/violation tests; integration and contract tests green; staging builds of every deployable surface exit 0 via the CLI runner; mobile sync dev pass / staging-loopback fail exit 1; doc orphan check 0; ledger/doc lint 0 errors.

## Things the first agent had to discover the hard way

- The validator wrapper was not strict enough at first: required keys had defaults and empty values passed, so a missing key did not fail at boot. Do it from the start.
- Unit/integration tests broke after the backend config became validated: tests must build config through the test env factory, not hand-rolled objects.
- Gate false positives on IPv6 hostname extraction and on config files that run before the seam; fix the rule narrowly.
- Duplicated config mocks in several tests hid drift until merged into one factory.
- A formatting-only pass after edits can invalidate "ran before formatting" results: re-run gate and tests after formatting.
- Missing binary assets in the working tree caused unrelated conformance failures: classify, do not chase.

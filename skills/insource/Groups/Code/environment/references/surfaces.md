# Surfaces: how config loads, and the trap on each

A **surface** is an independently built or deployed execution context with its own configuration-loading mechanism. This list is a growth pattern, not a closed inventory:

- **WHAT**: server/CLI processes, server-rendered apps, static/browser bundles, edge/serverless functions, mobile/desktop shells, build orchestrators, test harnesses - and any new deployment target.
- **WHY**: the loading mechanism differs, so one naive env accessor is wrong on at least half of them.
- **MEMBERSHIP**: a target belongs when it has its own build artifact, runtime boundary, or config injection path. A folder sharing its parent's config is not a surface.
- **EXTENSION**: add a section here with mechanism, trap, seam, guard and verification; then add exactly one seam file in the repo.

Detect which of these exist, then apply only those sections. The central lesson: **one loader cannot serve every surface**.

## Contents

- Server / CLI / long-running worker
- Server-rendered (SSR) full-stack
- Static / browser bundle
- Edge / serverless / functions
- Mobile / desktop / native shell
- Build orchestrator / monorepo
- Tests

## Server / CLI / long-running worker

- **Mechanism**: OS/process environment hydrated at boot, or a per-instance configuration object. Examples: Node/Bun `process.env`/`Bun.env`; Python `os.environ`; Go `os.Getenv`/`os.LookupEnv`; Java/Kotlin `System.getenv`; .NET `Environment.GetEnvironmentVariable`/`IConfiguration`; Rust `std::env::var`.
- **Trap**: a live developer `.env` leaking into tests; shell overrides clobbered by file values; `Getenv` hiding unset vs empty; Java returning null; configuration merges choosing the wrong source.
- **Do**: one config module validates through the factory, builds a per-instance config object (do not mutate global state when tests pass overrides), fails boot on forbidden mode combinations.
- **Guard**: dev-login, test outbox, fake-token paths and fixture-feed endpoints behind capability helpers. Enable auth rate limiting for every production-behavior mode (staging included). Debug fields in error responses only where `shouldExposeErrorDebug()`.
- **CORS**: build allowed origins from the env module, not from literals; include native WebView origins if mobile exists.
- **Look for** double-wrapped responses on routes you touch (a wrapper applied twice) and duplicate config objects built per request.

## Server-rendered (SSR) full-stack

- **Mechanism**: usually dual-phase. Server-private config at request/build time; public config serialized into the page and re-read in the browser on hydration. Examples: Nuxt/Nitro, Next, Remix, SvelteKit, Django, Rails, Laravel, Spring, ASP.NET, Phoenix.
- **Trap**: reading server env inside components; assuming container overrides are visible in the client bundle; serializing secrets into hydration state; a renamed variable used by the server but not the client.
- **Do**: separate public and server seams; initialize the environment early (name it so it sorts first if the framework needs that); build server config from the request/build context; put mode, URLs and business identity in the public channel and secrets in the private one.
- **Guard**: internal endpoints (cache purge etc.) with a constant-time secret comparison whenever `isProdBehavior()`.
- **Do**: use `alignLoopback()` for every client-side navigation/API URL so `localhost:3001` never jumps to `127.0.0.1:5173`.
- **Wrong-prefix check**: a variable documented as one public URL but read as another is the typical drift; encode the expected names in the registry.

## Static / browser bundle

- **Mechanism**: **build-time bake**. Only public-prefixed values; no runtime server, no secrets. Examples: Vite, Angular, SvelteKit static, Astro, Nuxt generate, Create React App, webpack/esbuild setups.
- **Trap**: believing an env change after build affects the deployed bundle; using a variable name the bundler does not replace; dynamic access defeating static replacement.
- **Public prefixes are examples, not law**: `VITE_`, `NUXT_PUBLIC_`, `NEXT_PUBLIC_`, `REACT_APP_`, `PUBLIC_` (Astro/SvelteKit), `NG_APP_` or a custom prefix configured by the bundler. Use the repo's actual prefix.
- **Do**: document the variable as `build-time-static`; validate only public values; have one config file list every public variable as a literal access the bundler can see; update the type/declaration file for every variable; generate static HTML values (OG image URL) from the config instead of hardcoding.
- **Dynamic-access trap**: `Reflect.get(import.meta, "env")`, `import.meta.env?.[key]`, destructuring or variable keys may compile to `undefined` in production builds while working in dev. Search shared UI/composable packages too.

## Edge / serverless / functions

- **Mechanism**: per-request or per-invocation config injection; often no `process`, no filesystem, no dotenv. Examples: Cloudflare Workers, Deno Deploy, Vercel Edge, Netlify Functions, AWS Lambda, Azure Functions, Google Cloud Functions.
- **Trap**: a top-level `process.env.NODE_ENV !== "production"` check is `undefined !== "production"` => treated as dev => debug leaks to production. Shared code that reads `process.env` defensively has this bug on the edge and in browsers.
- **Do**: build the environment from the per-request/per-invocation object; mode comes from a variable set in each environment block of the deploy config; default to the safest mode (production) when unset; replace hardcoded origins and subdomain heuristics with builders.
- **Do**: keep the core module free of runtime globals; pass the platform's env object into it.

## Mobile / desktop / native shell

- **Examples**: Capacitor, React Native/Expo, Flutter, native Android/iOS, Electron, Tauri.
- **Respect toolchain variables** (see `SKILL.md` Step 1). Read-only.
- **Sync script** generates build fragments from the mode: Capacitor config, Android Gradle properties, iOS xcconfig/plist, Expo app config, Flutter `--dart-define`, Electron/Tauri config. It must not export SDK paths.
- **Per mode**: `dev` -> verbose logging, WebView/debugging on, loopback/LAN API allowed. `staging`/`production` -> logging none, debugging off, strict `https://` API and marketing origins, loopback rejected with the forbidden-in-mode error. Exit non-zero on violation (test this negative path).
- **Identity**: app id, deep-link scheme, OAuth client ids and universal-link files come from business identity plus build env, never literals. A typo between two client-id variables was a real bug; encode the names in the registry.
- **Native origins**: Android WebView may serve `https://localhost`; iOS Capacitor may serve `capacitor://localhost`; other shells define their own. Backend CORS must include them in every mode or the shipped app is blocked in production.
- **API client**: never apply "rewrite loopback to proxy" logic when running natively; `isLoopback("localhost")` is true inside a WebView and rewriting breaks every request.
- **Deep links**: universal-link files (apple-app-site-association, assetlinks.json) are built from app id plus team id / cert fingerprint env vars, not literals.

## Build orchestrator / monorepo

- **Examples**: Turborepo, Nx, Bazel, Gradle/Maven, Cargo workspace, pnpm/npm/yarn workspaces, Make/Just, CI job definitions, Docker layers.
- **Rule**: variables that change build output go in the hashed/cache-key input list; pass-through is for runtime-only values. Wrong placement lets cached `dev` output be reused for production.
- **Do**: verify the orchestrator's list against the registry - no dead names, no missing names. Make this a gate rule.
- **Docker/CI**: build args and layers can freeze a mode into an image; prefer runtime injection for deploy-time values and build args only for genuinely static values.

## Tests

- **Rule**: one test env factory, not hand-rolled config objects per test.
- **Do**: skip developer `.env` layers by default; allow explicit overrides; test unset and empty values separately; run the same mode matrix the app declares.
- **Trap**: a test that passes only because the developer's machine has a variable; a global config mutated by one test and read by the next; parallel tests sharing a mode singleton.
- **Do**: inject per-instance config where possible; if the platform requires a global, reset it in setup/teardown.

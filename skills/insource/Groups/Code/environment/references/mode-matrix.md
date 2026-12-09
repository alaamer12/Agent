# Mode and capability matrix

The matrix is a **default contract**, not a closed set of mode names or a single ecosystem's naming.

- **WHAT**: a named deployment behavior the application can detect and a table of what that behavior may do.
- **WHY**: capabilities, not mode names, are what call sites need; one editable table prevents scattered comparisons.
- **MEMBERSHIP**: a new mode belongs only when it changes at least one capability or runtime rule. An alias (`development`, `prod`, `stage`) is a parsing concern, not a mode.
- **EXTENSION**: add a column to the matrix, a validation rule, a test case and an env template for the new mode. If two modes have the same capabilities, collapse them.

## Default modes

Four modes are the default starting point. Name the app mode with a project-scoped key: `<APP>_ENV`, `APP_ENV`, `APP_MODE`, `App:Mode`, or the repo's existing convention. Keep it separate from toolchain flags.

Toolchain mapping examples:

| App mode | Node/Bun `NODE_ENV` | .NET environment | Spring profile | Python/Django | Go/Rust |
|---|---|---|---|---|---|
| `dev` | `development` | `Development` | `dev` | `development` | app-scoped value |
| `test` | `test` | `Testing` | `test` | `test` | app-scoped value |
| `staging` | `production` (production code paths) | `Staging` | `staging` | `staging` | app-scoped value |
| `production` | `production` | `Production` | `production` | `production` | app-scoped value |

The table is illustrative: use the mapping the repo's framework actually reads, and document it. Never repurpose a toolchain variable that already has a different contract.

| Capability | dev | test | staging | production |
|---|:-:|:-:|:-:|:-:|
| isProdBehavior (strict auth, secure cookies, no debug) | no | no | **yes** | **yes** |
| allowDevShortcuts (dev-login, preview flags, debug overlay, A/B override flags) | **yes** | no | no | no |
| allowTestMocks (test outbox, fake tokens, test hooks) | no* | **yes** | no | no |
| allowLocalSeededData (local DB, fixture feeds/endpoints) | yes | yes | local only | **no** |
| enforceAuthRateLimit | no | no | **yes** | **yes** |
| exposeErrorDebug (debug fields in error bodies) | yes | yes | no | no |
| allowLoopbackWildcardCors | yes | yes | no (declared origins + aligned loopback) | no |
| useSecureCookies | by protocol | by protocol | by protocol | always |
| loopback origins permitted | yes | yes | local rehearsal only on web; **never in mobile/desktop builds** | **never** |

\* Confirm with the user; some teams enable test mocks in `dev` too. Record the answer in the ADR.

## Forbidden-combination checks at boot (fail fast, forbidden-in-mode error)

The list grows with the project's upstreams; it is not limited to these examples:

- Fixture/mock upstream provider in production.
- Production upstream missing a token or pointing at loopback.
- Loopback URLs in staging/production mobile or desktop builds.
- Missing required OAuth/client ids in production.
- Secrets or weak secrets in client-exposed/public prefixes.
- A public/build-time channel carrying a server-only value.

## Ergonomic helpers to export (names follow repo style)

- Mode: `isDev isTest isStaging isProd isProdBehavior isLocalRuntime`
- Capability: `canUseDevShortcuts canUseTestMocks canUseLocalSeedData shouldRateLimitAuth shouldExposeErrorDebug`
- URLs: `apiUrl marketingUrl appUrl adminUrl dbUrl publicProfileUrl appAuthUrl allowedCorsOrigins`
- Loopback/cookies: `alignLoopback isLoopback cookieDomain shouldUseSecureCookies`
- Business: `productName operatorName rootDomain canonicalOrigin supportEmail supportMailto partnershipsEmail noreplyEmail supportPhone mobileAppId deepLinkScheme legalIdentity`
- Plus a namespace/object export (`Environment`) for places that need the whole thing, and `initEnvironment` / `getEnvironment` / `createEnvironment` for seams and tests.
- Add a helper, not a mode comparison, when a new behavior needs a decision.

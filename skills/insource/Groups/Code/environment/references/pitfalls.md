# Real bug classes this workflow finds (check for each)

The examples are illustrative, not exhaustive; the classes are what matter. Add new rows when a stack introduces a new failure mode.

## Security / production leaks

- A dev check written against a global that does not exist on the target runtime: `process?.env?.NODE_ENV !== "production"` in a browser/Worker behaves as dev; `Platform.environment["ENV"]` in a mobile shell may be absent; `os.Getenv` in Go returns `""` for both unset and empty.
- Fixture-feed endpoint reachable in production with no guard.
- A query flag such as `?devMode=true` calls dev-login with no client-side environment check.
- Test-only globals (`window.__X_TEST_TOKEN__`, injected fakes, seeded users) honored in production builds.
- Internal cache-purge/endpoint with no secret check.
- Auth rate limiting disabled outside the literal "production" so staging ran unprotected.
- Production allowed to boot with a fixture/mock upstream, a loopback upstream, or a missing required client id.
- Secret serialized into SSR hydration state, a public build variable, a mobile build fragment, or a log line.

## Truthiness and empty-vs-unset traps

- Python: `os.environ.get("FLAG")` returns `None` for unset but `""` for empty; `if os.getenv("FLAG"):` treats both as false.
- Go: `os.Getenv` cannot distinguish unset from empty; use `os.LookupEnv` when the distinction matters.
- Java: `System.getenv` returns `null` for unset; `System.getProperty` is a different namespace.
- .NET: `IConfiguration` merges sources and may return `""` or `null`; options validation must run.
- Rust: `env::var` returns `Err(NotPresent)` or `Ok("")`; `env!` is compile-time and fails the build when missing.
- Shell/container: an empty `VAR=` in a compose file or CI secret may override a file value; preserve intentional empties deliberately.

## Origin / cookie / CORS

- `localhost` vs `127.0.0.1` split between surfaces: cookies not shared, CORS fails, handoff between sites lands on the wrong host. Fix with one `alignLoopback` used by every surface.
- Native WebView origins (`https://localhost`, `capacitor://localhost`, custom schemes) missing from production CORS.
- Native API client rewriting loopback requests because `isLoopback("localhost")` is true inside the WebView.
- Hardcoded cookie-domain compare (`host.endsWith("example.com")`).
- Secure-cookie flag tied only to mode, so local HTTP staging rehearsal drops cookies; tie it to protocol.
- `SameSite`/domain policy copied from a browser example into a native shell that does not share the browser cookie jar.

## Naming / drift

- `.env.example` documents `*_SITE_URL` while code reads `*_MARKETING_URL`.
- `*_CLIENT_ID` vs `*_WEB_CLIENT_ID` in mobile config.
- Build orchestrator lists dead vars and misses live ones; build vars in pass-through instead of the hashed/cache-key list.
- Four separate `.env` parsers with different precedence; the test runner hydrating the developer's real `.env`.
- Type/config declaration files, generated docs and container manifests drifting from the registry.

## Build and bundler traps

- Dynamic access (`Reflect.get(import.meta, "env")`, `import.meta.env?.[key]`, variable keys) breaks static replacement in production builds, including inside shared packages.
- Static HTML with hardcoded OG/canonical URLs.
- SSR serialization exposing private config or dropping a public value.
- Build cache or Docker layer freezing one mode into an artifact; changing `.env` after build does nothing.
- Dead-code elimination removing a mode branch because a compile-time constant was wrong.
- Mobile/desktop build fragments generated once and never re-synced on mode change.

## Business-literal drift

- Domains, support emails and copyright years inside translation JSON.
- Share/QR links built on the app origin instead of the public marketing origin.
- Contact-form mail sent to the no-reply address instead of support.
- App id / deep-link scheme / universal-link files hardcoded per environment.
- Locale or RTL formatting breaking URLs, ports and codes.

## Incidental

- Route response wrapped twice by a helper.
- Hostname extraction mishandling IPv6 `::1` or bracketed hosts.
- Three duplicate test config mocks (merge into one env factory).
- Default locale decided by browser language when the product wants a fixed default (ask).
- A formatting-only pass after edits invalidating "ran before formatting" evidence.

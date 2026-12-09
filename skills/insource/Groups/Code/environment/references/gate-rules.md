# Gate design (language-agnostic)

Implement the gate as a script in the repo's language/tooling, or as a small standalone scanner. It scans tracked source files and prints `file:line RULE_CODE message`, exiting non-zero on any violation. Add a conformance test that executes it, and register it in the repo's aggregate check command.

The rule set is a **growth pattern**:

- **WHAT**: one static rule per violation class, each with a distinct detector and remedy.
- **WHY**: a violation that cannot be detected mechanically returns the moment attention moves elsewhere.
- **MEMBERSHIP**: a candidate becomes a rule when it has a distinct detection strategy and a distinct fix, and false positives can be bounded by scope or a narrow allowlist.
- **EXTENSION**: add a rule for a new class; do not fold it into an existing rule that would produce mixed messages or mixed remedies. Add a planted-violation test with every new rule.

## Scan scope and exclusions

Scan application source, infrastructure config, scripts, locale files and generated templates. Exclude dependencies, build output, lockfiles, the env module itself, env templates, edge/deploy config that must hold literals, tests/fixtures (but still ban raw config reads in tests unless they go through the test env factory), and explicit allowlist entries.

Adapt the directory names to the ecosystem: `node_modules`, `dist`, `build`, `target`, `bin`, `obj`, `vendor`, `out`, `.next`, `.nuxt`, `.output`, `.turbo`, `coverage`, `.venv`, `venv`, `__pycache__`, `.gradle`, `Pods`, `DerivedData`, `.dart_tool`.

## Allowlist discipline

Each entry: path + rule + one-line reason (e.g. "WebView hostname must be literal localhost"). No directory-wide or rule-wide wildcards. Prefer fixing the detector or the code.

## Language adapter

Keep the rule classes stable and adapt the detector per ecosystem. The table is illustrative; add a row for any stack the repo uses.

| Ecosystem | Source types | Direct-access idioms to detect | Common public prefix / channel |
|---|---|---|---|
| JS/TS, Node/Bun/Deno | `.js .jsx .ts .tsx .mjs .cjs .vue .svelte` | `process.env`, `import.meta.env`, `Bun.env`, `Deno.env`, dynamic `Reflect.get(import.meta...)` | `VITE_`, `NUXT_PUBLIC_`, `NEXT_PUBLIC_`, `PUBLIC_`, `REACT_APP_` |
| Python | `.py` | `os.environ`, `os.getenv`, `os.environ.get`, `dotenv`, framework settings modules | `PUBLIC_`/framework-specific public settings |
| Go | `.go` | `os.Getenv`, `os.LookupEnv`, `os.Environ`, `godotenv` | build tags / generated config for client assets |
| Java/Kotlin | `.java .kt .kts .properties .yml .yaml` | `System.getenv`, `System.getProperty`, `@Value`, `Environment`, dotenv-java | Spring profiles / `application-*.yml` |
| .NET | `.cs .fs .cshtml .razor .json .csproj` | `Environment.GetEnvironmentVariable`, `IConfiguration`, `ConfigurationManager`, `DotNetEnv` | `appsettings.*.json`, MSBuild properties |
| Rust | `.rs .toml` | `env::var`, `env::var_os`, `dotenv`, `dotenvy`, `option_env!`, `env!` | Cargo features / build scripts |
| Ruby/PHP | `.rb .php` | `ENV[...]`, `ENV.fetch`, `getenv`, `$_ENV`, `$_SERVER`, `env()` | Laravel `config/`, Rails credentials |
| Swift/Dart | `.swift .dart .plist .xcconfig` | `ProcessInfo.processInfo.environment`, `Platform.environment`, `String.fromEnvironment`, `--dart-define` | xcconfig / build flavors |

Use AST parsing where it is cheap and reliable; fall back to regex plus scope rules where it is not. Record the trade-off in the gate's own comments.

## Rule classes

1. `RAW_BUSINESS_LITERAL`: regex/pattern built from the project's domains, emails, app id, deep-link scheme (read from the env template/business defaults, not hand-copied). Include locale/translation files.
2. `RAW_LOOPBACK_OR_PORT_LITERAL`: `127.0.0.1`, `localhost`, `[::1]`, `0.0.0.0` and the project's dev ports in non-test runtime sources.
3. `DIRECT_CONFIG_ACCESS_OUTSIDE_SEAM`: AST or regex for the idioms in the adapter table plus `NODE_ENV`/equivalents and loader imports. A map `{workspace -> seam file}` defines the only allowed locations. Config files that run before the seam exists (build/framework/mobile config) are listed explicitly, not allowed by wildcard.
4. `ENV_DRIFT`: set-compare names across `.env.example`, orchestrator config, framework runtime config, type/config declarations, mobile config, container manifests and the registry.
5. `UNGUARDED_NON_PROD_ROUTE_OR_HOOK`: list of sentinel strings (route paths, global hook names); each occurrence must be within N lines of or inside a block using a capability helper.
6. Add the next class the same way: one detector, one remedy, one planted-violation test.

## Red-first protocol

1. Run on the untouched repo; save output; count by rule and by surface. This is the baseline.
2. Spot-check 5 known problems by hand to confirm each appears in the report (missing = rule bug).
3. After migration, run again: 0.
4. Planted-violation self-tests: in a temp dir, write one tiny file per rule that violates it, run the gate's scanner function on it, and assert the exact rule code fires. Keep the gate honest forever.
5. Re-run after formatting; results from before formatting are not evidence.

## Pre-existing violations

If other gates (not env) fail on files you did not touch, list them in the final report as out of scope instead of widening this task.

# Core env module: roles and contracts

This reference describes **roles**, not filenames, languages or libraries. One file per role is a default; one file is fine in a small app, and a different split is fine when the contracts survive. For concrete implementations across ecosystems, read `polyglot-implementations.md`.

## The module pattern

- **WHAT**: a pure configuration core that owns the mode model, the variable registry, URL/origin builders, loopback/cookie rules, business identity, violation codes and the shorthand API.
- **WHY**: one tested place for configuration policy prevents every call site from re-deriving it and drifting.
- **MEMBERSHIP**: a concern belongs when it is configuration policy or a value derived from configuration and used by more than one surface. A one-off script flag or a framework-specific boot file does not.
- **EXTENSION**: a new concern gets its own role and tests; a new variable gets a registry entry; a new behavior gets a capability helper; a new surface imports the module instead of reading env.

A suggested role map (illustrative, not a closed tree):

```text
<shared>/env/
  modes        mode enum/union, aliases, normalizeMode(), capabilities()
  registry     one descriptor per variable
  errors       violation codes, messages, forbidden-in-mode failures
  factory      validator wrapper mapping failures to errors (no secret echo)
  urls         surface ports, local host, URL builders, allowed origins
  loopback     hostname extraction, isLoopbackHost(), alignLoopbackHostname()
  cookies      cookie domain, secure-cookie rule
  business     product/operator identity, root domain, support contacts, app id
  mobile       build/config fragments for native and desktop shells
  shorthands   init/get/create + ergonomic helpers
  index        public re-exports
  ...          one role per new concern
```

## Descriptor contract

Use the language's idiom (interface, dataclass, struct, record), but keep the fields. The names are illustrative.

```text
EnvVarDescriptor
  key             canonical variable name
  ownerSurfaces   which independently built/deployed surfaces read it
  exposure        server-secret | server-config | client-public | build-only | system-readonly
  loadingPhase    runtime-server | ssr-hydrated | build-time-static | edge-per-request
  description     purpose and runtime impact
  valueType       e.g. "HTTP(S) origin, no path", "positive integer port", "email"
  accepted        accepted examples (never real secrets)
  rejected        rejected examples + reason + violation code
  validation      schema/type/range/refinement, or a named validator
  requiredIn      modes where the variable is required
  secret          true when the value must never be logged or serialized
  default         only for genuinely optional values; lives here, never at a call site
```

Add a field when a new validation or exposure fact cannot be expressed by an existing one; keep the existing fields stable. Use the registry to (a) feed validation, (b) generate or verify env-template comments, (c) verify build-cache/env lists, (d) detect wrong-surface prefixes, and (e) write a registry-completeness test.

## Violation-code pattern

The catalog grows; it is not a fixed set of seven. **One code per distinct config truth**, because messages, parameters and remedies differ. Start with the classes below and add a code when a failure has a distinct cause or fix; never merge unrelated causes into one generic "invalid env" error.

| Failure class | Suggested params |
|---|---|
| missing variable | `{key, ownerSurface, loadingPhase, description, acceptedExamples}` |
| malformed value | `{key, receivedShape, reason, acceptedExamples}` |
| invalid mode | `{key, received, acceptedModes}` |
| forbidden in mode | `{key, activeMode, forbiddenValue, reason}` |
| wrong exposure/surface | `{key, attemptedSurface, allowedSurfaces, expectedPrefix}` |
| weak secret | `{key, minLength, actualLength}` - never the secret |
| out of range | `{key, received, min, max}` |
| ... | one row per new distinct failure class |

Retry class: alarm/non-retryable - boot misconfiguration never succeeds on retry. Provide localized messages if the repo is i18n'd; wrap LTR tokens in bidi isolates for RTL locales. Developer boot diagnostics should name the variable, owning app, loading phase, why it was rejected and accepted examples - so nobody has to investigate what the app already knows. Never echo secret values in messages, logs, params or telemetry.

## Rules

- The validator/factory must be strict (eager, no defaults on required-in-mode variables, empty string treated explicitly). See "Strict validation" in `SKILL.md`.
- No direct env reads in this module (callers pass values in, or the one loader seam does). Purity is what lets the same logic run on a server, in a browser, on the edge, in a native shell and in tests.
- Live getters or accessors where legacy constants exist: a legacy legal-identity constant should delegate to the env module instead of duplicating literals.
- Replace defensive `process?.env?.NODE_ENV`/`System.getenv(...) != null`-style checks in shared code with capability helpers.
- Keep generated artifacts (templates, docs, cache lists) derived from the registry; do not hand-maintain a second list.

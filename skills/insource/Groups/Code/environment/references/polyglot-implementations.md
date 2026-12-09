# Polyglot implementations: same contracts, different languages

This reference exists so the environment workflow never becomes a TypeScript-only or Node-only recipe. The contracts are language-neutral; the snippets below are **illustrations** in four paradigm families. Use the repo's idiom and libraries, and keep the contracts.

- TypeScript: static types, modules, promise-friendly loaders.
- Python: dynamic typing, dataclasses, settings libraries.
- Go: explicit values and errors, no exceptions.
- C#: nominal types, dependency injection, options validation.

`ConfigError`/`ConfigException` below stand for the project's typed configuration error; the field shape is in `core-module.md`. Add a fifth language when the project uses one; the table at the end maps the common ecosystems.

## 1. Mode + capability matrix

**TypeScript**

```ts
export const MODES = ["dev", "test", "staging", "production"] as const;
export type Mode = (typeof MODES)[number];

interface Capabilities {
  prodBehavior: boolean;
  devShortcuts: boolean;
  testMocks: boolean;
  rateLimit: boolean;
}

const ALIASES: Record<string, Mode> = {
  development: "dev", prod: "production", stage: "staging",
};

export function normalizeMode(raw: string | undefined): Mode {
  if (!raw?.trim()) throw new ConfigError("missing-mode", { acceptedModes: MODES });
  const candidate = ALIASES[raw] ?? raw;
  if (!MODES.includes(candidate as Mode)) {
    throw new ConfigError("invalid-mode", { received: raw, acceptedModes: MODES });
  }
  return candidate as Mode;
}

export const CAPABILITIES = {
  dev:        { prodBehavior: false, devShortcuts: true,  testMocks: false, rateLimit: false },
  test:       { prodBehavior: false, devShortcuts: false, testMocks: true,  rateLimit: false },
  staging:    { prodBehavior: true,  devShortcuts: false, testMocks: false, rateLimit: true  },
  production: { prodBehavior: true,  devShortcuts: false, testMocks: false, rateLimit: true  },
} satisfies Record<Mode, Capabilities>;
```

**Python**

```python
from dataclasses import dataclass
from enum import Enum

class Mode(str, Enum):
    DEV = "dev"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"

ALIASES = {"development": Mode.DEV, "prod": Mode.PRODUCTION, "stage": Mode.STAGING}

def normalize_mode(raw: str | None) -> Mode:
    if not raw or not raw.strip():
        raise ConfigError("missing-mode", accepted_modes=list(Mode))
    if raw in ALIASES:
        return ALIASES[raw]
    try:
        return Mode(raw)
    except ValueError as exc:
        raise ConfigError("invalid-mode", received=raw, accepted_modes=list(Mode)) from exc

@dataclass(frozen=True)
class Capabilities:
    prod_behavior: bool
    dev_shortcuts: bool
    test_mocks: bool
    rate_limit: bool

CAPABILITIES: dict[Mode, Capabilities] = {
    Mode.DEV: Capabilities(False, True, False, False),
    Mode.TEST: Capabilities(False, False, True, False),
    Mode.STAGING: Capabilities(True, False, False, True),
    Mode.PRODUCTION: Capabilities(True, False, False, True),
}
```

**Go**

```go
type Mode string

const (
    Dev        Mode = "dev"
    Test       Mode = "test"
    Staging    Mode = "staging"
    Production Mode = "production"
)

var aliases = map[string]Mode{"development": Dev, "prod": Production, "stage": Staging}
var AllModes = []Mode{Dev, Test, Staging, Production}

func (m Mode) Valid() bool {
    for _, candidate := range AllModes {
        if m == candidate {
            return true
        }
    }
    return false
}

func NormalizeMode(raw string) (Mode, error) {
    if strings.TrimSpace(raw) == "" {
        return "", &ConfigError{Code: "missing-mode", AcceptedModes: AllModes}
    }
    if alias, ok := aliases[raw]; ok {
        return alias, nil
    }
    mode := Mode(raw)
    if !mode.Valid() {
        return "", &ConfigError{Code: "invalid-mode", Received: raw, AcceptedModes: AllModes}
    }
    return mode, nil
}

type Capabilities struct {
    ProdBehavior bool
    DevShortcuts bool
    TestMocks    bool
    RateLimit    bool
}

var capabilities = map[Mode]Capabilities{
    Dev:        {DevShortcuts: true},
    Test:       {TestMocks: true},
    Staging:    {ProdBehavior: true, RateLimit: true},
    Production: {ProdBehavior: true, RateLimit: true},
}
```

**C#**

```csharp
public enum AppMode { Dev, Test, Staging, Production }

public static class Modes
{
    private static readonly Dictionary<string, AppMode> Aliases = new(StringComparer.OrdinalIgnoreCase)
    {
        ["development"] = AppMode.Dev,
        ["prod"] = AppMode.Production,
        ["stage"] = AppMode.Staging,
    };

    public static AppMode Normalize(string? raw)
    {
        if (string.IsNullOrWhiteSpace(raw))
            throw new ConfigException("missing-mode", acceptedModes: Enum.GetNames<AppMode>());
        var candidate = Aliases.GetValueOrDefault(raw, Enum.TryParse<AppMode>(raw, true, out var parsed)
            ? parsed : (AppMode)(-1));
        if (!Enum.IsDefined(candidate))
            throw new ConfigException("invalid-mode", received: raw, acceptedModes: Enum.GetNames<AppMode>());
        return candidate;
    }
}

public sealed record Capabilities(bool ProdBehavior, bool DevShortcuts, bool TestMocks, bool RateLimit);

public static readonly IReadOnlyDictionary<AppMode, Capabilities> CapabilityMatrix =
    new Dictionary<AppMode, Capabilities>
    {
        [AppMode.Dev] = new(false, true, false, false),
        [AppMode.Test] = new(false, false, true, false),
        [AppMode.Staging] = new(true, false, false, true),
        [AppMode.Production] = new(true, false, false, true),
    };
```

## 2. Registry descriptor

**TypeScript**

```ts
interface EnvVarDescriptor<T> {
  key: string;
  ownerSurfaces: Surface[];
  exposure: "server-secret" | "server-config" | "client-public" | "build-only" | "system-readonly";
  loadingPhase: "runtime-server" | "ssr-hydrated" | "build-time-static" | "edge-per-request";
  description: string;
  valueType: string;
  accepted: string[];
  rejected: { example: string; reason: string; violationCode: string }[];
  schema: Schema<T>;
  requiredIn: Mode[];
  secret?: boolean;
  default?: T;
}
```

**Python**

```python
@dataclass(frozen=True)
class EnvVarDescriptor:
    key: str
    owner_surfaces: tuple[str, ...]
    exposure: Literal["server-secret", "server-config", "client-public", "build-only", "system-readonly"]
    loading_phase: Literal["runtime-server", "ssr-hydrated", "build-time-static", "edge-per-request"]
    description: str
    value_type: str
    accepted: tuple[str, ...]
    rejected: tuple[RejectedExample, ...]
    validator: Callable[[str], Any]
    required_in: frozenset[Mode]
    secret: bool = False
    default: Any = None
```

**Go**

```go
type Exposure string

const (
    ServerSecret Exposure = "server-secret"
    ServerConfig Exposure = "server-config"
    ClientPublic Exposure = "client-public"
    BuildOnly    Exposure = "build-only"
    SystemOnly   Exposure = "system-readonly"
)

type EnvVarDescriptor struct {
    Key          string
    OwnerSurfaces []Surface
    Exposure     Exposure
    LoadingPhase string
    Description  string
    ValueType    string
    Accepted     []string
    Rejected     []RejectedExample
    Validate     func(string) error
    RequiredIn   map[Mode]bool
    Secret       bool
    Default      *string
}
```

**C#**

```csharp
public sealed record EnvVarDescriptor(
    string Key,
    IReadOnlyList<Surface> OwnerSurfaces,
    Exposure Exposure,
    LoadingPhase LoadingPhase,
    string Description,
    string ValueType,
    IReadOnlyList<string> Accepted,
    IReadOnlyList<RejectedExample> Rejected,
    Func<string, ValidationResult> Validate,
    IReadOnlySet<AppMode> RequiredIn,
    bool Secret = false,
    string? Default = null);
```

## 3. Strict validation at boot

The rule is constant: validate once, eagerly, at the seam; required means no fallback; empty string is a state you handle deliberately.

**TypeScript** (schema library optional - Zod/Valibot/ArkType/Effect Schema are examples)

```ts
const parsed = EnvSchema.safeParse(raw);
if (!parsed.success) {
  throw toConfigError(parsed.error); // map issues to violation codes, never echo secrets
}
export const env = Object.freeze(parsed.data);
```

**Python** (Pydantic Settings is one option; dataclasses + explicit checks work too)

```python
from pydantic import AnyHttpUrl, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="forbid")
    env: Mode = Field(alias="APP_ENV")
    api_origin: AnyHttpUrl = Field(alias="APP_API_ORIGIN")

def load_settings(env: Mapping[str, str]) -> Settings:
    try:
        return Settings.model_validate(env)  # eager, no deferred property access
    except ValidationError as exc:
        raise to_config_error(exc) from exc
```

**Go**

```go
func LoadConfig(lookup func(string) (string, bool)) (Config, error) {
    modeRaw, ok := lookup("APP_ENV")
    if !ok || strings.TrimSpace(modeRaw) == "" {
        return Config{}, &ConfigError{Code: "missing-var", Key: "APP_ENV"}
    }
    mode, err := NormalizeMode(modeRaw)
    if err != nil {
        return Config{}, err
    }
    apiOrigin, ok := lookup("APP_API_ORIGIN")
    if !ok || strings.TrimSpace(apiOrigin) == "" {
        return Config{}, &ConfigError{Code: "missing-var", Key: "APP_API_ORIGIN"}
    }
    if err := validateOrigin(apiOrigin); err != nil {
        return Config{}, err
    }
    return Config{Mode: mode, APIOrigin: apiOrigin}, nil
}
```

**.NET** (options validation at startup)

```csharp
builder.Services
    .AddOptions<AppOptions>()
    .Bind(builder.Configuration.GetSection("App"))
    .ValidateDataAnnotations()
    .Validate(o => !string.IsNullOrWhiteSpace(o.Mode), "APP_ENV is required")
    .ValidateOnStart(); // eager: a bad deploy fails before serving

public sealed class AppOptions
{
    [Required] public string Mode { get; init; } = "";
    [Required, Url] public string ApiOrigin { get; init; } = "";
}
```

## 4. Loader / seam

The precedence is a contract: `OS/process environment > .env.<mode>.local > .env.<mode> > .env.local > .env`, or the platform's native source order. The first source wins; intentional empty values must survive.

**TypeScript / Node or Bun**

```ts
const layers = [`.env.${mode}.local`, `.env.${mode}`, ".env.local", ".env"];
for (const file of layers) {
  if (await exists(file)) await loadEnvFile(file, { override: false }); // existing env wins
}
```

**Python**

```python
for layer in (f".env.{mode}.local", f".env.{mode}", ".env.local", ".env"):
    if Path(layer).is_file():
        load_dotenv(layer, override=False)  # existing OS env wins
```

**Go**

```go
// godotenv does not override variables already present in the environment.
for _, layer := range []string{fmt.Sprintf(".env.%s.local", mode), fmt.Sprintf(".env.%s", mode), ".env.local", ".env"} {
    if _, err := os.Stat(layer); err == nil {
        _ = godotenv.Load(layer)
    }
}
```

**.NET**

```csharp
var config = new ConfigurationBuilder()
    .AddJsonFile($"appsettings.{mode}.json", optional: true)
    .AddJsonFile("appsettings.json", optional: true)
    .AddEnvironmentVariables() // added last: OS/container values win
    .Build();
```

## 5. Gate scanning

The gate belongs to the repo's language. Keep the rule classes from `gate-rules.md`; map the detector table to the stack. A minimal Python scanner that can be ported or called from any repo:

```python
ACCESS = {
    "js": re.compile(r"\b(?:process\.env|import\.meta\.env|Bun\.env|Deno\.env)\b|\buseRuntimeConfig\s*\("),
    "py": re.compile(r"\bos\.(?:environ|getenv)\b|\bgetenv\s*\("),
    "go": re.compile(r"\bos\.(?:Getenv|LookupEnv|Environ)\b"),
    "jvm": re.compile(r"\bSystem\.(?:getenv|getProperty)\b"),
    "net": re.compile(r"\bEnvironment\.GetEnvironmentVariable\b|\bIConfiguration\b"),
    "rust": re.compile(r"\benv::(?:var|var_os)\b|\bdotenvy\b"),
}
```

Use ASTs when the language has a stable parser and the rule needs scope awareness; regex plus an allowlist is acceptable for a first pass. Every rule gets a planted-violation test.

## 6. Ecosystem map

| Ecosystem | Env access | Loader examples | Validator examples | Build-time/public channel |
|---|---|---|---|---|
| JS/TS (Node, Bun, Deno) | `process.env`, `Bun.env`, `Deno.env` | dotenv, dotenvx, platform-native | Zod, Valibot, ArkType, Effect Schema, t3-env | `VITE_`, `NUXT_PUBLIC_`, `NEXT_PUBLIC_`, `PUBLIC_`, `REACT_APP_` |
| Python | `os.environ`, `os.getenv` | python-dotenv, Pydantic Settings, django-environ | Pydantic, attrs/cattrs, manual | framework public settings, build-time constants |
| Go | `os.Getenv`, `os.LookupEnv` | godotenv, Viper, envconfig | go-playground/validator, manual | build tags, generated config, ldflags |
| Java/Kotlin | `System.getenv`, `System.getProperty` | Spring profiles, MicroProfile Config, dotenv-java | Jakarta Validation, Spring Binder | Spring profiles, `application-*.yml`, build variants |
| .NET | `Environment.GetEnvironmentVariable`, `IConfiguration` | Microsoft.Extensions.Configuration, DotNetEnv | DataAnnotations, FluentValidation, Options | `appsettings.*.json`, MSBuild properties |
| Rust | `std::env::var`, `env!`, `option_env!` | dotenvy, config, envy | serde + validator, manual | Cargo features, build scripts, `option_env!` |
| Ruby | `ENV`, `ENV.fetch` | dotenv, Rails credentials | dry-schema, ActiveModel | Rails environments, asset build |
| PHP | `getenv`, `$_ENV`, `$_SERVER` | vlucas/phpdotenv, Laravel config | Laravel validator, manual | Laravel `config/`, Vite/Mix prefixes |
| Swift/Kotlin mobile | `ProcessInfo`, `BuildConfig` | xcconfig, Gradle properties, plists | manual | xcconfig, build flavors, generated constants |
| Dart/Flutter | `Platform.environment`, `String.fromEnvironment` | flutter_dotenv, --dart-define | manual | `--dart-define`, build flavors |

## 7. Anti-patterns that cross languages

- A validator that runs lazily on first access instead of at boot.
- A required variable with a default, or an empty string treated as "provided".
- A mode alias implemented as a second mode with a separate matrix.
- A framework-specific prefix hardcoded in the core module.
- A public/build-time channel used for secrets.
- A gate regex that matches comments and docs, then gets broad allowlists to pass.
- A test factory that reads the developer's real environment.
- A generated artifact (template, docs, cache list) maintained by hand beside the registry.

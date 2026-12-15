# 04 - Plugin Asymmetric Immunity (Ch. 17) & Simon Brown's Missing Chapter (Ch. 34)

## 1. Plugin Architecture & Asymmetric Immunity (Uncle Bob, Ch. 17)

Consider **Visual Studio** (Microsoft) and **ReSharper** (JetBrains):
- `ReSharper` depends on `Visual Studio`'s extension contracts.
- `Visual Studio` knows **zero** lines of `ReSharper`.
- **Asymmetric Immunity:** Nothing the ReSharper team does can break Visual Studio.

Build this exact firewall into your own system for BOTH core infrastructure (DB, Web UI, Payments) and optional feature extensions (Slack, WhatsApp, PDF/CSV exporters, LLM providers):

```ts
// Core (Circle 2) owns the Plugin interface + Registry (knows ZERO concrete plugins!)
export interface NotificationPlugin {
  readonly channel: string;
  send(event: CustomerNotification): Promise<Result<void, DeliveryError>>;
}

export class NotificationDispatcher {
  private readonly plugins = new Map<string, NotificationPlugin>();
  register(plugin: NotificationPlugin): void { this.plugins.set(plugin.channel, plugin); }
  dispatch(channel: string, event: CustomerNotification) {
    const p = this.plugins.get(channel);
    return p ? p.send(event) : Promise.resolve(err({ code: "UNSUPPORTED_CHANNEL" }));
  }
}
```

- **Deletion Immunity Test:** Delete any `plugins/<name>/` folder and its 1 registration line in `Main`; Core and all other plugins MUST still compile and pass 100% of Ring 1/2 tests.
- **Zero Plugin-to-Plugin Coupling:** `plugins/slack` must never import `plugins/stripe`.

---

## 2. Simon Brown's Missing Chapter (Ch. 34): Organization vs. Encapsulation

Simon Brown exposes the fatal last-mile trap: **all four code organization styles collapse into the exact same unrestricted spaghetti graph if you mark every type `public` / `export`!**

### Comparing the Four Organization Styles

| Style | Grouping Axis | Screams Domain? | Encapsulation Power | Key Failure Mode |
| :--- | :--- | :--- | :--- | :--- |
| **1. Package by Layer** | Technical (`web/`, `service/`, `repo/`) | No | Weak (cross-layer types must be `public`) | Invites **Relaxed Layered Architecture** (web bypassing service straight to repo); violates CCP. |
| **2. Package by Feature** | Vertical feature (`orders/` with Controller + Service + Repo) | Yes | Medium (`Controller` is only public entry) | Other components cannot call `orders` without going through HTTP Controller -> everything becomes `public` again. |
| **3. Ports and Adapters** | Inside (`domain/`) vs. Outside (`web/`, `db/` or `infra/`) | Partial | High if outer trees split | **The Peripherique Anti-Pattern:** Putting all outer code in one `infra/` tree lets `infra/web/` bypass domain straight into `infra/db/`. |
| **4. Package by Component** *(Recommended Hybrid)* | Screaming coarse components (`orders/`, `billing/`) hiding business + persistence behind **1 narrow public facade**, with Web/Delivery outside | **Yes (Loudly)** | **Highest** (compiler hides `OrdersRepository` completely!) | Must preserve clean internal `domain/` vs. `adapters/` split *inside* each component for testability. |

### Defeating the Peripherique Anti-Pattern

Named after Paris's ring road (*Boulevard Périphérique*), this occurs when outer delivery code (`web/`, `http/`, `app/`) circumvents the domain to call outer persistence code (`db/`, `prisma/`, `repositories/`) directly. Defeat it via:
1. **Package by Component:** Make `PostgresOrdersRepo` private/`internal` inside `orders/` so external `delivery/` code cannot import it.
2. **Split Outer Workspace Packages:** In monorepos, keep `delivery-web` and `persistence-db` in separate packages where `delivery-web` does not depend on `persistence-db`.
3. **Mechanical Gate (`no-peripherique-bypass`):** Enforced automatically by `structure_harness.py check`.

---

## 3. Leaning on the Compiler: Encapsulation Across Language Families

Lean on the compiler first, static architecture linters second, code review last:

| Language | Native Compiler / Module Encapsulation | Static Reinforcement | Public vs. Private Surface |
| :--- | :--- | :--- | :--- |
| **Go** | **`internal/` directory** inside each component (`internal/orders/internal/...` - compiler-enforced!) | `golangci-lint` `depguard` + `structure_harness.py` | Public: `orders/orders.go`. Private: `orders/internal/*`. |
| **Rust** | Default-private modules (`pub(crate)`) + Cargo workspace crates (compiler-enforced DAG!) | Cargo + `structure_harness.py` | Public: narrow `lib.rs`. Private: `mod domain`, `mod db`. |
| **Java / Kotlin** | **Package-private** (omit `public`!) + JPMS `exports` | **Spring Modulith** (`.internal` sub-packages) + **ArchUnit** (Robert C. Martin & Dowalil metrics!) | Public: `OrdersComponent` + DTOs. Private: `*Impl`, `*Repository`. |
| **C# (.NET)** | **`internal`** types inside per-component `.csproj` assemblies | `NetArchTest` / `ArchUnitNET` + `structure_harness.py` | Public: `IOrdersComponent` + DTOs. Private: `internal class SqlOrdersRepo`. |
| **TypeScript / JS** | **`package.json` `"exports"` map** (blocks deep imports under `bundler`/`nodenext`) + `#private` | **Softarc Sheriff** (`sheriff.config.ts`) + `structure_harness.py` | Public: explicit named `public.ts`. Private: internal modules & ORM schemas. |
| **Python** | No compiler visibility (`_` is convention only) | **Gauge Tach** (`tach.toml` strict interfaces) + `ArchUnitPython` + `structure_harness.py` | Public: explicit `__all__` in `api.py`. Private: `domain/`, `adapters/`. |
| **Ruby / PHP / Swift** | Ruby `private`/`protected` is method-level only (no package privacy); PHP has no native encapsulation (PSR-4 + `final` is the ceiling); Swift `internal` is module-scoped (use one SwiftPM target per component) | Convention + architecture tests (`rspec` boundary specs, PHPStan rules, Swift `package` access) + `structure_harness.py` | Public: one explicit entry file/class per component (`component.rb`, `Component.php`, `Component.swift`). Private: everything else by convention + lint gate. |

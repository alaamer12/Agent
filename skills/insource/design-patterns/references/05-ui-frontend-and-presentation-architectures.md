# Reference 05: UI, Mobile & Modern Frontend Architectures

Presentation patterns keep rendering, state management, navigation, and business rules separated so UIs remain testable, glitch-free, and responsive under async races.

## Table of Contents
1. [MVC (Classic Smalltalk vs. Web Request/Response)](#1-mvc-classic-smalltalk-vs-web-requestresponse)
2. [MVP (Passive View vs. Supervising Controller)](#2-mvp-passive-view-vs-supervising-controller)
3. [MVVM & MVVM-C (Coordinator)](#3-mvvm--mvvm-c-coordinator)
4. [MVI / UDF (Unidirectional Data Flow — Elm, TCA, Compose)](#4-mvi--udf-unidirectional-data-flow--elm-tca-compose)
5. [VIPER & RIBs (Large-Scale Modular Mobile)](#5-viper--ribs-large-scale-modular-mobile)
6. [Flux / Redux / Signals & Server-State Separation](#6-flux--redux--signals--server-state-separation)
7. [Modern Web & Component Composition Patterns (Islands, RSC, Optimistic UI, Compound, Headless)](#7-modern-web--component-composition-patterns)
8. [Master UI Architecture Comparison Matrix](#8-master-ui-architecture-comparison-matrix)

---

## 1. MVC (Classic Smalltalk vs. Web Request/Response)

* **Classic Smalltalk MVC (GoF Ch. 1):** Composed of **Observer** (Model notifies Views), **Composite** (nested Views), and **Strategy** (Controller swaps input handling).
* **Web MVC (Rails, Django, ASP.NET MVC):** Request -> Controller -> Model -> stateless View render.
* **UIKit MVC Anti-Pattern ("Massive View Controller"):** ViewControllers inherit UI lifecycle + presentation + networking + routing, collapsing into untestable 2,000-line classes.

---

## 2. MVP (Passive View vs. Supervising Controller)

Designed for UI toolkits lacking reactive data binding (classic UIKit, legacy Android, WinForms):
* **Passive View (Default):** View is completely dumb (`showName`, `showLoading`, `showError`); Presenter drives every update via a narrow `ViewProtocol`—fully unit-testable with fake Views.
* **Supervising Controller:** View binds simple properties directly to the Model; Presenter coordinates complex view logic and user gestures.

---

## 3. MVVM & MVVM-C (Coordinator)

* **MVVM:** `View` reactively binds to `ViewModel` (`@Published`, `StateFlow`, `INotifyPropertyChanged`, Signals). `ViewModel` holds **zero reference to the View** and delegates domain logic to Use Cases/Services.
* **MVVM-C (Adding Coordinator):** Extracts screen-to-screen navigation and deep linking out of ViewControllers/ViewModels into dedicated `Coordinator` objects—delivering clean reusable flows without VIPER's full 5-layer ceremony.

---

## 4. MVI / UDF (Unidirectional Data Flow — Elm, TCA, Compose, SwiftUI)

**Problem:** An MVVM ViewModel with 7 independent mutable flags (`isLoading`, `isRefreshing`, `error`, `items`, `empty`) permits illegal combinations (`isLoading && error != null`) and async race flickers.
**Fix:** Model screen state as **one immutable Sum Type** (`Idle | Loading | Loaded(items) | Error(msg)`) updated exclusively through a pure `Reducer(State, Intent) -> (NewState, SideEffects)`:

```text
User Event (Intent) ──▶ Pure Reducer(State, Intent) ──▶ Single Immutable State ──▶ View
                                    │
                                    ▼ (async I/O dispatches new Intent)
                              Effect Runner
```
* 100% deterministic unit tests (`assert reduce(loading, Loaded(xs)) == Loaded(xs)`), zero impossible states, built-in time-travel debugging.

---

## 5. VIPER & RIBs (Large-Scale Modular Mobile)

### 5.1 VIPER (5 Strict Layers)
```text
View ◀──▶ Presenter ◀──▶ Interactor ◀──▶ Entity (plain data)
              ▲
              ▼
            Router (Wireframe + Module Builder/Assembly)
```
* **View:** Passive rendering + forwards UI events to Presenter.
* **Presenter:** Formats Entities into display ViewModels and coordinates Interactor & Router (zero UIKit imports).
* **Interactor:** Pure business logic & use cases (zero UI imports).
* **Entity:** Plain data structs.
* **Router:** Owns screen construction, DI wiring, and transitions.
* **Trade-Off:** Maximum isolation for 50+ engineer imperative mobile teams, but heavy boilerplate (5–7 files/protocols per screen)—overkill for small apps or declarative SwiftUI/Compose.

### 5.2 RIBs (Router–Interactor–Builder — Uber)
Business-logic-driven tree architecture where **Interactors** drive the module hierarchy and Views are *optional* (supports viewless modules like session/location controllers).

---

## 6. Flux / Redux / Signals & Server-State Separation

* **Flux / Redux / Zustand / Pinia:** Centralized or slice-based store mutated only via dispatched `Actions` -> pure `Reducers`.
* **Fine-Grained Reactive Signals (Solid, Angular, Preact, Vue):** Automatic dependency tracking updates *only* the exact DOM text node affected without diffing an entire Virtual DOM tree—topologically ordered to prevent diamond glitches (Ref 03 §7).
* **Modern Web Rule — Separate Server Cache State From Client UI State:** Never hand-code loading/retry/dedup/invalidation boilerplate for API responses inside Redux. Use dedicated server-state caches (**TanStack Query / SWR**) and reserve client stores strictly for local UI state (modals, filters, drafts).

---

## 7. Modern Web & Component Composition Patterns

* **Optimistic UI with Rollback:** Immediately apply user mutations locally (e.g., liking a post, reordering a card) while the HTTP request is in flight; store a Memento snapshot of prior state and automatically roll back + surface toast error if the server rejects.
* **Compound Components:** Related components (`<Tabs>`, `<Tabs.List>`, `<Tabs.Panel>`) share implicit state via Context so consumers compose flexible layouts without 25 prop flags.
* **Headless UI / Behavior Primitives:** Components/hooks provide 100% of keyboard navigation, ARIA accessibility, focus trapping, and state logic with **zero styling** (Radix UI, Headless UI, React Aria), delegating visuals completely to callers.
* **Controlled vs. Uncontrolled Components:** Support both internal state (uncontrolled, zero ceremony) and caller-owned state (`value` + `onChange`, controlled) for reusable inputs.
* **Islands Architecture (Astro) & React Server Components (RSC) / Streaming SSR:** Render static HTML on the server with zero client JS by default, hydrating *only* interactive "islands" and streaming slow async subtrees progressively via `<Suspense>` boundaries.
* **Humble Object Pattern (UI Testability):** Keep platform-bound view classes (DOM, UIKit, Canvas) razor-thin (<20 lines of pure delegation) so 95% of presentation logic lives in plain framework-free classes/functions.

---

## 8. Master UI Architecture Comparison Matrix

| Architecture | Data Flow | State Shape | Boilerplate | Best Fit |
| :--- | :--- | :--- | :---: | :--- |
| **Web MVC** | Req -> Controller -> View | Stateless per request | Low | Server-rendered HTML apps, traditional web backends |
| **MVP (Passive)** | Imperative View interface | Scattered in Presenter | Medium | Imperative UI toolkits without data binding |
| **MVVM / MVVM-C** | Reactive binding (+ Coordinator) | Observable fields | Low–Med | Standard SwiftUI, Compose, Blazor, WPF, Vue |
| **MVI / UDF** | Strict `Intent -> Reducer -> State` | Single immutable ADT | Medium | Race-prone async screens, complex interactive apps |
| **VIPER / RIBs** | Strict 5-layer / logic-driven tree | Isolated per module | High | Massive multi-team imperative mobile codebases |
| **Islands / RSC** | Server-first + selective hydration | Server state + local UI | Low–Med | Content-heavy & high-performance modern web apps |

---

## 9. Polyglot Implementation Blueprints (MVI/UDF Reducer & VIPER Boundaries)

### TypeScript — MVI / Unidirectional Data Flow (Impossible States Eliminated)
```ts
type ScreenState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "loaded"; items: readonly Item[] }
  | { kind: "error"; message: string };

type Intent =
  | { type: "FETCH" }
  | { type: "FETCH_OK"; items: readonly Item[] }
  | { type: "FETCH_ERR"; message: string };

function reduce(state: ScreenState, intent: Intent): ScreenState {
  switch (intent.type) {
    case "FETCH":     return { kind: "loading" };
    case "FETCH_OK":  return { kind: "loaded", items: intent.items };
    case "FETCH_ERR": return { kind: "error", message: intent.message };
  }
}
```

### Swift — VIPER Module Boundaries (Zero UIKit in Interactor & Presenter)
```swift
struct Product { let id: String; let title: String; let cents: Int }

protocol ProductInteractorInput { func load() }
protocol ProductInteractorOutput: AnyObject { func didLoad(_ items: [Product]) }
protocol ProductView: AnyObject { func render(titles: [String]) }
protocol ProductRouter { func openDetail(id: String) }

final class ProductPresenter: ProductInteractorOutput {
    weak var view: ProductView?
    private let interactor: ProductInteractorInput
    private let router: ProductRouter
    init(interactor: ProductInteractorInput, router: ProductRouter) {
        self.interactor = interactor; self.router = router
    }
    func onAppear() { interactor.load() }
    func onTap(id: String) { router.openDetail(id: id) }
    func didLoad(_ items: [Product]) { view?.render(titles: items.map(\.title)) }
}
```

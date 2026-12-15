# 03 - Architectural SOLID: OCP, LSP, ISP & DIP Beyond Class Trivia (Ch. 8-11)

*(Actor-based **SRP - Ch. 7** is deeply operationalized in Part 3 `structure` as the Actor/CCP axis.)*

## 1. OCP: Hierarchy of Protection & Information Hiding (Ch. 8)

> **If Component A should be protected from changes in Component B, then Component B should depend on Component A.**

In Uncle Bob's Financial Report example (Web HTML -> Print PDF with zero calculation edits):
1. **Partition by Actor/Change Rate (SRP)** and organize into a **Hierarchy of Protection** (`Views -> Presenters -> Controllers -> Interactors` and `Database -> Interactors`).
2. **Directional Control (DIP):** Invert outgoing calls (`FinancialDataGateway`, `FinancialReportPresenter`) so outer churn never ripples inward.
3. **Information Hiding (Break Transitive Dependencies):** Place a narrow `FinancialReportRequester` interface between `Controller` and `Interactor` so `Controller` does not acquire a transitive compile-time dependency on `FinancialEntities`.
4. **Mechanical Guard:** Eliminate 4+ branch `switch(format/provider/channel)` or `if/elif` chains inside Core (`no-ocp-type-dispatch-sprawl`); use a Core-owned interface + registry populated in `Main`.

## 2. LSP: Contract Substitutability Across Services & Adapters (Ch. 9)

LSP is NOT just "Square vs. Rectangle" inheritance trivia - it governs **REST APIs, microservices, and plugin contracts**:
- **The Acme Taxi Violation (Ch. 9):** All taxi providers accept `/destination/...`, except giant partner **Acme** expects `/dest/...`. Putting `if (uri.startsWith("acme.com"))` inside Core dispatch code violates architectural LSP and turns Core into a brittle landmine!
- **Architectural Fix:** Normalize non-conforming vendor schemas privately inside an outer **Anti-Corruption Adapter** (or config-driven outer mapper) so Core interacts strictly with 100% substitutable contracts.
- **Zero Partial-Contract Stubs:** Throwing `NotImplementedError` / `UnsupportedOperationException` or branching on `instanceof`/`isinstance` in Core proves a broken LSP contract (fix by segregating the fat interface via ISP!).

## 3. ISP: Narrow Contracts & Zero Unused Dependency Baggage (Ch. 10)

- **Interface Level:** Keep interfaces/Protocols narrow (`<= 7` methods as a heuristic default, `no-isp-fat-interface`; tune via contract) so callers and test fakes never carry unused methods.
- **Architectural Level (Static AND Dynamic Languages!):** Even in Python/JS where unused methods don't trigger recompilation, **module-level ISP** (`System S -> Framework F -> Database D`) means depending on a bloated framework/library drags unused transitive failures, CVEs, and forced redeployments into `S`.

## 4. DIP: Volatile-Only Inversion & The Abstract Factory Curved Line (Ch. 11)

Four concrete rules - calibrated strictly to **volatile** concretions:
1. Don't refer to *volatile* concrete classes - refer to abstract interfaces.
2. Don't derive from *volatile* concrete classes (`no-dip-volatile-concrete-inheritance`).
3. Don't override concrete functions (overriding inherits the base method's dependencies).
4. Never mention volatile concrete names outside Factories / `Main`.

### The Abstract Factory Crossing the Curved Line (Ch. 11 Fig. 11.1)

Creating an object (`new ConcreteImpl()`) inevitably names a concrete class. Uncle Bob solves this with an **Abstract Factory (`ServiceFactory` interface inside the Abstract Component, implemented by `ServiceFactoryImpl` across the curved architectural line in the Concrete Component, instantiated once in `Main`)**:
- **Control flow** crosses from Abstract -> Concrete (`Application -> ServiceFactory.makeSvc() -> ServiceFactoryImpl -> ConcreteImpl`).
- **Source-code dependencies** ALL cross the curved line in ONE direction: Concrete -> Abstract!

### Uncle Bob's Anti-Slop Exception (Ch. 11 p. 107-108)

**Tolerate rock-solid, non-volatile platform concretions** (`String`, stdlib collections, math). Never create speculative `IStringHelper`, `IListWrapper`, or `IDateHelper` interfaces (`no-dip-speculative-stable-abstraction`)!

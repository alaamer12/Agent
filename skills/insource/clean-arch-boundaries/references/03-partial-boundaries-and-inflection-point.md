# 03 - Partial Boundaries (Ch. 24) & The Inflection Point Rule (Ch. 25)

## 1. Three Partial Boundary Patterns (Avoiding Premature Full-Boundary Cost)

| Partial Pattern | Mechanism | Cost Saved | Erosion Risk | Mechanical Defense |
| :--- | :--- | :--- | :--- | :--- |
| **1. Skip the Last Step** *(FitNesse)* | Full reciprocal interfaces & DTOs compiled into **1 single deployable**. | Zero multi-package release/versioning overhead. | Shortcuts gradually cross the line once everyone forgets the split. | Keep CI boundary checks active continuously. |
| **2. One-Dimensional Strategy** | DIP in ONE direction (`Client -> Interface <- ServiceImpl`). | Half the interface boilerplate; preserves testability. | **Dotted-line backchannel (Fig. 24.1):** `ServiceImpl` imports `Client` back! | `no-partial-boundary-backchannel` + cycle check. |
| **3. Facade Pattern** | Single `ServiceFacade` delegates to hidden internal services (no DIP). | Minimal code; clean entry point. | Callers bypass Facade directly to hidden internals (Fig. 24.2); transitive recompile. | Hide internals (`internal`/package-private) + `no-partial-boundary-backchannel`. |

## 2. Multi-Stream Boundaries & The Inflection Point Rule (Ch. 25: Hunt the Wumpus)

Real systems grow into **3+ streams** (e.g., `Language` -> `TextDelivery`, `DataStorage`, `Network`, and internal split `MoveManagement -> PlayerManagement`). In every stream, the **upstream (higher-level) policy owns the boundary API**.

**Inflection Point Law (Ch. 25):** Watch continuously as the system evolves and promote a boundary (`None -> Partial -> Full -> Package -> Service`) - or demote it back down - right when **the cost of implementing the boundary drops below the cost of continuing without it**.

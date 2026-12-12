# 03 - Component Coupling & Quantitative Metrics: ADP, SDP, SAP & Main Sequence (Ch. 14)

## 1. ADP: The Acyclic Dependencies Principle

> **Allow no cycles in the component dependency graph.**

### Why Cycles Destroy Teams AND Parallel AI Agents

Uncle Bob calls the failure mode **"The Morning After Syndrome"**: you get your code working, go home, and return to find it broken because someone else modified a component you depend on. In 2026, this happens inside minutes as **Parallel Multi-Agent Collision Syndrome**: two sub-agents edit `orders` and `billing` concurrently, and because `orders <-> billing` form a cycle, they effectively collapse into one indivisible mega-component with no valid build order and no isolated testing!

### Two Proven Moves to Break Any Component Cycle

1. **Move 1 - Apply DIP (Preferred):** If `Entities` depends on `Authorizer` while `Authorizer` depends on `Interactors -> Entities`, declare a narrow interface (`PermissionChecker`) inside `Entities` and have `Authorizer` implement it. The edge flips and the graph becomes a DAG again.
2. **Move 2 - Extract a New Lower-Level Component:** Create a new leaf component (`permissions` or `shared/kernel`) containing the minimal shared primitives that both sides depend on.

### Uncle Bob's Anti-Dogma Warning: Component Graphs CANNOT Be Designed Top-Down!

Read Chapter 14 carefully: **component dependency diagrams are NOT functional decompositions; they are maps of buildability and maintainability.**
- **AI Agent Slop Trap:** Asking an agent on Day 0 to invent a 15-package component diagram before any domain classes exist guarantees wrong CCP boundaries, speculative CRP splits, and hidden cycles.
- **The "Jitters":** Component structures evolve **bottom-up** alongside the logical design. As modules accumulate, CCP groups co-changing code, CRP trims unneeded deps, and ADP breaks emerging cycles (causing the graph to "jitter and grow").

---

## 2. SDP: The Stable Dependencies Principle

> **Depend in the direction of stability.**

### Stability != Frequency of Change (The Penny vs. Table Analogy)

Stand a penny on its edge: it might not move for hours, yet it is **unstable** because a tiny breath topples it. A heavy wooden table is **stable** because moving it requires massive effort.

In software, **positional stability** is measured by how hard a component is to change because of how many external components depend on it:

- **$\text{Fan-in}$ ($C_a$, Afferent Coupling):** Number of external modules/classes outside this component that depend on elements inside this component.
- **$\text{Fan-out}$ ($C_e$, Efferent Coupling):** Number of external modules/classes outside this component that this component depends on.
- **Instability Metric ($I$):**

$$I = \frac{\text{Fan-out}}{\text{Fan-in} + \text{Fan-out}} \in [0, 1]$$

| Metric Value | Role | Characteristics |
| :--- | :--- | :--- |
| **$I = 0$** | **Maximally Stable** | Responsible (many dependents) & Independent (0 outgoing deps). Hard to change; high-level policy or stable contracts belong here. |
| **$I = 1$** | **Maximally Unstable** | Irresponsible (0 dependents) & Dependent (depends on others). Easy to change; volatile UI, delivery adapters, experiments, and `Main` belong here. |

### The SDP Invariant & Fixing Stable -> Flexible Violations

**Rule:** For every directed dependency edge $A \to B$ between components, **$I$ MUST decrease in the direction of dependency**:

$$I(A) \ge I(B)$$

**Not all components should be stable!** If everything had $I = 0$, the system would be frozen solid. You WANT volatile/flexible components to stay unstable ($I \approx 1$) so they remain cheap to change.

**Violation Example:** A stable core component `Orders` ($I = 0.2$) hangs a direct import on a flexible component `PromoExperiments` ($I = 0.8$). Without changing a single line inside `PromoExperiments`, it just became rigid!
**Fix (Fig. 14.11):** Apply DIP - create a narrow abstract interface (`PromoDiscountPort`, owned by `Orders` or an abstract contract component `OrderContracts` with $I = 0$) and have `PromoExperiments` ($I = 1$) implement it. Now all arrows point toward decreasing $I$.

---

## 3. SAP: The Stable Abstractions Principle & The Main Sequence

> **A component should be as abstract as it is stable.**

SDP + SAP together equal **DIP at the component level**:
- **Stable components ($I \to 0$)** hold high-level policies and contracts, so they MUST be **abstract ($A \to 1$)** to remain extensible via OCP without modification.
- **Unstable components ($I \to 1$)** are designed to change easily, so they SHOULD be **concrete ($A \to 0$)**.

### Measuring Abstractness ($A$) - Modern Polyglot Calibration (2026)

Uncle Bob defined $A = \frac{N_a}{N_c} \in [0, 1]$ (ratio of abstract types to total types in the component). In 2002 Java/C++, $N_a$ only counted `abstract class` and `interface`. In modern polyglot codebases, using Java-only counting causes false `Zone of Pain` alarms! Calibrate $N_a$ natively per language (implemented directly in `scripts/structure_harness.py metrics`):

| Language | Counted as Abstract Contract ($N_a$) | Counted as Concrete Unit ($N_c - N_a$) |
| :--- | :--- | :--- |
| **TypeScript** | `interface`, `abstract class`, exported contract/function/union `type` aliases | Concrete `class`, exported runtime functions/objects |
| **Python** | `typing.Protocol` subclasses, `ABC` / `@abstractmethod` classes *(Note: Uncle Bob p. 144 observes dynamic languages don't require separate abstract-only packages, though `Protocol` contracts make boundaries statically verifiable)* | Concrete classes & top-level runtime functions |
| **Go** | `type ... interface` declarations | Concrete `struct` types & package functions |
| **Rust** | `trait` declarations | Concrete `struct` / `enum` / `impl` blocks |
| **Java / C# / Kotlin** | `interface`, `abstract class` | Concrete `class`, `record`, `struct` |

### The Main Sequence, Zones of Exclusion & Distance ($D$)

Plot Instability $I$ on the X-axis and Abstractness $A$ on the Y-axis:

```text
A (Abstractness)
1.0 | (0,1) Stable & Abstract           Zone of Uselessness (1,1)
    |     \                              [Dead / speculative AI interfaces!]
    |      \   <--- THE MAIN SEQUENCE (D = 0)
    |       \
    |  Zone  \
    | of Pain \
0.0 | (0,0)____\_______________________ (1,0) Unstable & Concrete
   0.0                                 1.0   I (Instability)
```

**Distance from the Main Sequence:**

$$D = |A + I - 1| \in [0, 1]$$

- **$D \approx 0$ (On the Main Sequence):** Optimal balance between stability and abstractness.
- **Zone of Pain ($I \approx 0, A \approx 0, D \to 1$):** Maximally stable AND maximally concrete (rigid!).
  - **CRITICAL VOLATILITY EXCEPTION (Ch. 14 p. 147-148):** Volatility is the hidden 3rd axis! Concrete **non-volatile** utilities (`java.lang.String`, `shared/kernel` `Money` / `Result` / `EmailAddress`) are **completely harmless** at $(0, 0)$ because they almost never change. **Volatile** concrete components in the Zone of Pain (shared DB schemas, `src/utils/helpers.ts`, concrete business services everyone imports) are catastrophic!
- **Zone of Uselessness ($I \approx 1, A \approx 1, D \to 1$):** Maximally abstract AND nobody depends on it - dead orphan interfaces and speculative `IFoo` AI slop!

### How to Use $I$, $A$, and $D$ Pragmatically ("A Metric Is Not a God")

Uncle Bob concludes Chapter 14 with vital engineering humility: **metrics are diagnostic sensors against an arbitrary ideal, not gods.**
1. Track component $D$, mean, and variance over releases (via `structure_harness.py metrics` or `ArchUnit` / `ArchUnitPython`) to spot architectural drift early (e.g., `Payroll` jumping from $D = 0.05$ to $D = 0.45$ across two releases).
2. Always pair Zone-of-Pain alerts with a **Volatility check**: if a low-$I$/low-$A$ package changes frequently in `git log`, refactor it immediately; if it is a frozen leaf value library, leave it alone.
3. Combine Robert C. Martin's $(I, A, D)$ with **Herbert Dowalil's Visibility Metric** (ratio of public to hidden elements inside each component) to measure Simon Brown's Ch. 34 Encapsulation quantitatively.

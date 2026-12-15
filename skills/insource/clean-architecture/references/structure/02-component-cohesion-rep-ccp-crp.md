# 02 - Component Cohesion: REP, CCP, CRP & The Tension Triangle (Ch. 12 & 13)

## 1. What Is a Component? (Ch. 12 + Simon Brown Synthesis)

- **Uncle Bob (Ch. 12):** Components are the **granule of deployment** (JARs, DLLs, Gems, JS/TS workspace packages, Python wheels, Rust crates, Go modules) that retain the ability to be independently deployed and independently developed.
- **Simon Brown (Ch. 34):** Even inside a single-binary monolith, a component is a **cohesive grouping of related functionality behind a clean narrow interface** (C4 Component) that serves as a stepping stone to independent deployables if/when needed.

**Core Question of Chapter 13:** *Which classes/modules belong inside the same component, and which MUST be split apart?*

---

## 2. The Three Principles of Component Cohesion

### 1. REP: The Reuse/Release Equivalence Principle

> **The granule of reuse is the granule of release.**

Nobody can safely reuse a component unless it has a coherent overarching theme, tracked versioning/release boundaries, and clear release notes/contracts.
- **Modern Monorepo / Workspace Meaning:** If multiple apps or services reuse a component (e.g., `@acme/pricing-engine`, `packages/auth-client`), package it as a cohesive, explicitly versioned workspace package with a clean changelog and contract - never copy-paste random files or depend on an untracked `misc/` folder.
- **AI Agent Rule:** Never group unrelated classes into one shared library just because "they are reusable." Every reusable package must represent ONE cohesive domain or technical capability.

### 2. CCP: The Common Closure Principle (Component-Level SRP)

> **Gather into components those classes that change for the same reasons and at the same times. Separate into different components those classes that change at different times and for different reasons.**

For most business applications, **maintainability (localized change) is far more important than reusability**. When a business requirement changes, you want all edits confined to **ONE component** so you only test, review, and redeploy one unit.
- **Connection to OCP & SRP:** CCP is SRP restated for components and operationalizes strategic closure (OCP) against the most frequent change axes.
- **2026 AI Agent Superpower:** **CCP IS Context-Window Locality.** When everything that changes together for `orders` lives inside `src/orders/`, an agent (or sub-agent) finishes a feature inside one folder without loading or colliding with `billing/` or `shipping/`.
- **Anti-Pattern Violating CCP ("Shotgun Changes"):** Horizontal `package-by-layer` (`controllers/`, `services/`, `repositories/`, `dtos/`). Adding one field to `Order` forces modifying 5 distant directories!

### 3. CRP: The Common Reuse Principle (Component-Level ISP)

> **Don't force users of a component to depend on things they don't need.**

CRP tells you more about what **NOT** to put together than what to put together. When Component A imports even ONE small function from Component B, Component A now depends on **all of Component B** - inheriting B's transitive dependencies, rebuilds, test runs, security vulnerabilities, and breaking changes.
- **Connection to ISP:** ISP warns against depending on fat interfaces with unused methods; CRP warns against depending on fat components with unused classes/modules.
- **2026 AI Agent Anti-Pattern Violating CRP ("Dependency Magnets"):**
  - `src/utils/` or `src/common/` holding date formatters, Stripe helpers, CSV parsers, and React hooks all in one package. Changing the CSV parser forces rebuilding and re-testing the entire app!
  - Fat `shared/` packages where 80% of files are actually used by only 1 component. (Detected automatically by `structure_harness.py map` Single-Consumer Shared warning!)

---

## 3. Resolving the Cohesion Tension Triangle (Fig. 13.1)

The three cohesion principles actively pull against each other:
- **REP** and **CCP** are **inclusive** forces (they pull modules *together*, making components larger).
- **CRP** is an **exclusive** force (it pushes modules *apart*, making components smaller).

```text
                       REP (Group for Reusers)
                         /                 \
        [Too many       /                   \    [Too many
         components    /   Where does your   \    unneeded
         change]      /    component live?    \   releases]
                     /                         \
      CRP (Split to avoid <------------------> CCP (Group for
      unneeded deps)       [Hard to reuse]      Maintenance)
```

| Optimizing Only... | Resulting Failure Mode | Real-World Symptom |
| :--- | :--- | :--- |
| **REP + CRP** *(neglecting CCP)* | **Shotgun Changes** | Every simple feature forces synchronized PRs and releases across 5 micro-packages. |
| **CCP + REP** *(neglecting CRP)* | **Dependency Magnets / Unneeded Releases** | Bloated shared packages force every consumer to rebuild/retest on unrelated edits. |
| **CCP + CRP** *(neglecting REP)* | **Hard to Reuse Externally** | Fine for early apps! Localizes changes cleanly without external package overhead. |

### The Dynamic Lifecycle Rule (How Position Moves Over Time)

Uncle Bob emphasizes that the right position in the triangle is **dynamic, not static**:
1. **Early / Growing Product (Default for Most Apps):** Start firmly on the **right-bottom side (CCP + CRP)** - prioritize develop-ability, fast localized edits, and zero dependency magnets over premature external reuse.
2. **Mature / Multi-App Platform:** As other apps/teams genuinely begin consuming a stable capability, gradually slide left toward **REP** by extracting that cohesive capability into a versioned internal package with a narrow contract.

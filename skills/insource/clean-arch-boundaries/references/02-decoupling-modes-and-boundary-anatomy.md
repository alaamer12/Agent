# 02 - Decoupling Modes, Boundary Anatomy & 2026 AI Agent Economics (Ch. 16 & 18)

## 1. The Elastic Decoupling Continuum (Ch. 16 & Ch. 18)

| Decoupling Mode | Physical Mechanism | Comm Cost | Chattiness | Independent Deploy? | AI Agent Velocity (2026) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Source-Level (Modular Monolith)** | Encapsulated components in 1 address space & 1 build. | Nanoseconds | High (cheap) | No (independent develop-ability) | **Highest** (1 repo, compiler types, ACID, full call graph) |
| **2. Deployment-Level (Components)** | Independently built units (JAR, DLL, Wheel, workspace pkg, crate) in 1 process. | Nanoseconds | High | Yes | **Very High** (typed compile-time contracts in monorepo) |
| **3. Local Process** | Separate OS processes via IPC/sockets/pipes. | Microseconds-ms | Low | Yes | **Medium** |
| **4. Network Service (Microservice)** | Location-agnostic processes over HTTP/gRPC/Queue. | **10ms - seconds** | **ZERO!** | Yes (only if own DB!) | **Lowest** (context fragmentation + Sagas) |

**Elastic Scaling Law (Ch. 16 p. 174-175):** Keep components in the same address space as long as possible while preserving the seam to extract a service later - AND preserve the freedom to **slide back down into a monolith** when operational needs shrink.

### Boundary Anatomy Invariants (Ch. 18)

1. **Threads Are NOT Architectural Boundaries:** Never spawn raw threads/workers/goroutines inside Circle 1 pure domain policy.
2. **Data Definition Side Law:** Boundary Data Structures (`<DS>`) live on the **higher-level (inner) side** so dependencies point strictly inward.
3. **Physical Location Ignorance:** Higher-level services MUST NEVER hardcode physical URIs/ports of lower-level services (`http://billing-svc:8080`).

## 2. Empirical 2026 AI Agent Locality Evidence

- **ModulithBench (May 2026):** AI coding agents working on identical features in a Modular Monolith vs. Microservices required **~40% fewer tool calls**, achieved **+27% higher reliability**, and preserved **3/3 ACID atomicity** vs. **0/3** in microservices.
- **Why:** Unstructured monoliths cause *context rot*; polyrepo microservices cause *context fragmentation* and force ~60 lines of network/DTO/retry plumbing per 20 lines of domain logic. A **Modular Monolith** gives small, crisp context slices plus direct typed Static Connascence and local ACID transactions.

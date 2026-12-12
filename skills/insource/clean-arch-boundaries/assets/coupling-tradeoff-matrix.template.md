# Coupling & Boundary Trade-Off Matrix - [Module A <-> Module B]

Fill out before introducing a new boundary, Event Bus, Mediator, or Service split.

## 1. Coupling Diagnosis (Khononov + Connascence)

- **Essential or Accidental Coupling?:** `[Essential domain tie | Accidental shortcut]`
- **Current Connascence Type:** `[Static: Name/Type/Meaning/Position/Algorithm | Dynamic: Execution/Timing/Value/Identity]`
- **Integration Strength:** `[Intrusive | Functional | Model | Contract]`
- **Distance:** `[Low: same component/repo | High: separate service/team]`
- **Volatility (Pragmatism Valve):** `[High: weekly | Medium | Low/Frozen: rare]`

## 2. Integrators vs. Disintegrators Scorecard

| Force | Weight (0-3) | Evidence |
| :--- | :--- | :--- |
| **Integrator: ACID Transaction Atomicity Needed** | `[0-3]` | `[e.g. order + inventory reservation]` |
| **Integrator: Tight Sequential Workflow / Operational Data Join** | `[0-3]` | `[e.g. 3NF split causes N+1 RPC joins]` |
| **Integrator: High-Churn Shared Domain Logic** | `[0-3]` | `[e.g. modified together every sprint]` |
| **Disintegrator: Different Actors / Asymmetric Volatility** | `[0-3]` | `[e.g. CFO vs. COO]` |
| **Disintegrator: Extreme Asymmetric Scaling (>3x Cost Waste)** | `[0-3]` | `[e.g. GPU transcoding]` |
| **Disintegrator: Hard Fault / Security / Team Deploy Contention** | `[0-3]` | `[e.g. untrusted parser or >30 devs]` |

## 3. Verdict (Pick Exactly One)

- [ ] **KEEP INTENTIONALLY COUPLED (High Cohesion):** Place close together with direct typed calls (avoid Toxic Decoupling!).
- [ ] **SOFTEN CONTRACT IN-MONOLITH (Partial/Full Source Boundary):** Keep in same process behind narrow named facade/Port.
- [ ] **EXTRACT BOUNDED SERVICE / MERGE SERVICE DOWN:** Record `boundary-inflection-adr.md`.

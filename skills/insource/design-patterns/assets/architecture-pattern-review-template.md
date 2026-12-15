# Architecture & Design Pattern Decision Record (ADR / Review)

## 1. Context, Pain & Axis of Change
- **System / Component:** `<Name>`
- **Target Language(s) & Runtime:** `<e.g., Python 3.12 / TypeScript / Rust / Go / Swift / C#>`
- **Concrete Problem ("What breaks without a pattern?"):** `<Describe exact coupling, failure mode, scaling cliff, or race condition>`
- **Axis That Must Vary Independently:** `<e.g., Payment vendors / Lifecycle states / Message routing / Read vs Write scaling>`
- **Non-Goals & Constraints:** `<Latency SLA, memory limits, team size, reversibility>`

---

## 2. Candidate Patterns & Variant Trade-Off Matrix

| Candidate Pattern & Exact Variant | Complexity | Runtime / Memory Cost | Failure-Mode Risk | Fit? |
| :--- | :---: | :---: | :--- | :---: |
| **Option A (Simplest / Native Feature):** `<e.g., Closure / Sum Type / Single-DB CQRS>` | Low | Negligible | `<...>` | `<Yes/No>` |
| **Option B (Recommended Pattern + Variant):** `<e.g., Type-Safe Composite / Outbox+Inbox / MVI>` | Low–Med | `<...>` | `<...>` | **Recommended** |
| **Option C (Heavier Variant Rejected):** `<e.g., Full Event Sourcing / VIPER / Abstract Factory>` | High | `<...>` | `<...>` | Rejected |

---

## 3. Ownership Hierarchy, State Machine & Concrete Blueprint

### Ownership & Control Hierarchy
```text
<Single source of truth owner -> Manager/Coordinator -> Bounded Resources / Adapters>
```

### Before (Current Smell) -> After (Target Design)
```text
// Concise idiomatic Before / After tailored to the target language
```

---

## 4. Adversarial Challenge & Consequences
- **What Becomes Easy:** `<...>`
- **What Becomes Harder:** `<...>`
- **Disagreements / Edge Cases Considered:** `<e.g., What fails under rapid concurrent change, partial network outage, or 10x scale?>`
- **Evolution / Exit Criteria:** `<When should we simplify this back down, or graduate to a heavier variant?>`

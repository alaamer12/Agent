# ADR-XXXX: Boundary Decoupling Transition - [Component / Service Name]

- **Status:** Proposed | Accepted
- **Date:** YYYY-MM-DD
- **Direction:** Escalate Up (`None -> Partial -> Full -> Service`) | Slide Down (`Service -> Modular Monolith`)

## 1. Inflection Point Evidence (Ch. 25 & Khononov Balance)

Why is the cost of this transition NOW lower than staying on the current decoupling mode?
- Measured Integrators vs. Disintegrators evidence: `[data]`

## 2. Boundary Mode Selected (Ch. 16, 18, 24)

- **From:** `[e.g. Partial Strategy / Network Service]`
- **To:** `[e.g. Source-Level Full Boundary / Bounded Monorepo Service / Modular Monolith Component]`

## 3. Data Ownership, Connascence & Resilience (Ch. 27)

- Private tables owned exclusively: `[list]`
- Wire contract / Integration Event (if Service): `[OpenAPI / Protobuf / Outbox]`
- Zero shared DB tables, zero Event Pinball chains, explicit timeouts confirmed: `[Yes]`

## 4. AI Agent Velocity & Reversibility (Ch. 16)

- Single-command local test/compose verified: `[command]`
- Slide-back-down plan if operational demand shrinks: `[how Main swaps back]`

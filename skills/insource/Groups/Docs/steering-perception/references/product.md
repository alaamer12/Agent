# product

> Defines `product/`: high-level overview of what the product is, for whom, and why. Lives exclusively in `steering-perception/`; see [`index.md`](index.md).

**Scope rule.** Default to `<area>/product/`; use `shared/product/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and write only their local delta.

**Holds.** The product-level overview:
- **Purpose:** Why the product exists and the problem it solves.
- **Target Audience:** High-level user segments, each described in one concise sentence.
- **Key Features (High Level):** Core pillars of the offering in broad strokes.
- **Business Objectives:** Measurable product and growth goals.

Keep the overview concise enough to read in two minutes.

**Does not hold.**
- Detailed concept, entity, or state definitions ([`domain.md`](domain.md)).
- Specific system calculations or execution behaviors ([`capabilities.md`](capabilities.md)).
- Business rules, constraints, or authority limits ([`policy.md`](policy.md)).
- Technical stack, folder topology, or code architecture (belongs outside perception in `steering-tech/` or `steering-topology/`).
- Deep single-feature walkthroughs (belongs in feature docs outside perception).

**The test.** Does it answer *"what is this product, for whom, and why?"* across the offering? If a sentence defines an entity, audience tier fields, or lifecycle states, move it to `domain.md`.

**One-Sentence Audience Rule.** Describe each audience segment in one sentence and link to `domain/` for conceptual depth:
> *"Audience: individual learners across three experience tracks, guardians managing youth accounts, and institutions sponsoring leagues; see `domain/user-tiers.md`."*

**Example (`<area>/product/overview.md`).**
"The platform is an interactive financial education simulator that teaches personal investing through risk-free virtual portfolios benchmarked against real-world fund prices. It aims to demystify mutual funds and build long-term financial literacy across all demographics."

# Two-Axis Architecture Worksheet (Ch. 15 & Ch. 33 Video Sales Blueprint) - [Product / Feature Name]

Complete before scaffolding a new product or major multi-actor capability.

## 1. Decisions Intentionally Deferred ("Keep Options Open" - Ch. 15)

- Deferred Storage Engine / ORM: `[e.g. start with InMemory Fake + SQLite/Postgres adapter; Core stays agnostic]`
- Deferred Delivery Surfaces: `[e.g. Web + CLI + MCP via thin Humble Delivery Shells]`
- Deferred Distribution Mode: `[Modular Monolith first; zero premature microservices]`

## 2. Vertical Axis: Independent Actors & Use Cases (SRP / CCP)

| Actor (Source of Change) | Primary Use Cases | Shared Abstract Use Cases (Only If Truly Identical Policy) |
| :--- | :--- | :--- |
| **Actor 1:** `[e.g. Viewer]` | `[StreamVideo, ViewCatalogAsViewer]` | `[ViewCatalog (optional)]` |
| **Actor 2:** `[e.g. Purchaser]` | `[PurchaseLicense, ViewCatalogAsPurchaser]` | `[ViewCatalog (optional)]` |
| **Actor 3:** `[e.g. Author]` | `[UploadVideo, EditMetadata]` | `[]` |
| **Actor 4:** `[e.g. Admin]` | `[SetLicensePrice, RemoveSeries]` | `[]` |

## 3. Horizontal Axis: Policy Protection Hierarchy (OCP / DIP / Dependency Rule)

- **Most Protected (Circle 1 Immutable Core - Parsed Value Objects & Sum Types):** `[Entities & Value Objects]`
- **Use Case Policy (Circle 2 Interactors + Narrow Role Ports <=7 methods):** `[Interactors & Outbound Ports]`
- **Outer Delivery & Adapters (Circle 3):** `[Controllers -> Interactors; Views -> Presenters -> Interactors; Anti-Corruption Vendor Adapters]`
- **Composition Root (Circle 4 `Main`):** `[Pure DI wiring]`

## 4. Mutability, CQS & Elastic Deployment Packaging (Ch. 6, 15, 16, 33)

- Immutable Core target: `[>= 85%]` | Queries 100% side-effect free (CQS): `[Yes]`
- Mutable Shell mechanism: `[ACID DB transaction | Optimistic CAS | CR-Only Event Store (only if audit/replay required)]`
- Day-1 Packaging: `[Single-action Modular Monolith deployable]` | Future Inflection Split Candidate: `[e.g. GPU Transcoder]`

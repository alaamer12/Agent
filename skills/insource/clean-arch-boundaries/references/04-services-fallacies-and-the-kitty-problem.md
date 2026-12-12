# 04 - Services: Great and Small (Ch. 27) - The Two Fallacies & The Kitty Problem

## 1. Services Are NOT an Architecture

> **Services that simply separate application behaviors are little more than expensive function calls. Architecture is defined by boundaries separating high-level policy from low-level detail under the Dependency Rule.**

- **The Decoupling Fallacy:** Separate processes only isolate memory variables; services remain tightly coupled via **shared databases** and **shared data schemas** (Connascence of Identity & Value).
- **The Independent Deployability Fallacy:** Whenever services share data or cross-cutting workflows, they collapse into synchronized release trains (**Distributed Monolith**).

## 2. The Kitty Problem & Component-Based Services

In Uncle Bob's taxi aggregator (`TaxiUI -> TaxiFinder -> TaxiSelector -> TaxiDispatcher`), adding **Kitten Delivery** with allergy rules forces editing and redeploying **all 4 services in lockstep**.

**Uncle Bob's Cure:** Architectural boundaries do NOT fall *between* services; they run **through** services! Design every non-trivial service internally with Clean Architecture / SOLID / OCP components so new cross-cutting features (`Rides`, `Kittens`) plug in without rewriting core service code (`no-service-without-internal-clean-boundaries`).

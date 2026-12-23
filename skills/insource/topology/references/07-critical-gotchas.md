# Critical Gotchas

Failure modes seen when applying the Topology protocol — check each before sealing the ADR.

- **Reference-vocabulary anchoring:** Copying `runtime/`, `platform/`, `collaboration/`, `capabilities/`, or `packages/sync/` from the case studies into a repo that does not have those exact tensions is a direct violation of Core Rule 2. Earn every folder name from this product's reality.
- **Silent assumption creep:** The moment you think "they probably also want a CLI" or "they probably need a live runtime tier," STOP and log it as `[UNVERIFIED]` in the Confirmation Brief.
- **Over-tiering simple products:** A 2-tier or 3-tier repo with crystal-clear boundaries beats a speculative 6-tier repo every single time.
- **Naming tiers after temporary mental scaffolding:** Never ship `system1/`, `system2/`, `v2/`, `new-arch/`, or `frontend-core/`. Tier names must tell a newcomer what kind of product lives in the repo.
- **Declaring tiers "independent" without checking cross-tier mutations:** Independence without an explicit contract or sync channel breaks the first time one tier must react to a state change in another.
- **Drawing an unenforced diagram:** A beautiful ASCII tree without a dependency matrix and CI/`AGENTS.md` boundary rules rots within weeks. Always ship the enforcement rules with the tree.

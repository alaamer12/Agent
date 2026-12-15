# Architectural Spike Brief - [Candidate Detail / Library / Language]

- **Spike Folder (Strictly Throwaway):** `spikes/YYYY-MM-DD-<topic>/`
- **Time-Box:** `[e.g. 2 hours max]`
- **Disposal Rule:** Code in `spikes/` MUST NEVER be imported by `src/` (`no-spike-code-imported-by-production`). Delete once findings are recorded.

## 1. The Exact Question Being Falsified

Example: *"Can PocketBase handle 300 concurrent writes with optimistic locking behind our `OrderRepository` seam, and does the `pocketbase` npm package actually expose the batch API we expect?"*

## 2. Supply-Chain & Registry Verification (Anti-Slopsquatting)

- [ ] Official package name verified on npm / PyPI / crates.io / pkg.go.dev: `[exact-package@version]`
- [ ] Publish age, download history, and official source repo confirmed (not an LLM hallucination).

## 3. Physics & AI-Competence Measurements

- **Target Seam:** `[e.g. OrderRepository Port / Parser HAL]`
- **Constraint Tier Tested:** Tier A (Universal) | Tier B (Strict systems - e.g. NASA/TigerStyle-style rules + ASan/UBSan; exact rules per project contract)
- **Measured Results:**
  - Latency / Throughput: `[measured]`
  - Peak Memory / Sanitizers (`ASan`/`UBSan`/OOM test): `[measured]`
  - AI Agent Failure Modes Observed in This Stack: `[e.g. hallucinated SDK method X; required explicit MAX_DEPTH cap]`

## 4. Go / No-Go Verdict & Clean Seam Plan

- **Verdict:** Adopt behind Seam | Reject & try alternative `[Y]`
- **Cleanup Confirmed:** `spikes/YYYY-MM-DD-<topic>/` deleted before production implementation.

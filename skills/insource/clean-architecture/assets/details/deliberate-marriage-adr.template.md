# ADR-XXXX: Deliberate Framework Marriage - [Framework / Platform Name]

- **Status:** Proposed | Accepted
- **Date:** YYYY-MM-DD
- **Decision Type:** One-Way Door (Ch. 32 "I Now Pronounce You...")

## 1. Context & Why Dating Behind a Seam Is Insufficient

Explain clearly why keeping `[Framework]` strictly behind a 1-2 file outer adapter or Proxy is impractical for this scope.

## 2. Explicit Scope Fence (Blast Radius Limit)

- **Allowed Paths (Married Zone):** e.g. `apps/web/ui/**` ONLY.
- **Strictly Forbidden Paths (Must Stay Pure):** `src/**/domain/**`, `src/**/application/**`.

## 3. Asymmetric Marriage Risks Accepted & Exit Path

1. Breaking major upgrades or vendor deprecation: `[mitigation]`
2. Ecosystem or license pivot: `[mitigation]`
3. Estimated divorce / strangler exit cost: `[days/weeks]`

## 4. Enforcement Entry in `details-contract.json`

Add `{ "vendor": "<name>", "adr": "docs/adr/XXXX-...", "allowed_paths": ["..."] }` to `deliberate_marriages`.

# Verification Rules — parametric-face-svg

1. **Parameter Bounds:** Every continuous slider lies within `[min, max]`, discrete tokens exist in `schema.json`.
2. **Anatomical Invariants:** Eye temple margin >= 14u, brow-eye gap >= 6u, nose-mouth gap >= 7u,
   mouth-chin gap >= 12u, neck-head overlap >= 12u.
3. **Hypercube Extremes & Morphs:** Verifies `all-0.0`, `all-1.0`, edge seeds, and 5-step interpolation.

# Motion Physics, Seamless Loop Math & Craft Invariants

## 1. The Seamless Loop Invariant
A loader runs indefinitely. Any discontinuity at `t = T` creates an irritating visual stutter.
Every animated property $f(t)$ over period $T$ must satisfy:
- **Position continuity:** $f(0) = f(T)$ (modulo symmetry, e.g., rotating a square by $90^\circ$ or a 6-blade iris by $60^\circ$).
- **Velocity / easing continuity:** Use symmetric curves (`cubic-bezier(0.65, 0, 0.35, 1)` or `ease-in-out`) for reciprocating motion, and exact `linear` timing for continuous circular/wave-scroll transport.
- **Harmonic multi-layer ratios:** When two sub-animations share a loader, keep their periods in simple rational ratios ($1:1$, $2:1$, $3:2$) so the composite state stays rhythmic.

## 2. Negative Phase Staggering (`animation-delay < 0`)
For multi-element waves (hex hive, 3x3 lattice, sonar ripples, origami fold), ALWAYS use **negative**
`animation-delay` values (`-k * T / N`). Positive delays leave elements frozen on initial load;
negative delays start the loader already mid-flow at frame 0.

## 3. Native First-Paint Composition (`t = 0` Rule)
Never place 3 cubes or 3 blocks at `(0, 0)` and rely on `0% { transform: translate(...) }` to separate
them. Static previewers, SSR snapshots, and `prefers-reduced-motion` render the native SVG geometry
before keyframes run. Author each element at its real resting coordinates and animate relative deltas.

## 4. Dual-Surface Legibility
Never rely on `#0F172A` pure-dark ink alone (vanishes on dark UI) or `#F8FAFC` pure-white alone
(vanishes on light UI). Use saturated mid-luminance hues, brushed mid-slate metallics (`#475569` /
`#64748B`), or an explicit dark lens backdrop when an element needs deep space contrast.

## 5. Accessibility & Safety
- Emit `role="status"` and a descriptive `<title>` on every root `<svg>`.
- Include `@media (prefers-reduced-motion: reduce)` to calm animation speed gracefully.
- Emit zero `<script>` tags so the SVG runs safely inside `<img src="...">` and strict CSP headers.
- Keep each loader `<= 12 KB` on `viewBox="0 0 120 120"`.

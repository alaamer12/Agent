# Permanent SVG Animation Engineering Standards

Every new or modified animated SVG in the `loaders` skill MUST comply with these standards.
No loader may be marked `verified` until it passes both `scripts/verify_loaders.py` and
`scripts/audit_motion.py` and completes the Visual Validation Checklist below.

---

## Mandatory 6-Step Workflow (Before Creating or Modifying Any SVG)

1. **Read** this standards document and `references/00-motion-physics-and-looping.md`.
2. **Understand** the intended visual metaphor, physical law, and target surfaces (light + dark).
3. **Design** the complete animation cycle on paper/math first (positions, velocities, symmetry, harmonic ratios, bounds).
4. **Verify** loop continuity analytically ($C^0$, $C^1$, and $C^2$ where applicable) before coding.
5. **Implement** clean, lightweight, GPU-friendly, zero-JS SVG with explicit `transform-box` and true reduced-motion support.
6. **Validate** the rendered output (multi-frame filmstrips + real-browser 60fps playback across multiple cycles).

---

## 1. Seamless Looping Requirements

* **Never assume `0% == 100%` guarantees a seamless loop.** Visual identity at the seam must hold across ALL properties simultaneously:
  * **Geometry & fills:** If exploiting rotational symmetry (e.g., `0deg -> 90deg` on a square), every fill gradient, inner highlight, and stroke MUST share that exact symmetry (use centered radial gradients and symmetric inner elements, never off-center corner highlights or rotating linear gradients).
  * **Phase & stagger symmetry:** If a group rotates by $90^\circ$ per cycle, its children's `animation-delay` pattern MUST be $90^\circ$-rotationally invariant (e.g., radial wave from center, never an asymmetric top-left-to-bottom-right diagonal).
  * **Painter's z-order:** Overlapping elements (such as shutter/iris blades) break symmetry under partial rotation (`< 360deg`) because the top-most overlapping edge jumps at wrap-around. Use full `360deg` cycles or reciprocating motion (`0deg -> +θ -> 0deg`).
  * **Mirror-flip symmetry:** Flipping mechanisms (e.g., hourglasses rotating `180deg`) must have mathematically identical mirror geometry around the pivot point (`error <= 0.01px`) so the swapped state matches `t = 0` pixel-for-pixel.
* **Symmetric dwell/detent budgets:** If a stepped motion holds at stops, split the wrap-around hold evenly across `0%` and `100%` (e.g., `0%..8%` + `92%..100%` = `16%` total, matching `42%..58%` = `16%` at mid-cycle) to prevent an elongated pause at the seam.

## 2. Motion Continuity Principles

| Continuity Level | Mathematical Definition | When Required |
| :--- | :--- | :--- |
| **$C^0$ (Position)** | $f(0) = f(T)$ (modulo exact visual symmetry) | **Mandatory for 100% of loaders.** Zero snapping or teleporting. |
| **$C^1$ (Velocity)** | $f'(0^+) = f'(T^-)$ | **Mandatory for continuous rotations, waves, orbits, and harmonic oscillations.** For elastic impacts (pendulum strikes, floor bounces), match incoming and outgoing speed magnitudes symmetrically. |
| **$C^2$ (Acceleration)** | $f''(0^+) = f''(T^-)$ | **Required for constant-speed orbital/ribbon/wave transport** (`linear`) and smooth harmonic sine/cosine waves. |

* **Decouple out-of-phase channels:** Never animate two properties that are $90^\circ$ out of phase (such as horizontal $\cos(	heta)$ translation and depth $\sin(	heta)$ scale/opacity in a 3D helix) inside the same keyframe block with a single easing curve. Place them on nested elements so each channel uses its own exact derivative-matched timing curve.

## 3. Easing Selection Guidelines

* **Constant-speed transport (`linear`):** Use strictly for continuous 360° rotations, constant-velocity wave scrolling (`translateX` by exact wavelength), radar sweeps, and `pathLength` comet traces. Never apply `ease-in-out` to continuous rotation.
* **Reciprocating / symmetric glide (`cubic-bezier(0.65, 0, 0.35, 1)`):** Default for breathing, folding, sliding-tile detents, and aperture opening/closing.
* **Harmonic sine/cosine motion:** Use exact quarter-wave cubic-beziers:
  * Extremum $	o$ zero-crossing: `cubic-bezier(0.36, 0, 0.66, 0.56)`
  * Zero-crossing $	o$ extremum: `cubic-bezier(0.34, 0.44, 0.64, 1)`
* **Pendulum / gravity arcs:** Launch ease-out `cubic-bezier(0.33, 0.66, 0.66, 1)` paired with mirrored fall ease-in `cubic-bezier(0.34, 0, 0.67, 0.34)` for exact $C^1$ momentum transfer.
* **Ballistic bounce / squash-and-stretch:** Use per-keyframe `animation-timing-function` (decelerating ascent, accelerating descent) — never apply a single S-curve across an entire multi-stop jump.
* **Avoid cheap motion:** Never add gratuitous wobbling, jittering, or excessive bounce unless physically justified by the concept.

## 4. Duration & Timing Guidelines

* **Perceived cadence:** Target `1.1s–3.6s` per primary visual beat (fast enough to convey active work, calm enough to avoid anxiety).
* **Harmonic multi-layer ratios:** Whenever a loader combines multiple periods, choose simple rational ratios (`1:1`, `2:1`, `3:1`, `2:3`, `2:3:4`) so layers reinforce each other rhythmically instead of drifting incoherently.
* **Negative phase staggering:** Always stagger multi-element waves with negative `animation-delay` (`-k * T / N`) so the wave is already in motion on frame 0.
* **Zero-seam ring staggers:** On an $N$-element closed ring, space delays strictly by `T / N` around the ring (never mix center and perimeter into the same ring divisor).

## 5. Transform-Origin & `transform-box` Conventions

* Always declare `transform-box: view-box` alongside absolute pixel `transform-origin: Xpx Ypx` values so Chromium, Safari, and Firefox compute identical pivot points.
* Never rely on `0%` CSS transforms to separate elements that were authored stacked at `(0, 0)`. Author every shape at its real resting coordinates at `t = 0` and animate relative deltas.
* Never attach two conflicting `animation` rules or transform systems to the same SVG element; separate independent transforms onto clean nested `<g>` wrappers.
* Verify analytically that every animated vertex/stroke stays strictly inside `viewBox="0 0 120 120"` across the entire cycle (zero edge clipping).

## 6. SVG Animation Implementation Rules

* **Zero JavaScript:** No `<script>` tags or event handlers inside `.svg` files (safe inside `<img src="...">` and strict CSP).
* **GPU-composited properties first:** Prefer CSS `transform` and `opacity` over layout/geometry SMIL mutations (`cx`, `r`, `x1`, `x2`).
* **Reserve SMIL strictly for capabilities CSS cannot express portably** inside `<img>` (e.g., `<animate attributeName="d">` path morphing and `<animateMotion>` elliptical paths), and ALWAYS pair SMIL with an explicit `.rm-static` reduced-motion swap layer.
* **Lightweight budget:** `<= 12 KB` per standalone SVG (target `1.2–4.0 KB`).
* **Dual-surface legibility:** Every loader must maintain crisp contrast on both Light (`#F1F5F9`) and Dark (`#0F172A`) UI backgrounds.

## 7. Accessibility Requirements

* Root `<svg>` MUST declare `role="status"`, `aria-label="..."`, and a matching `<title>` child.
* **`@media (prefers-reduced-motion: reduce)` MUST NEVER globally override `animation-timing-function` or force all durations to one constant** (doing so corrupts linear loops and multi-speed harmonic ratios, and leaves SMIL animations running at full speed!).
* Required reduced-motion pattern:
  * **CSS-only loaders:** Stop all kinetic transforms (`svg * { animation: none !important; transform: none !important; }`) and apply a single gentle, non-vestibular opacity pulse on root `svg` (`rmBreathe 3.2s ease-in-out infinite`).
  * **SMIL-assisted loaders:** Hide `.anim-layer { display: none !important; }` and display `.rm-static { display: inline !important; animation: rmBreathe 3.2s ease-in-out infinite; }`.

## 8. Visual Validation Checklist

Before marking any loader `verified`:
- [ ] Inspect initial state (`t = 0%`): balanced composition, zero stacked elements, crisp on light & dark surfaces.
- [ ] Inspect quarter and mid-cycle states (`t = 25%`, `50%`, `75%`): smooth arcs, zero collisions, zero viewBox clipping.
- [ ] Inspect pre-wrap and final states (`t = 95%`, `100%`): `100%` matches `0%` seamlessly with smooth approach from `95%`.
- [ ] Run `python scripts/verify_loaders.py --sheet` (`0` errors) and `python scripts/audit_motion.py --filmstrips examples/` (`0` issues).
- [ ] Observe multiple consecutive cycles at 60fps in a live browser (`examples/showcase.html`) in both Light/Dark modes and with OS `prefers-reduced-motion: reduce` enabled.
- [ ] If browser playback was unavailable in an automated environment, explicitly report that live 60fps browser playback is still required — never claim browser-verified perfection without actually observing rendered playback.

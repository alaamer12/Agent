---
name: loaders
version: 3.0.0
state: stable
last_updated_at: 2026/12/20
author: Amr
specialized: none
description: 'Designs, generates, verifies, and catalogs modern, visually distinctive, seamless infinite-looping SVG loading animations. Moves decisively past outdated spinners (such as classic Windows 7 activity wheels) by selecting motion concepts across four axes: motion physics (3D kinetic, fluid/metaball, pendulum/elastic, orbital, morphing, optical/mechanical, wave/telemetry), loop mathematics (exact periodic symmetry, harmonic ratios, normalized pathLength tracing), dual-surface contrast (light + dark legibility), and accessibility (zero-JS standalone SVG, role="status", prefers-reduced-motion). Ships 20 verified standalone SVG loaders, an interactive live showcase, a queryable catalog (data.csv + catalog.py), and an automated verifier + selftest.'
when_to_use: The user asks for a modern loading indicator, spinner replacement, infinite looping SVG loader, motion concept, custom brand loader, or a library/showcase of animated loaders.
argument-hint: "[brand/vibe + surface (light/dark/both) + size (24px..120px) + count or motion concept]"
---

# /loaders - crafting modern, seamless infinite-looping SVG loaders

A loading indicator is the one element a user stares at when an application makes them wait.
Reaching for a generic segmented wheel wastes that moment. Good loaders feel **purposefully
designed, physically grounded, mathematically seamless, and completely weightless** (standalone
zero-JS SVG under 12 KB that works inside `<img>`, `<object>`, or inline DOM).

**The four axes that shape a loader** (full reference in [`00`](references/00-motion-physics-and-looping.md)):
1. **Motion physics** — 3D kinetic / fluid metaball / Newtonian pendulum / elastic squash-stretch /
   Kepler orbital / spline morphing / mechanical aperture / harmonic wave / sliding grid.
2. **Loop mathematics** — exact start=end boundary continuity ($f(0)=f(T), f'(0)=f'(T)$),
   rational harmonic periods, normalized `pathLength` dash tracing, and symmetric phase staggers.
3. **Surface & first-paint craft** — dual-surface contrast (must read crisply on both `#0F172A`
   dark and `#F8FAFC` light surfaces) AND complete visual composition at frame `t=0` (so SSR,
   static previewers, and reduced-motion views never collapse into stacked elements).
4. **Budget & accessibility** — `viewBox="0 0 120 120"`, zero `<script>`, `<= 12 KB`,
   `role="status"`, `<title>`, and `@media (prefers-reduced-motion: reduce)`.

## Lifecycle (every loader build)

```
- [ ] 0 Rules    read references/02-animation-standards.md before touching any SVG
- [ ] 1 Brief    surface (light/dark/both), smallest size (24px+), brand feel, motion metaphor
- [ ] 2 Choose   query data.csv (catalog.py list/search); reuse a verified loader or invent a new one
- [ ] 3 Craft    author standalone SVG: native t=0 layout, seamless loop math, custom cubic-bezier easing
- [ ] 4 Verify   run verify_loaders.py --sheet & audit_motion.py --filmstrips; inspect filmstrips & browser playback
- [ ] 5 Deliver  standalone .svg file(s) + showcase.html + WRITE BACK into data.csv & log.csv
```

## Non-negotiables

- **Ban outdated defaults.** Never ship a classic Windows 7 segmented spinner or harsh linear CSS spin
  when a bespoke kinetic concept fits better.
- **Zero jump at loop seam.** Every animation MUST return to its exact initial state and velocity
  at `100%` (`infinite` or `repeatCount="indefinite"`).
- **First-paint integrity.** Never rely on `t=0%` CSS transforms to separate stacked shapes; author
  elements at their real resting positions and animate relative deltas.
- **Dual-surface verification.** Every loader must pass visual inspection on BOTH light and dark
  surfaces before being marked `verified`.
- **Zero JavaScript inside `.svg` files.** Pure CSS `@keyframes` and/or SMIL so loaders work
  safely inside `<img src="loader.svg">` and strict CSP environments.

## Built-in verified library (20 standalone SVG loaders)

All 20 loaders live in `loaders/` and can be previewed live in [`examples/showcase.html`](examples/showcase.html):

| # | File | Motion Concept | Loop | Technique |
| :-: | :--- | :--- | :-: | :--- |
| 01 | `01-isometric-cube-shuffle.svg` | 3 isometric cubes in exact 3-fold symmetric triad arcs + 3-beat shadow | 2.7s | CSS keyframes |
| 02 | `02-metaball-liquid-orbit.svg` | Volume-preserving radial gooey fusion + 3:1 core pulse | 3.0s | CSS + SVG filter |
| 03 | `03-kinetic-cradle-arcs.svg` | C1-matched Newtonian pendulum arcs + tangential balls & center recoil | 1.6s | CSS keyframes |
| 04 | `04-mobius-infinity-trace.svg` | Primary comet + embedded specular head + counter-phase echo | 2.0s | CSS `pathLength` |
| 05 | `05-origami-prism-fold.svg` | Quadrature inward origami fold + 90° symmetric central diamond | 2.4s | CSS keyframes |
| 06 | `06-kepler-elliptical-orrery.svg` | 3 elliptical orbits in 2:3:4 harmonic resonance + reduced-motion swap | 2.4s | SMIL + CSS |
| 07 | `07-elastic-square-tumble.svg` | 4-fold pixel-symmetric 90° ballistic tumble + synced shadow | 1.1s | CSS keyframes |
| 08 | `08-bauhaus-balance-clockwork.svg` | Swiss Bauhaus counter-phased escapement | 2.4s | CSS keyframes |
| 09 | `09-quantum-wave-strings.svg` | 3 periodic harmonic waves inside optical lens | 1.8s | CSS keyframes |
| 10 | `10-morphing-geometric-soul.svg` | Spline morph: Star → Circle → Squircle → Clover | 3.2s | SMIL morph + CSS |
| 11 | `11-magnetic-dot-lattice.svg` | 90°-invariant radial ripple + symmetric 0/45/90° magnetic detents | 3.0s | CSS keyframes |
| 12 | `12-architectural-hourglass-flip.svg` | 0.0px-exact 180° symmetric chambers + falling grain stream + flip | 2.6s | CSS keyframes |
| 13 | `13-sonar-pulse-radar.svg` | Zero-pop-in sonar ripples + sweep + phosphor-synced target blip | 2.4s | CSS keyframes |
| 14 | `14-double-helix-strand.svg` | GPU-composited CSS decoupled X-cos / Z-sin harmonic DNA double helix | 2.0s | CSS keyframes |
| 15 | `15-camera-aperture-iris.svg` | Reciprocating 6-blade optical shutter (zero color/z-order pop) | 2.8s | CSS keyframes |
| 16 | `16-kinetic-conveyor-blocks.svg` | Collision-free 12-step sequential sliding-tile puzzle chain | 3.6s | CSS keyframes |
| 17 | `17-aurora-eclipse-corona.svg` | Eccentric 2:3 harmonic counter-rotating halos + breathing corona | 2.0s | CSS keyframes |
| 18 | `18-kinetic-origami-wings.svg` | 1:1 aerodynamically phase-coupled wingbeat & buoyant body lift | 1.4s | CSS keyframes |
| 19 | `19-tessellated-hex-hive.svg` | Uniform 6-fold spiral phase wave + harmonic amber core | 1.8s | CSS keyframes |
| 20 | `20-gimbal-gyroscope-3d.svg` | 3 independent 2:3:4 counter-rotating gimbal rings + pulsing core | 3.0s | CSS keyframes |
| 21 | `21-lissajous-phase-knot.svg` | Parametric 3:2 Lissajous knot with C2-linear primary, specular head, and counter-phase tracers | 2.4s | css-keyframes |
| 22 | `22-pendulum-wave-cascade.svg` | 7 progressive-length pendulums in exact C1 sinusoidal phase wave cascade | 2.0s | css-keyframes |
| 23 | `23-penrose-triangle-flow.svg` | Isometric impossible Penrose tribar with 3-fold C2-linear luminous perimeter pulses | 2.4s | css-keyframes |
| 24 | `24-bento-tile-breathe.svg` | 5-tile Swiss bento layout pulsing in uniform 5-beat harmonic cadence | 2.4s | css-keyframes |
| 25 | `25-magnetic-ferro-spikes.svg` | 8 radial ferrofluid spikes undulating in 45-degree phase-locked magnetic waves | 2.0s | css-keyframes |
| 26 | `26-binary-star-slingshot.svg` | Twin luminous binary stars in C2 linear orbital rotation with 2:1 tidal radial breathing | 2.4s | css-keyframes |
| 27 | `27-kinetic-ribbon-braid.svg` | 3 braided vertical silk sine waves scrolling at C2 linear velocity in 120-degree phase | 2.0s | css-keyframes |
| 28 | `28-domino-arc-wave.svg` | 8 radial architectural capsules tipping sequentially in a uniform 1.8s kinetic ripple | 1.8s | css-keyframes |
| 29 | `29-prism-light-refraction.svg` | Optical prism splitting a continuous beam into 3 phase-staggered C2 chromatic rays | 1.8s | css-keyframes |
| 30 | `30-twin-gear-escapement.svg` | Counter-meshed 8-tooth gears locked in symmetric 20% dwell escapement steps (45-deg pitch) | 2.4s | css-keyframes |
| 31 | `31-breathing-superellipse-stack.svg` | 4 rotating superellipse shockwaves emerging from opacity=0 with 2:1 core pulse | 2.4s | css-keyframes |
| 32 | `32-cyber-circuit-pulse.svg` | Quadrature C2-linear PCB signal traces firing outward into phase-synced corner nodes | 2.0s | css-keyframes |
| 33 | `33-liquid-droplet-ripple.svg` | Ballistic gravity droplet impact synchronized with twin expanding elliptical water ripples | 1.8s | css-keyframes |
| 34 | `34-floating-monolith-steps.svg` | 4 shaded isometric monolith slabs rising in exact quarter-wave harmonic cascade | 2.0s | css-keyframes |
| 35 | `35-kaleidoscope-shard-bloom.svg` | 6-fold faceted jewel bloom with reciprocating 30-deg twist and zero overlap pop | 2.6s | css-keyframes |
| 36 | `36-acoustic-equalizer-arc.svg` | 7 spectral equalizer bars breathing symmetrically from center baseline in C1 wave | 1.6s | css-keyframes |
| 37 | `37-torus-ring-weave.svg` | 6-meridian wireframe torus pulsing in uniform 6-fold circumferential wave | 2.4s | css-keyframes |
| 38 | `38-tactile-toggle-relay.svg` | 3 stacked UI toggle capsules sliding in crisp 3-beat phase-staggered relay motion | 2.1s | css-keyframes |
| 39 | `39-compass-needle-seek.svg` | C1 sinusoidal magnetic compass needle paired with slow 3:1 azimuth dial rotation | 2.4s | css-keyframes |
| 40 | `40-crystal-facet-orbit.svg` | Counter-rotating 2:3 satellite pairs orbiting a pulsing faceted octahedron crystal | 2.4s | css-keyframes |
| 41 | `41-vinyl-groove-spin.svg` | Constant-speed 2.4s C2 turntable rotation with iridescent light wedges and 2:1 center label pulse | 2.4s | css-keyframes |
| 42 | `42-elastic-pill-carousel.svg` | 3 capsules passing a 3-beat elastic squash-and-stretch baton with zero overlap | 2.1s | css-keyframes |
| 43 | `43-zen-pebble-stack.svg` | 3 balanced cairn stones levitating with progressive vertical amplitude and synced shadow | 2.6s | css-keyframes |
| 44 | `44-hypercube-projection.svg` | 4-fold symmetric counter-rotating tesseract frames inverting scale across 90-degree cycle | 2.8s | css-keyframes |
| 45 | `45-meteor-shower-arcs.svg` | 3 concentric pathLength=250 orbital arcs streaming in 1:1:2 counter-phased C2 motion | 2.0s | css-keyframes |
| 46 | `46-origami-pinwheel-glide.svg` | 4-sail shaded origami pinwheel in C2 constant rotation with 2:1 radial breath | 2.4s | css-keyframes |
| 47 | `47-braille-matrix-shimmer.svg` | 4x2 tactile dot matrix lit by a zero-seam 8-node perimeter wave envelope | 2.4s | css-keyframes |
| 48 | `48-horology-balance-wheel.svg` | Watchmaker balance wheel oscillating C1-sinusoidally (-54 to +54 deg) with breathing hairspring | 1.8s | css-keyframes |
| 49 | `49-vortex-spiral-draw.svg` | Twin Archimedean spiral ribbons combining 2:1 C2-linear spin with outward stroke flow | 1.8s | css-keyframes |
| 50 | `50-solar-sail-eclipse.svg` | 3-fold chromatic solar sails precessing continuously with phase-staggered breath and 2:1 sun pulse | 3.0s | css-keyframes |

## Resources

| File | Owns | Read when |
|---|---|---|
| [`references/00-motion-physics-and-looping.md`](references/00-motion-physics-and-looping.md) | Seamless loop math, cubic-bezier curves, phase staggering, dual-surface rules | Authoring or tuning any loader |
| [`references/01-catalog-discipline.md`](references/01-catalog-discipline.md) | Catalog schema, status rules, CLI queries | Adding or updating loaders in `data.csv` |
| [`references/02-animation-standards.md`](references/02-animation-standards.md) | **Permanent SVG animation quality standards** (C0/C1/C2 continuity, easing, origins, a11y, validation checklist) | **MANDATORY before creating or editing any SVG** |
| [`scripts/audit_motion.py`](scripts/audit_motion.py) | Analytical C0/C1/bounds/collision auditor + multi-frame PNG filmstrip generator | Every motion audit & refactor |
| [`scripts/generate_all.py`](scripts/generate_all.py) | Reproducible generator for all 20 SVGs + live `showcase.html` | Regenerating or extending the set |
| [`scripts/verify_loaders.py`](scripts/verify_loaders.py) | Contract verifier + light/dark PNG contact sheets | Every verification pass |
| [`scripts/selftest.py`](scripts/selftest.py) | Proves verifier passes clean SVGs & catches broken fixtures | After editing verifier or loaders |
| [`scripts/catalog.py`](scripts/catalog.py) | Query/add/stamp/export CLI for `data.csv` & `log.csv` | Discovering or registering loaders |
| [`assets/palettes.json`](assets/palettes.json) | Curated color palette presets (aurora-emerald, electric-indigo, …) for loader surfaces | Picking brand/surface colors for a new loader |
| [`examples/showcase.html`](examples/showcase.html) | Interactive 60fps browser showcase (light/dark, size slider, copy/download) | Live visual inspection |

# Algorithm & Verification Contract — lowpoly-faceted-svg

## Mechanism
Symmetric 3D half-mesh vertices with Z-depth mirrored with flipped winding; exact per-triangle cross-product normals shaded by Lambert diffuse + rim highlight + back-to-front Z sort

## Invariants & Bounds
Every triangle enforces area >= 5.0 (no degenerate slivers) and outward +Z normal orientation; Lambert + rim formula creates crisp 3D depth with zero gradients per facet.

## Parts / Variation Model
6 symmetric 3D mesh sculptures x 6 dramatic palettes x deterministic key light angle

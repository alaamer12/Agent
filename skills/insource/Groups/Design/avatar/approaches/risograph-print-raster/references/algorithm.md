# Algorithm & Verification Contract — risograph-print-raster

## Mechanism
3 separate grayscale ink plates screened at 15/45/75 deg halftone angles, shifted by deterministic 2-3px drum misregistration, and composited via true Multiply blending over textured cotton paper

## Invariants & Bounds
True multiplicative ink compositing (canvas *= 1 - cov*(1 - ink)) generates authentic physical third-color overprint zones wherever shifted plates intersect.

## Parts / Variation Model
6 3-plate motifs (sun-face, moon-cat, arch-portrait, botanical-eye, coffee-cup, geometric-bird) x 6 3-ink Riso palettes

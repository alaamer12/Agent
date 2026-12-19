# Geometric Grammars & Bit-Stream Contract

## Deterministic bit consumption
`BitStream` expands `SHA-256(f"{salt}|{seed}" + counter_be32)` into an unbounded sequence of 16-bit
unsigned integers (`u16`). Because the salt embeds both `style` and `palette_name`, every grammar gets
independent entropy while remaining 100% reproducible across Python versions, OSes, and runs.

## The five grammars (120x120 viewBox)
1. `beam` — Elevated rounded face slab with subtle bounded rotation/offset; eyes and smile live inside
   the same `<g>` transform with auto-picked `#111827` or `#FFFFFF` ink for guaranteed readability down to 24px.
2. `bauhaus` — Asymmetric modernist slab, disc, diagonal accent bar, and counter-anchor dot clipped to frame.
3. `marble-rings` — Offset concentric chromatic discs with a crisp quarter-arc highlight and core dot.
4. `pixel-mosaic` — Horizontally mirrored 4x4 geometric tile quilt (blocks, discs, triangles, inset tiles).
5. `sunset-band` — Luminance-ordered horizon bands with a high-contrast sun/moon disc and reflection bar.

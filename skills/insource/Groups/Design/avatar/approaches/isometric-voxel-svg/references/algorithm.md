# Algorithm & Verification Contract — isometric-voxel-svg

## Mechanism
3D voxel blueprint {(x,y,z): role} (<= 320 voxels) with per-column crown anchoring (guaranteed 6-connected), hidden-face culling, Painter's Algorithm sort (x+y, z, x), and 3-face shading (top 1.12x, left 0.90x, right 0.72x)

## Invariants & Bounds
Exact Painter's Algorithm key (x+y, z, x) eliminates occlusion bugs; per-column top_z anchoring guarantees 1 connected 3D component across all archetype x crown pairs.

## Parts / Variation Model
6 3D archetypes x 5 per-column anchored 3D crowns x 6 palettes; 6-connectivity verified

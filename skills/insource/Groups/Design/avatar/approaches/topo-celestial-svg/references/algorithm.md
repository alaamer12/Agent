# Algorithm & Verification Contract — topo-celestial-svg

## Mechanism
Mode `topo`: 34x34 smooth multi-peak Gaussian elevation field -> exact Marching Squares interpolated contour extraction + summit marker. Mode `celestial`: min-distance 28u star placement -> Prim's Minimum Spanning Tree (zero crossing lines) + 4-point star flares + astrolabe rings

## Invariants & Bounds
Prim's MST guarantees planar tree constellations with zero spaghetti crossings; Marching Squares on 34x34 grid bounds contour size < 32 KB.

## Parts / Variation Model
2 scientific cartography modes x 6 map/star-chart palettes

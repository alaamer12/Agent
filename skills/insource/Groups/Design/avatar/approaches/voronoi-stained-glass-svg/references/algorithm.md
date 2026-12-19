# Algorithm & Verification Contract — voronoi-stained-glass-svg

## Mechanism
N-fold symmetric polar seed sites (6/8/10/12-fold) + outer bounding ring -> SciPy Voronoi + 1-step Lloyd centroidal relaxation + exact Sutherland-Hodgman polygon clipping + bold lead came borders + radial glass sheen

## Invariants & Bounds
Outer mirror ring eliminates infinite Voronoi rays; Lloyd relaxation prevents sliver facets; dynamic clip radius (146u for squircle, 113u for circle/octagon) eliminates corner gaps.

## Parts / Variation Model
4 rotational symmetries x 3 architectural frames x 6 jewel/zellige palettes; bounded 7..40 cells

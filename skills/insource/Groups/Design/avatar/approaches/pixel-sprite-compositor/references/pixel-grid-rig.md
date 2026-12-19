# Pixel Grid Rig Specification (16x16)

Layers composite bottom-to-top: `backdrop -> hair_back -> torso -> neck -> head -> hair_front -> eyes -> mouth -> accessory`.
Tokens: `b/B` backdrop, `h/s/S` skin ramp, `k/K` hair ramp, `c/C` outfit ramp, `e/w` eyes, `m` mouth, `a/A` accessory.
`head` spans `y=3..10`, `torso` spans `y=12..15`, and `neck` spans `y=10..13` for >=1px overlap at both joins.

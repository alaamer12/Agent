# Parametric Anatomy & Shared Equation Set

All features compute from `cx=120`, `head_cy=108` on `viewBox="0 0 240 240"`:
- `head_rx = 42 + 7.5 * head_roundness`, `head_ry = 51 - 3.5 * head_roundness`
- `eye_dx = 15 + 6.5 * eye_spacing` (guarantees >= 14u temple margin across `[0..1]`)
- `mouth_y = nose_base_y + 12.5 + 2.5 * (1 - nose_length)` (guarantees >= 7u nose gap and >= 12u chin gap)
- Layer stack: `bg -> hair_back -> torso -> neck -> collar -> ears -> head -> hair_front -> features -> glasses`.

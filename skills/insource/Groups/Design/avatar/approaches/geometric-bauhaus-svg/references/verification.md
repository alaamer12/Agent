# Verification Rules — geometric-bauhaus-svg

Run `python scripts/verify.py --out verify --sheet` and `python scripts/selftest.py`.
- **Palette contrast:** Rejects palettes with max pairwise contrast < 3.0 or < 4 colors.
- **Determinism:** Generates every avatar twice and requires identical SHA-256 digests.
- **XML & Boundary:** Well-formed XML, `viewBox="0 0 120 120"`, active `<clipPath>`, zero `<text>`/`<script>`.
- **Edge seeds:** `""`, `"A"`, email, Arabic RTL `"محمد فتحي"`, CJK `"山田太郎"`, emoji `"🚀🔥"`, 200-char string.

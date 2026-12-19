# Verification Rules — typographic-badge-svg

1. **WCAG AA Contrast:** `contrast_ratio(ink, bg) >= 4.5` AND `contrast_ratio(ink, bg2) >= 4.5`.
2. **11-Case Multilingual Battery:** English, Arabic multi-word & single-char, CJK, accented, hyphenated, emoji, punctuation, empty, 120-char.
3. **Baked-Path Purity:** Zero `<text>` tags in baked Latin/Arabic/fallback SVGs; zero `<script>` tags.
4. **Multi-Size Legibility:** Side-by-side 24px / 48px / 96px / 128px contact sheet.

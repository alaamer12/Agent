# Multilingual Grapheme Extraction & HarfBuzz Baking

1. Normalize input with Unicode `NFC`; tokenize on whitespace and punctuation while preserving combining marks (`É`, `Ç`).
2. **Arabic (`U+0600..U+08FF`):** Single token -> first letter; multi-token -> `first + " " + last` so isolated forms stay distinct.
3. **CJK / Kana / Hangul:** Keep first 1-2 ideographs.
4. **Latin / Cyrillic / Greek:** First + last token initial (uppercased), or first 2 chars for single-word names.
5. **Emoji-only / punctuation-only / empty:** Emit deterministic geometric diamond crest fallback (never blank).
6. **HarfBuzz Baking:** Uses `libharfbuzz` + `fontTools` `SVGPathPen` to emit zero-font `<path>` outlines; falls back to escaped `<text>` if `.notdef`.

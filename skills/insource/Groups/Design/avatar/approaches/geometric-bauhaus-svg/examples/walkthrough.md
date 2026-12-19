# Worked Example — geometric-bauhaus-svg

```bash
python scripts/generate.py --seed "amrou@snduk.io" --style beam --palette editorial-forest --frame squircle -o amrou.svg
python scripts/generate.py --batch "Amr,Nour,محمد فتحي,山田太郎,dev@snduk.io" --gallery gallery.html
python scripts/verify.py --out verify --sheet
python scripts/selftest.py
```

- `verify.py`: `checked: 35 variants | result: PASS (0 error(s))`
- `selftest.py`: clean assets PASS; `low-contrast-palette.json`, `missing-colors.json`, `bad-viewbox.svg`, `script-leak.svg` all caught.
- Visual proof: `examples/sample-gallery-sheet.png`.

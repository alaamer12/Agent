# Worked Example — typographic-badge-svg

```bash
python scripts/badge.py --name "محمد فتحي" --frame squircle --pattern ring-seal -o ar.svg
python scripts/badge.py --batch "Mohamed Amrou,محمد فتحي,山田太郎,Élodie Çelik,Al-Mansoor,🔥," --gallery badges.html
python scripts/verify_badges.py --out verify --sheet
python scripts/selftest.py
```

- `verify_badges.py`: `checked: 11 badges | result: PASS (0 error(s))`
- `selftest.py`: clean suite PASS; `low-contrast.json`, `missing-keys.json`, `unbaked-text-leak.svg`, `bad-viewbox.svg` all caught.
- Visual proofs: `examples/sample-multilingual-sheet.png` and `examples/sample-sizes-sheet.png`.

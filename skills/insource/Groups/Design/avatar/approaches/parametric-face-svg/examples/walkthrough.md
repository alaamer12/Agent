# Worked Example — parametric-face-svg

```bash
python scripts/synthesize.py --preset founder -o founder.svg
python scripts/synthesize.py --interpolate architect artist --steps 5 --out-dir interp/
python scripts/synthesize.py --studio studio.html
python scripts/verify_parametric.py --out verify --sheet
python scripts/selftest.py
```

- `verify_parametric.py`: `checked: 18 configs | result: PASS (0 error(s))`
- `selftest.py`: clean suite PASS; `out-of-range.json`, `eyes-clipped.json`, `mouth-overflow.json`, `unknown-palette.json` all caught.
- Visual proofs: `examples/sample-presets-sheet.png` and `examples/sample-interpolation-sheet.png`.

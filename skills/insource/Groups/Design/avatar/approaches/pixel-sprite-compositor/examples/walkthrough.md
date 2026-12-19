# Worked Example — pixel-sprite-compositor

```bash
python scripts/compose.py assets/sprite-rig --list
python scripts/compose.py assets/sprite-rig --pick hair=spiky accessory=glasses --palette cobalt-mint --scale 16 -o avatar.png
python scripts/compose.py assets/sprite-rig --seed "amrou" --format gif --scale 16 -o blink.gif
python scripts/compose.py assets/sprite-rig --picker picker.html
python scripts/verify_sprites.py assets/sprite-rig --combos 8 --out verify
python scripts/selftest.py
```

- `verify_sprites.py`: `result: PASS (0 error(s))` — generated `sample-variants-sheet.png`, `sample-combos-sheet.png`, and `sample-blink.gif`.
- `selftest.py`: clean sprite-rig PASS; `eyes/leaky`, `hair/floating-pixel`, `head/bad-token`, `neck/gap` all caught.

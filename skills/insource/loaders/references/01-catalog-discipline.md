# Catalog Discipline — loaders skill

`data.csv` is the queryable registry of all verified SVG loaders; `log.csv` is the append-only ledger.

```bash
python scripts/catalog.py list --status verified
python scripts/catalog.py search "orbital"
python scripts/catalog.py stats
python scripts/catalog.py export --format md
python scripts/catalog.py          # runs self-test
```

Never delete a row — flip its status (`verified -> degraded -> dead`). Every new loader added to
`loaders/` must pass `verify_loaders.py` and be registered via `catalog.py add`.

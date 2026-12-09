# Examples by tier

| Folder | Tier | Shows |
|---|---|---|
| `lite/` | lite | A small project: only the one thing that needed a record (a closed feature), in the short dossier form. No registry, no owner. |
| `standard/` | standard | Three full dossiers: a hard-off (`billing.bulk-export`), a soft-gate (`search.new-ranking`) and a multi-platform soft-gate with a Platform matrix (`onboarding.new-flow`). Simple flags would just be registry rows. |
| `scale-funds/` | scale | The Funds module after an audit: enforced hierarchical names, parent/child, cleanup tickets, a typed code registry with a domain facade (`funds.flags.ts`), and the audit decisions table (`audit-funds-2026-11.md`). |

Validate any of them: `python scripts/ff_check.py --dir assets/examples/<folder> --root <any dir>`
(`--drift` is not meaningful here: the example paths don't exist in this repo.)

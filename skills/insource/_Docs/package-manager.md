# Package manager: bun/bunx only, never npm/npx

`manager.py lint` reports a **package-manager** violation when any text file
inside a skill folder still uses the `npm` or `npx` commands. This registry
standardizes on **bun** and **bunx**: `npm install` becomes `bun install`,
`npx vite` becomes `bunx vite`, and so on.

```bash
python manager.py lint                  # includes package-manager findings
python manager.py lint --strict         # exit 1 when any finding remains
MANAGER_LINT_PACKAGE_MANAGER=0 python manager.py lint   # disable for one run
```

## What is checked

- **Every text file** in the skill folder — `SKILL.md`, `references/`,
  `assets/`, scripts, JSON/YAML/config files — not just the entrypoint. The
  ban is on the command wherever it appears: docs, examples, code fences,
  shell snippets.
- Matching is on whole tokens (`\bnpm\b`, `\bnpx\b`, case-insensitive), so
  `pnpm`, `npmjs.com`, `npmmirror` and `npm_config_*`-style identifiers do
  not match. The word `npm`/`npx` anywhere else still does — including
  prose like "run npm install".
- Binary files, files over 512 KB, hidden folders and links are skipped.
- Scope matches the other content rules: registry skills plus `--into` and
  `--remote` roots; installed target folders are not re-scanned for content.

## The finding

One finding per offending file, listing up to eight `line(token)` locations:

```
references/setup.md uses npm/npx at line(s) 12(npm), 40(npx); use bun/bunx instead
```

## Fixing a finding

Replace the command: `npm i`/`npm install` → `bun install` (or `bun add` for a
single package), `npm run <script>` → `bun run <script>`, `npx <tool>` →
`bunx <tool>`. When a snippet must stay generic, write `bunx`/`bun` — or, if
the document genuinely teaches npm for an external audience, record the
exception:

```yaml
lint-accept:
  package-manager: "Example targets npm users outside this registry's stack."
```

Acceptance is per skill and appears under `lint --verbose` with its reason
([lint-accept.md](lint-accept.md)).

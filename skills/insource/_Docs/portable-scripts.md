# Portable scripts: no platform-locked script files

`manager.py lint` reports a **portable-scripts** violation when a skill folder
contains a platform-specific script file — POSIX shell (`.sh`, `.bash`,
`.zsh`, `.fish`) or Windows script host (`.ps1`, `.bat`, `.cmd`). A `.sh`
file only runs on Unix-likes; a `.ps1` only runs on Windows. Skills in this
registry must work everywhere, so scripts ship in a portable runtime instead.

```bash
python manager.py lint                  # includes portable-scripts findings
python manager.py lint --strict         # exit 1 when any finding remains
MANAGER_LINT_PORTABLE_SCRIPTS=0 python manager.py lint   # disable for one run
```

## What is checked

- **File names, not contents** — the check looks at each file's suffix inside
  the skill folder (registry skills plus `--into`/`--remote` roots). Hidden
  folders, links and non-text files are handled by the shared file walker.
- Inline shell *commands* inside documents (e.g. a ` ```bash ` example of
  `ls -la`) are fine — the rule targets shipped script **files** that an
  agent or user would execute. Mentioning `bash script.sh` in prose is not
  a violation; the `.sh` file itself is.
- This is the file-level counterpart of `package-manager`: commands in docs
  must use `bun`/`bunx`, and executable helpers must be portable.

## The finding

```
scripts/setup.sh is a platform-specific script (.sh); port it to a portable
script (Python or JavaScript via bun) or remove it
```

## Fixing a finding

Port the script to a runtime that exists on every supported OS:

- **Python** (`.py`) — best for file/system automation; invoke as
  `python script.py` (the same interpreter the manager itself uses).
- **JavaScript/TypeScript** (`.js`/`.ts`) — run through `bun`/`bunx`,
  consistent with the `package-manager` rule.

If the script genuinely cannot be ported (e.g. it wraps a Unix-only system
tool), the honest fix is to remove it from the skill or fold the steps into
the document as instructions — do not keep a file that half the audience
cannot run. A deliberate exception can be recorded:

```yaml
lint-accept:
  portable-scripts: "Requires a Unix host by design; documented in SKILL.md."
```

Acceptance is per skill and appears under `lint --verbose` with its reason
([lint-accept.md](lint-accept.md)).

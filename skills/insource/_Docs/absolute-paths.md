# Absolute paths: locations that only work on the machine that wrote them

`manager.py lint` reports a **machine-specific absolute path** as
`absolute-path`. A skill is read on many machines; a path rooted in one user's
home, temp folder, drive or mount resolves for exactly one of them. Write it
relative to the skill/project, or as a **smart path** - a variable that resolves
itself on the current machine, such as `%APPDATA%` or `$HOME`.

```bash
python manager.py lint                  # includes absolute-path findings
python manager.py lint --strict         # exit 1 when any finding remains
python manager.py lint --verbose        # accepted findings, with reasons
```

## What is flagged

| Form | Example | Resolving replacement |
|---|---|---|
| Windows drive | `C:\Users\me\data.json` | `%USERPROFILE%\data.json` |
| Windows drive, forward slash | `C:/Windows/Fonts/arial.ttf` | `%WINDIR%\Fonts\arial.ttf` |
| UNC share | `\\build-server\drop\app.zip` | a mounted relative path or a documented variable |
| POSIX home | `/home/me/project`, `/Users/me/project` | `$HOME/project`, `~/project` |
| POSIX temp | `/tmp/build`, `/private/tmp/build` | `${TMPDIR:-/tmp}/build`, `%TEMP%\build` |
| POSIX mount | `/mnt/data`, `/Volumes/work`, `/media/usb` | a documented variable or relative path |

The POSIX roots checked are `home`, `Users`, `root`, `tmp`, `mnt`, `media`,
`Volumes`, `private`, `scratch` and `Applications`. A conventional system path
(`/etc/hosts`, `/usr/bin/env`, `/dev/null`, a standard font directory) is the
same on every host and is left alone.

## What is not flagged

- **Relative and project paths** - `references/guide.md`, `./scripts/run.py`,
  `../shared/data.json`.
- **Smart paths** - `%APPDATA%\app\config.json`, `%USERPROFILE%\notes.md`,
  `%TEMP%\build`, `%WINDIR%\Fonts`, `$HOME/.config`, `${HOME}/notes`,
  `${TMPDIR:-/tmp}/work`, `~/.config`.
- **URLs** - `https://example.com/home/page` contains path-looking text, not a
  filesystem location.
- **Shebang lines** - a line whose first non-space characters are `#!` is
  ignored, so `#!/usr/bin/env python3` is not a finding.
- **Placeholders and bare roots** - a drive with no path (`C:\`), a root with no
  child (`/home`, `/tmp`), a template (`/home/<user>`), or a regex fragment
  (`/home/[A-Za-z]`, `/tmp/`) does not identify one machine and is skipped.
  Tokens containing regex metacharacters are also skipped, so a path-matching
  expression inside a script does not report itself.
- **Structural files** - hidden files and `agents/openai.yaml` are skipped, and
  files over 512 KiB are not read (the same cap the orphan scan uses).

Matching is case-sensitive for the POSIX root because those paths are
case-sensitive; Windows drive letters are accepted in either case. A token must
start at a boundary: text such as `locales/en/home.json` or `<docs>/media/...`
is a relative path chain, not `/home` or `/media`, and is not flagged.

## Ownership follows the skill type

Like `orphan-file`, the finding belongs to the direct parent, never the
grandparent:

| Composition | Owner of a document | Reported as |
|---|---|---|
| **Skill** | the skill directory | `skill` |
| **Battery-Skill** | the module containing it; the battery owns its own root documents | `battery/module` |
| **Meta-Skill** | the child `SKILL.md` that contains it; the parent owns its own root documents | `child` |

A parent that routes to `mode/` or `child/` does not become the owner of a path
written inside that module or child; the module or child reports it, with its
own `method.md` or `SKILL.md` as the table location.

## Where it runs

The rule runs on source trees only: the registry, `lint --into PATH` roots, and
`--remote` checkouts. Installed target folders and hard copies are deployment
artifacts; they may contain paths added by the host, so they are not judged.

## Fixing a finding

1. Make the path relative to the document or the skill:
   `references/guide.md`, not `/home/me/skills/demo/references/guide.md`.
2. Use a smart path for a location that genuinely lives outside the skill:

   | Need | Windows | POSIX |
   |---|---|---|
   | User profile | `%USERPROFILE%` | `$HOME` or `~` |
   | Roaming app data | `%APPDATA%` | `$XDG_CONFIG_HOME` or `~/.config` |
   | Temp workspace | `%TEMP%` | `${TMPDIR:-/tmp}` |
   | Windows system | `%WINDIR%` | - |

   In Python, `tempfile.gettempdir()` and `os.path.expanduser("~")` produce the
   same self-resolving values; in scripts, `os.environ`/`$VAR` does.

3. If the path is deliberately an anti-example (a skill that teaches rejecting
   machine paths) or a self-test fixture, record why:

   ```yaml
   lint-accept:
     absolute-path: "The examples show paths being rejected; they are not instructions."
   ```

   Acceptance is per skill and appears under `lint --verbose` with its reason,
   like every other rule ([lint-accept.md](lint-accept.md)).

## Examples

Before:

```text
Read C:\Users\me\project\notes.md and write the report to /tmp/report.md.
```

After:

```text
Read notes.md in the project and write the report to the system temp directory
(%TEMP%\report.md on Windows, ${TMPDIR:-/tmp}/report.md on POSIX).
```

A skill that documents a command-line example can keep the path generic by
using a path the reader replaces:

```bash
python scripts/og_image.py --logo logo.png --font fonts/arialbd.ttf --out og.png
```

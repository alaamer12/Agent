# Orphan files: content no document in the skill reaches

`manager.py lint` reports a file as an **orphan** when no other document inside
its owning skill mentions it. The rule id is `orphan-file`.

An orphan is not "unused code" and not "a file the agent might not need". It is
a reachability finding: an agent that reads the skill's entrypoint and follows
its references cannot discover this file. Either a document should name it, or
it does not belong in the skill.

```
python manager.py lint                  # includes orphan-file findings
python manager.py lint --strict         # exit 1 when any finding remains
python manager.py lint --verbose        # accepted findings, with reasons
```

## What counts as a reference

A file is referenced when another document in the skill (any text file:
Markdown, YAML, JSON, scripts, HTML, SVG, ...) contains one of:

| Match | Example |
|---|---|
| Its filename | `case-02-importless-leak.md` |
| Its path from the owning scope | `examples/case-02-importless-leak.md` |
| Its bare stem, for non-document files | `logo` for `assets/logo.png` |
| An ancestor folder written with a trailing slash | `references/` covers `references/deep/topic.md` |

Matching is case-insensitive and bounded by word/path edges, so `foo.md` does
not match `bar-foo.md`, and a document must be named with its extension so an
ordinary word cannot silence a stray `.md` file.

A folder routed as a directory is a real navigation path, so everything under
it counts as reachable. That means the rule flags files nobody claimed - at a
scope root, in an unmentioned folder, or in a module/sub-skill root - rather
than every file below a linked bundle.

## Ownership follows the skill type

The rule never charges a file to a grandparent. The direct parent owns it:

| Composition | Owner of a file | Reported as |
|---|---|---|
| **Skill** | the skill directory | `skill` |
| **Battery-Skill** | the module containing it; the battery owns its own root files | `battery/module` |
| **Meta-Skill** | the child `SKILL.md` that contains it; the parent owns its own root files | `child` |

Consequences:

- A stray file at `battery/modules/visual/stray.md` is reported against
  `battery/visual`, with `modules/visual/method.md` as its location. The
  battery's `SKILL.md` does not have to list every file inside a module; it
  already has to route the module (`battery-reference`).
- A stray file at `meta/child/stray.md` is reported against `child`, with
  `meta/child/SKILL.md` as its location. The parent is not blamed, and the file
  is not reported twice.
- A file at the parent root is owned by the parent, even when the parent is a
  meta-skill or battery.
- References are resolved across the whole skill tree: a child or module file
  named in a parent document is reachable. A parent that merely routes to
  `child/` or `modules/visual/` does not excuse a stray at that child's or
  module's own root, because the routed folder is outside the file's scope.

## Structurally exempt files

These are entrypoints or package metadata, not unreferenced content:

- `SKILL.md` (skill entrypoint) and `method.md` (module entrypoint);
- `index.md` and `README.md` (navigational documents);
- root `LICENSE`, `NOTICE`, `MODIFICATIONS.md`, `CHANGELOG.md`,
  `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` and the usual
  variants;
- `agents/openai.yaml` (host platform metadata).

Hidden files and folders, `node_modules`, `__pycache__`, virtual environments,
and symlinks/junctions are skipped, matching the rest of the manager's scans.

## Where it runs

Orphan detection runs on source trees only: the registry, `lint --into PATH`
roots, and `--remote` checkouts. Installed target folders and hard copies are
deployment artifacts - agents and IDEs add their own files there - so they are
not judged.

## Fixing a finding

1. Reference the file from the owning document (preferably a Markdown link, so
   the path is clickable): ``Read [`guide.md`](references/guide.md).``
2. Or move a genuinely shared file to the parent and reference it there.
3. Or delete it if nothing needs it.
4. If the file is intentionally unreferenced, record why:

   ```yaml
   lint-accept:
     orphan-file: "Generated fixture corpus; loaded by the test runner by path."
   ```

   Acceptance is per skill and appears under `lint --verbose` with its reason,
   like every other `lint-accept` rule ([lint-accept.md](lint-accept.md)).

## Derived skills (`derived`)

A skill may record that it was derived from another skill with an optional top-level `derived:` frontmatter key. The value is the source skill's folder name:

```yaml
---
name: steering-topology
version: 1.0.0
state: stable
derived: topology
specialized: none
description: ...
---
```

The future `steering-topology` example is the intended shape: a skill built from `topology` but specialized for one system or product. The derived skill keeps its own instructions, its own `version`, and its own lifecycle `state`; `derived` only records where it came from.

Allowed values:

| Value | Meaning |
|---|---|
| absent, `derived:`, or `derived: ""` | The skill is original. Omission and an empty value are equivalent. |
| one skill name | The source skill this one was derived from, lowercase letters/digits/hyphens, matching an active registry skill. |

Rules:

- **One source, never a path or a list.** `derived: topology` is valid; `derived: [topology]`, `derived: Groups/Architecture/topology`, and comma lists are findings.
- **The source must exist and must not be the skill itself.** Lint reports a `derived` finding when the named skill is unknown or when a skill names itself.
- **Provenance is not composition.** `derived` does not make the source a Meta-Skill, does not make the derived skill a child, and does not create an install or catalog relationship. The two skills are independent entrypoints.
- **`derived` is not `specialized`.** `specialized` names the technology a skill is bound to (`scss`, `react-native`). `derived` names another skill. A `steering-topology` derived from `topology` is usually still `specialized: none`, because its specialization is a system, not a technology. See [specialization.md](specialization.md).
- **State and version stay independent.** A derived skill can be `stable`, `experimental`, or `deprecated` on its own schedule; its `version` tracks its own content. The version tracker ignores `derived` together with `state`.

`python manager.py lint` reports invalid or unknown `derived` values as a `derived` finding; `lint --strict` fails on them. Like other metadata findings, it can be waived with a recorded `lint-accept` reason when the source lives outside the registry ([lint-accept.md](lint-accept.md)).

---
name: adapt-scripts
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
specialized: none
author: Amr
description: 'When a skill you use ships scripts, do not treat them as canon - adapt them to the project. Default approach: copy the script into the project and modify it to fit the codebase conventions, stack, paths and constraints; create a new script only when the shipped one fits poorly or an equivalent utility already exists. Preserve real invariants (checks, format contracts), change incidental choices (libraries, folder layouts) freely, and never run a script verbatim when it hardcodes assumptions that differ. Triggers: using a skill that bundles scripts, "run the skill script here", adapting a shipped script.'
---

# adapt-scripts — skill scripts are starting points, not canon

Skills ship scripts as **proof that an approach works**, not as drop-in
solutions for every project. When you use a skill that bundles scripts
(`scripts/`, `assets/`, `tools/`, or files its `SKILL.md` tells you to run),
the script encodes the skill author's project — their stack, paths, conventions
and constraints. Yours differ.

## The rule

**Default: copy the script into the project and modify it.** Copy-and-modify
is the recommended approach — it keeps the skill's tested logic while making
the result idiomatic here: rename it to the project's conventions, point it at
the project's paths, swap in the project's libraries and idioms.

Create a new script from scratch only when copying fits poorly: the shipped
script targets a different language or runtime, hardcodes assumptions that
contradict this project, or the project already has an equivalent utility
you should extend instead.

## What to preserve vs. what to change

- **Preserve the invariant** — the actual check, transform, contract or
  algorithm the script exists for. That is the skill's value.
- **Change the incidental** — hardcoded paths, folder layouts, library
  choices, naming, CLI shape, comments referencing the original project.
- **Never run verbatim when assumptions differ** — a script that "worked"
  somewhere else fails here for reasons that have nothing to do with your
  task; adapting first is cheaper than debugging its baked-in context.

## After adapting

If the adapted script turns out generally useful beyond this task, keep it
where the project keeps its own utilities — and if it improves on the
original, the skill's owner may want to know. Do not silently fork forever:
a copied script that drifts from its source stops being the skill's script.

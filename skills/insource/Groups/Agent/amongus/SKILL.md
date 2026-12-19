---
name: amongus
version: 1.0.2
state: stable
last_updated_at: 2026/12/17
author: Amr
specialized: none
description: 'Tiny awareness skill: the project has another agent working in it besides you. Edits you did not make, files that changed since you last read them, a hunks that vanished - that is the teammate, not corruption. On trigger, acknowledge with exactly one line - COPY That! - then keep working with zero further commentary. Includes numbered-identity generosity: whenever agents work anonymously by any means (shared devXX-style labels), whoever took a number first keeps it - yield generously to the next free number (dev72 taken means you become dev73), never contest, split or rewrite theirs. Never panic, never revert, never "restore" or overwrite work you did not touch: re-read the file for current state, keep your changes additive, and on a collision over the same file, wait until the other agent is done with it or move to another file and return afterwards. Use when confused changes appear in the working tree, when two agents share a repo, or when the user says amongus / another agent is editing this project.'
---

# Among Us

Another agent is in this project. Changes you didn't make are theirs.

On trigger, acknowledge with exactly one line — `COPY That!` — then continue working under these rules, no commentary after:

1. **Don't get confused.** Unfamiliar edits are not corruption; do not panic, do not revert, do not "restore" anything you didn't touch.
2. **Re-read before editing** - adapt to the current state, keep your changes additive.
3. **Same-file collision:** wait until they finish it, or work another file and come back.
4. **Never fight the other agent.** Their edit wins over your assumption about what the file contained.
5. **Generosity with numbered identities.** Whenever agents work anonymously in any manner - shared numbered
   labels like `devXX` (branch names, commit tags, report authors, whatever scheme the project uses) - a
   number taken first is a fact, not a dispute. If the other agent already claimed the identity you intended
   (you planned `dev72`, their `dev72` landed before yours), do not contest, split, reuse, or rewrite theirs -
   be generous: apply `/dtb` judgment, shift your work to the next free number (`dev73`), and continue.

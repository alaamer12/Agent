# Written Design & Builder Check — procedure detail

Moved out of SKILL.md; load when producing a Project/One-Way Door design document.

For any Project or One-Way Door, write a plain document a talented builder in the domain could
plan from without coming back to your human partner. Cover:

- Intent and the *why* (including the Two-Sentence Test for novel approaches)
- Goals, non-goals, and anti-goals
- Hard vs. soft constraints and key reversibility calls (One-Way vs. Two-Way Doors)
- The parts of *how* they decided, exactly as they decided them
- Explicit calls **you** made (marked clearly as your call) and what's left to the builder
- Top Pre-Mortem risks & early tripwires (for high-stakes projects)

**Where it goes:** In a software repo, `docs/specs/YYYY-MM-DD-<topic>-design.md` (or
`docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` if that convention already exists in the
repo), committed. Otherwise, ask. User preferences override both.

**Builder & Critic Check:** Dispatch a fresh subagent with `references/builder-check-prompt.md`
before handing the document over (without a subagent tool, read it yourself wearing that
fresh-eyes builder/critic hat). Sort findings into three piles:

1. **Answered already** in conversation/project → put it directly in the doc.
2. **Minor** (a sensible builder could settle it without changing what gets built) → settle it
   yourself and mark it in the doc as your call.
3. **Theirs** (only your human partner can decide, and it changes what gets built) → bring these
   in **one** consolidated message, ranked by importance.

Update the doc with their answers, then hand it over with a short list of the calls you made.

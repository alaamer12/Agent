# Judging candidates

The scanner produces evidence; judgment decides. Never apply a candidate because it scored high.

## Contents
- The five tests · Lens questions (the semantic read-through) · Scoring signals · Tiers · Divergence handling · Wrong-abstraction signs

## The five tests

A candidate qualifies only if the answer to all five is yes.

1. **Same concept?** Would a maintainer describe the copies with the *same sentence*? ("the retry delay", "the low-data state".) Equal values or similar shapes are not enough.
2. **Same reason to change?** If the business rule changed tomorrow, must *all* copies change together? If some would change and others would not, they are coincidences: leave them.
3. **Clear slots?** Can you name exactly what varies between the copies, as a short list of parameters or fills? If the list is long, vague or boolean-shaped, the abstraction is wrong.
4. **Simpler after?** Count the places to edit for one decision, the concepts a reader must hold, and the indirection added. The result must be simpler on net.
5. **Safe and reversible?** Equivalence can be verified with the tools at hand (`safety.md`), and the change can be reverted on its own.

Rule of three, applied sensibly: in code, wait for the third occurrence unless a divergence or bug already shows the copies drifting. In docs and thresholds, **two is enough** when the shared thing is a rule, a number or a definition, because a restated rule drifts silently.

## Lens questions (for the read-through the scanner cannot do)

Ask these of each concept you meet while reading:
- Where is this concept *defined*? Is there exactly one place?
- Where else is it *described*, in other words? (paraphrased duplicates, the same rule worded three ways)
- What is the same across the places, and what varies? (the varying parts are the slots)
- Which options does it choose from? Are they listed anywhere as a set?
- If the number or rule changed, how many files would I edit? Would I find them all?
- Do two names refer to one concept, or does one name hide two concepts?
- Which parts are generated or could be?
- Does this place both define the concept and decide how it is shown or run? (layer split)

## Scoring signals (prioritize, don't decide)

Raise priority for: **more occurrences** · **more redundant lines** · **divergence already present** (copies that disagree) ·
**changed together** often in history (`co_changed_commits`) · **a high same-context share** for repeated literals · a
**single clear owner already exists** (cheap win) · **high change frequency** of the area. Lower it for: generated,
vendored or test-only code; hot paths; stable code nobody edits; low same-context share.

## Tiers

| tier | meaning | action |
|---|---|---|
| **1 · mechanical** | equivalence is provable with the checks available; copies are identical or differ only in literals; no public surface change | apply, one item at a time, verified |
| **2 · decision** | copies disagree; a public name/format/message changes; behaviour might shift; the owner location or name is a real design choice | present options with a recommendation; apply only after an answer |
| **3 · leave** | coincidental duplication, wrong-abstraction risk, generated/vendored, hot path, cost exceeds benefit | record the item with its reason so it is not proposed again |

## Divergence handling

When copies that "should" be the same are different, **stop treating it as a refactoring**: it is a finding. Show the
differing lines side by side, say which copy looks intentional (newer, tested, documented) and which looks stale, and ask
which is right. Record the answer in the owner. Never reconcile silently: one of the copies was a bug, and the other may be
relied upon.

## Signs the abstraction is wrong (stop and reconsider)

The owner needs a flag per caller · the slot list keeps growing during the change · a concrete must override most of the
defaults · you cannot name the owner without "and" or "Common" · only one concrete exists · it forces unrelated modules to
depend on each other · the reader must open three files to understand one behaviour that used to be local.

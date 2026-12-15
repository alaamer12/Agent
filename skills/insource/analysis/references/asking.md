# Asking the user: professionally, and only when it matters

Two failure modes to avoid: guessing a fact that changes the spec, and interrogating the user about things the project
already answers. The rule: **discover first, then ask only what is still unknown and material.**

**Standing note:** options offered in a question are *illustrative starting points*, written `[like this]`. The user may pick
one, combine them, or answer with something not listed, and any such answer is acceptable.

## When to ask

Ask when **all three** hold:
1. The project, the data and the conversation cannot answer it (you looked: `discovery.md`, `data-verification.md`).
2. The answer changes the spec: a definition, a threshold, a state treatment, a navigation target, whether a requirement exists.
3. A wrong guess would be costly to undo (it would spread across charts, or invent something the project does not have).

Typical must-ask facts, because the project is the only source: **how values are displayed** (decimals in a hover vs an axis,
rounding, compact notation), **expected data volume and the weakest device**, thresholds, and definitions of ambiguous metrics.
Never fill these with a plausible default and move on silently.

Do **not** ask: what a file shows; what the examples already answer; cosmetic choices the design system fixes; anything you
can safely default and flag.

## Blocking and non-blocking

| kind | example | what to do |
|---|---|---|
| **blocking** | "where do docs live?", "may I run a read-only probe against this source?", "is there a design system?" when none is findable | ask now, before writing the affected part |
| **non-blocking** | "does 'flagged' include the watch level?", "which threshold counts as low history?" | write the spec with the most defensible default, mark it as an **open decision** with the id, tell the user, and carry on |

## How to ask

- **Tell them what you found first**, in a sentence or two, so they see the question is not lazy: "I found a design system with light and dark tokens, but no pages documentation."
- **One decision per question**, concrete, answerable in a few words.
- **Offer options with a recommended default and its consequence**, each named in full: "`[within 24 h of listing]` (recommended: it also counts late-evening listings) vs `[the same calendar day]`, or a variant that fits the business better".
- **Batch**: at most three questions at a time, ordered by how much they block.
- **Use the host's structured-choice control** when one exists (tappable options), otherwise a short list in which every option is named in full (never bare numbers or letters).
- **Say what you will do if they skip it**: "If you'd rather not decide now, I'll assume the recommended one and flag it."
- **Neutral, respectful tone**: no blame, no jargon without a definition, no apology spirals.
- **Record** every question and answer in `_context.md` (question · answer · date) and every unanswered one as an open decision, so no later run asks again.

## Question patterns (adapt, do not recite)

| need | wording |
|---|---|
| no design system found | "I couldn't find design tokens or a brand file. Should charts inherit the framework defaults for now (I'll write color roles only), or is a design system planned I should wait for?" |
| a click looks like navigation but no target page exists | "Clicking a day could open a list of that day's items, but I found no page for it. Do you want that, and should it be a page or an in-place panel? Until then I'll document no navigation." |
| ambiguous metric | "'Same-day sale' can mean `[within 24 h of listing]` or `[on the same calendar day]`, or something else. Which does the business mean? I'll use the first and flag it." |
| source not available | "The status history source doesn't exist yet. May I sample the public pages (a few, read-only) to learn their shape, or would you rather describe the fields?" |
| audience literacy | "Will the operators read heatmaps and survival curves unaided? If not, I'll give those charts a plain-language summary and a simpler view by default." |
| thresholds | "What counts as 'low history' for time charts: fewer than 14 days? I'll use 14 and flag it." |
| number display | "How should values read in a hover? For percentages, `[1 decimal]`, `[whole numbers]`, or something else; and should axes use fewer decimals than hovers? I'll note your answer per kind (count, percent, currency, duration) and apply it everywhere." |
| data volume | "Roughly how many `[listings per day per channel]` do you expect now and in a year, and what is the weakest device that must show these charts? One mark per datum stops working at large counts, so this decides whether a chart aggregates or shades by density." |
| a new algorithm | "For <chart> there was no logic in the source, so I designed `[this ordered logic]` and tested it as follows: <the checks and results>. It is not yet validated on real data. Approve it, adjust it, or point me to a method you prefer? Until then I keep it marked *proposed, awaiting review*." |
| theme requirements | "I see light and dark themes. Is a high-contrast theme required too?" |

## After the answer

Update the affected shared owner first (thresholds in `_states.md`, aliases in `_interactions.md`, definitions in a metric),
then the charts. Close the matching open decision. Never encode the answer separately in several chart files.

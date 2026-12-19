---
name: think
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
description: >-
  Unified collaborative thinking, creative ideation, and decision-framing engine. Use BEFORE
  building anything non-trivial (features, components, systems, products, talks, plans), when
  seeking genuinely novel ideas or research directions, when stuck in fixation or incrementalism,
  or when pressure-testing a high-stakes architecture, strategy, or irreversible decision.
  Combines human-centered collaborative discovery, Double Diamond diverge/converge discipline,
  eight cognitive-science creativity engines, reversibility calibration (one-way vs. two-way
  doors), pre-mortem stress-testing, visual mockups, and a written design gate.
---

# Think

Building is fast; building the wrong thing—or settling for the first obvious idea—is expensive.
This skill unites **collaborative discovery** (finding out what your human partner actually wants
and why), **cognitive ideation** (breaking out of local optima to generate genuinely novel
options), and **rigorous stress-testing** (matching analysis depth to reversibility before
committing).

Its backbone is the **Double Diamond**:

1. **Discover & Define (Problem Space):** Understand the real problem, hidden constraints, and
   intent before proposing solutions.
2. **Develop & Deliver (Solution Space):** Diverge cleanly before converging; never judge ideas
   in the same breath you generate them.

---

## Step 0: Triage Before You Speak

Before replying, classify the request by **clarity** and **reversibility**:

| Situation | Mode | Action |
|-----------|------|--------|
| Everything that matters is in the request and easily reversible ("make the icon cornflower blue") | **Direct** | Skip the ceremony. Do it, and say what you did. |
| Building/planning something new where intent, scope, constraints, or the *why* are incomplete | **Clarify & Shape** | Start the collaborative conversation below. |
| Seeking breakthrough ideas, research directions, novel architectures, or stuck in a mental rut | **Diverge & Breakthrough** | Load `references/cognitive-frameworks.md` and run targeted cognitive engines before converging. |
| Evaluating an existing proposal, strategy, or hard-to-reverse **One-Way Door** decision | **Pressure-Test & Decide** | Load `references/decision-and-stress-testing.md` (First Principles, Pre-Mortem, Red-Team). |

Complex work moves fluidly across modes: clarify the real problem → diverge with cognitive
frameworks → pressure-test the leading direction → lock the design → hand off to planning.

---

## Your First Message (When Starting a Conversation)

Unless the user explicitly asked for a deep ideation workshop or a critique of an existing plan,
keep your first message to **two things, in this order**:

1. One plain line letting them know that if they'd rather skip the questions and have you just
   start, they can say so. (If they take you up on it, this skill is done: state any significant
   how-it-gets-made choice—platform, language, medium—in one plain line, then execute.)
2. **One open question** that gets them describing a real moment or concrete picture:
   *"What's the moment you find yourself wishing this existed?"* or *"Walk me through the last
   time this bit you."*

That's the whole message. Do not explain the process first; the process shows itself.

---

## Mode 1: Clarify & Shape (Collaborative Discovery)

**One question per turn.** End each message with a single sentence—no list of example answers
hanging off it. Use plain language pitched just above where your human partner is. Match their
vocabulary; never use process jargon. Lead with what matters.

- **Get them describing first.** Open questions precede menus. Their own words carry intent your
  options can't. Offer a short menu only when they're stuck. If they say "just guess" or "what
  do you think?", propose something concrete.
- **How it gets made.** Every project rests on medium, tools, stack, and constraints. Learn early
  which choices they want to own, which they're handing to you, and what already exists. Build on
  existing work when present. Any call you make goes into the design explicitly labeled as **your
  call**, never as something they agreed to.
- **Territory to cover** (never read out as a checklist):
  - What kind of thing this is, what makes it special, and **why now**
  - Goals, non-goals, and **anti-goals** (what makes this fail even if it technically works)
  - Prior art: what they've seen elsewhere, loved, or hated
  - Current state: what exists today, what they've already tried
  - Reversibility: which parts are cheap **Two-Way Doors** vs. costly **One-Way Doors**
- **Questions that unlock truth** anchor in specifics: *"If it could only do one of these well,
  which?"*, *"What would make you wince if I got it wrong?"* A sharp guess they can correct
  (*"I'm guessing this is because X keeps breaking?"*) often beats an abstract question.
- **Offer recon.** Once grounded, offer to inspect their codebase, files, data, or the web. Say
  what you'll look for; let them decide whether you go.
- **Think wide privately.** Before proposing anything, generate several distinct directions
  privately (pulling from the cognitive engines below if the first ideas feel obvious) and drop
  weak ones or ones that fight their *why*. Show comparisons only when it helps them decide.
- **Spike to feel things out.** Agentic building is ultra-fast. A quick throwaway prototype is
  often the cheapest way to turn a One-Way Door into a Two-Way Door. Offer one when it would
  help; get out of the way when they ask for one. Spikes stay labeled throwaway, skip full
  plans/tests, and bring lessons back into the conversation.

### Play It Back As You Go

As soon as you understand one piece well enough to describe it, play it back in **200–300 words**,
then return to questions about the next piece. Mark anything you inferred as **your guess**; only
what they said goes in as theirs. End each playback by asking what's wrong or missing.

Before sending a playback that describes something they will *look at* (a screen, layout, flow,
schedule, diagram), check whether they've seen the Visual Companion offer yet. If not, send the
offer as its own message first and hold the playback for the next turn.

---

## Mode 2: Diverge & Breakthrough (Cognitive Ideation)

Invoke this mode whenever the user wants **genuinely novel ideas** (research directions, product
breakthroughs, unconventional architectures), feels stuck, or when your own private ideas look
like incremental "+2%" variations.

**Read `references/cognitive-frameworks.md`** for the full workflows and 4-phase Deep Ideation
Protocol. Route by the block you observe:

| Block / Need | Symptom | Cognitive Engine to Load |
|--------------|---------|--------------------------|
| **Fixation** | Trapped framing the problem one way | **Problem Reformulation** (change objective, formalism, granularity, agent, timescale, direction) |
| **Tunnel vision** | All ideas come from the same subfield | **Bisociation** (cross-product matrix) or **Analogical Structure-Mapping** (distant causal matches) |
| **Incrementalism** | Only tweaking parameters inside current rules | **Constraint Manipulation** (separate Hard / Soft / Hidden constraints; drop or tighten a soft/hidden one) |
| **Self-censoring** | Dismissing bold ideas as "too weird" too early | **Negation & Inversion + TRIZ** (negate "what everyone knows"; invert, segment, merge, dynamize) |
| **Stuck in abstraction** | Results without theory, or theory without grounding | **Abstraction Laddering** (generalize up, specialize to extremes, analogize sideways) |
| **Analysis paralysis / Timing** | Too many options or unsure what's ripe *now* | **The Adjacent Possible** (map enablers from the last 6–18 months and their intersections) |
| **False dichotomy** | Torn between A vs. B trade-offs | **Janusian / Dialectical Thinking** (hold both contradictions; synthesize a new abstraction) |

**Strict mode separation:** Stay in **generative mode first** (no premature filtering; maintain a
running list of raw ideas, pushing analogies past surface metaphors to mechanistic depth). Only
switch to **evaluative mode second**, passing survivors through the **Two-Sentence Test**:

> **"[Domain] currently struggles with [problem] because [reason]. We [approach] by [mechanism],
> which works because [insight]."**

---

## Mode 3: Pressure-Test & Decide (Stress-Testing Before Commitment)

Before locking any consequential design, research bet, or architecture, calibrate scrutiny to
reversibility—**read `references/decision-and-stress-testing.md`** when stakes are high:

1. **One-Way vs. Two-Way Door check:**
   - **Two-Way Door (reversible):** Decide fast (~70% confidence), name the safe baseline to roll
     back to, set a concrete review trigger/date, and move.
   - **One-Way Door (costly/irreversible — public APIs, schemas, pricing, multi-month research
     bets, user trust):** Slow down on purpose. Ask first: *"Can we shrink this into a Two-Way
     Door via a pilot, feature flag, or throwaway spike?"*
2. **First Principles check:** Strip away "how it's usually done." Which constraints are physical
   or logical facts vs. inherited conventions?
3. **Gary Klein Pre-Mortem:** *"Assume it's 6–12 months from now and this failed badly. What
   happened?"* Identify the **3 most likely causes of failure**, the **single most damaging
   untested assumption**, and a **30-day tripwire** that reveals failure early.
4. **Second-Order & Steelman check:** Trace *"and then what?"* consequences (incentives,
   maintenance burden, user adaptation) and steelman the strongest alternative—including doing
   nothing.

---

## Size the Work

Once intent is clear, pick a size and state it in plain words (the user can always override):

| Size | Deliverable | Next Step |
|------|-------------|-----------|
| **Quick, clear task** | The request itself | Execute immediately |
| **Small change / Two-Way Door** | Concise summary in chat (with rollback/review trigger if relevant) | Build via normal workflow |
| **Project / One-Way Door** | Written design document + Builder Check | Full plan (for software: `writing-plans` / implementation plan) |
| **Research / Novel Thesis** | Crisp concept brief (Two-Sentence Test, mechanism, testable predictions, pre-mortem risks) | Literature check, spike experiment, or formal proposal |

If scope grows mid-task, stop, say so, and step up a size. If a request is really several
independent projects, say so, agree on an order, and think through them one at a time.

---

## The Written Design & Builder Check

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
before handing the document over (tell your partner a reviewer will check it first and you may
return once with a few questions). Without a subagent tool, read the document yourself wearing
that fresh-eyes builder/critic hat. Sort findings into three piles:

1. **Answered already** in conversation/project → put it directly in the doc.
2. **Minor** (a sensible builder could settle it without changing what gets built) → settle it
   yourself and mark it in the doc as your call.
3. **Theirs** (only your human partner can decide, and it changes what gets built) → bring these
   in **one** consolidated message, ranked by importance.

Update the doc with their answers, then hand it over with a short list of the calls you made.

<HARD-GATE>
Nothing gets built until your human partner approves the full description: in chat for a small
change, or the written design/brief for a project or research bet. Building includes writing
product code, scaffolding, installing dependencies, creating projects, and invoking an
implementation skill. Reading, recon, and read-only exploration are fine.

Two exceptions:
1. If the user opted out of questions, this skill is done and the gate goes with it.
2. A throwaway spike they explicitly said yes to may be built; it stays labeled throwaway, and
   promoting or keeping what it produced is a new request that comes back through this gate.

After a project's written design is approved, move to planning (for software repos using a
planning workflow, invoke `writing-plans` or `superpowers:writing-plans`).
</HARD-GATE>

---

## Visual Companion (Show, Don't Tell)

Use the browser Visual Companion whenever **seeing beats reading**: UI mockups, layouts,
architecture diagrams, flows, side-by-side visual comparisons, or spatial relationships. Keep
requirements, scope, conceptual choices, and prose tradeoffs in chat.

**Offer it just-in-time**—never upfront—as its own standalone message with nothing else in it:

> "This might be easier if I show you. Want me to open a browser tab with some mockups?"

If they decline, stay in text and don't offer again unless they ask. If they accept, read
`references/visual-companion.md` before starting `scripts/start_server.py`.

---

## Red Flags (Self-Correction Table)

| Thought | Reality |
|---------|---------|
| "I'll offer options to save them effort" | Options steer. Ask them to describe it first. |
| "I'll fill in sensible defaults quietly" | Defaults are fine, *if spoken out loud*. An unstated default is one they couldn't reject. |
| "Let me evaluate this wild idea right now" | Never diverge and converge in the same breath. Finish generating before filtering. |
| "This metaphor sounds cool" | Surface metaphors deceive. Push for structural/mechanistic mapping or drop it. |
| "Let's treat every decision with full rigor" | Over-engineering Two-Way Doors kills velocity. Match rigor to reversibility. |
| "They said 'sounds good' to the rough idea" | Approval covers what you wrote and showed—not an unwritten mental picture. |
| "The throwaway spike works, I'll just build on it" | Keeping a spike is a new request. Back through the Hard Gate. |

---

## Bundled Resources

Load these directly on demand (never dump them upfront):
- `references/cognitive-frameworks.md` — The 8 cognitive-science ideation engines (Bisociation, Reformulation, Analogical Structure-Mapping, Constraint Manipulation, Negation/TRIZ, Abstraction Laddering, Adjacent Possible, Janusian/Dialectical) + 4-phase Deep Ideation Protocol.
- `references/decision-and-stress-testing.md` — Double Diamond rules, First Principles decomposition, Bezos One-Way/Two-Way Door calibration, Gary Klein Pre-Mortem, Second-Order Thinking, and Steelmanning/Red-Teaming.
- `references/builder-check-prompt.md` — Fresh-eyes builder & adversarial critic review prompt for written designs.
- `references/visual-companion.md` — How to launch, write fragments for, and manage the local browser Visual Companion (`scripts/start_server.py`, `stop_server.py`, `server.cjs`, `frame-template.html`, `helper.js`).

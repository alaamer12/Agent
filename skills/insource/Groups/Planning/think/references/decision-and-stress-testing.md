# Decision Framing & Stress-Testing Playbook

Use this playbook when framing messy problems, evaluating competing architectures or strategies,
or pressure-testing a high-stakes design before committing resources. These models prevent the
two opposite traps of thinking: **moving blindly into irreversible mistakes** and **over-analyzing
cheap, reversible experiments**.

---

## Contents
1. The Double Diamond Discipline
2. First Principles Decomposition
3. One-Way vs. Two-Way Doors (Reversibility Calibration)
4. Gary Klein's Pre-Mortem (Prospective Hindsight)
5. Second-Order Thinking ("And Then What?")
6. Steelmanning & Adversarial Red-Teaming

---

## 1. The Double Diamond Discipline

Every serious creative or engineering effort has **two diamonds**, not one:

- **Diamond 1 — Problem Space (`Discover → Define`):** Widen to understand real user pain,
  root causes, context, and hidden constraints; then narrow to a crisp problem definition.
- **Diamond 2 — Solution Space (`Develop → Deliver`):** Widen to generate genuinely distinct
  solution paths; then narrow to the chosen design and validate it.

**Three mistakes that silently wreck projects:**
1. **Skipping Diamond 1:** Arriving with a favorite solution and treating discovery as theater.
   The problem statement must be allowed to change.
2. **Diverging and converging in the same breath:** Judging ideas while generating them kills
   non-obvious paths before they can mature. Keep the two modes visibly separate.
3. **Treating it as one-way:** If a spike or test in Deliver exposes a wrong assumption, looping
   back to Discover is the process working—not failure.

---

## 2. First Principles Decomposition

Most proposals reason **by analogy** ("competitor X does it this way" or "we always use pattern
Y"). Analogical copying is fast for routine work, but inherits yesterday's constraints.

**Workflow:**
1. **State the prevailing approach** and its implied assumptions.
2. **Break it down to irreducible truths:** What are the actual physics, math, user psychology,
   legal requirements, or hard budget/latency limits?
3. **Discard inherited conventions** that do not trace back to a hard truth.
4. **Rebuild upward** from the irreducible truths alone. Ask: *"If we started from scratch today
   with zero legacy baggage, what would this look like?"*

---

## 3. One-Way vs. Two-Way Doors (Bezos Type 1 / Type 2)

Match thinking depth to **reversibility**, not to topic prestige.

- **Two-Way Door (Type 2 — Reversible):** Easy and bounded-cost to undo. Decide quickly (~70%
  information), ship/test, and learn from reality.
- **One-Way Door (Type 1 — Irreversible / High Reversal Cost):** Public APIs, destructive data
  migrations, permanent pricing commitments, core brand/legal promises, multi-month research bets,
  trust-breaking UX shifts. Slow down on purpose and run full stress-testing.

### Five Sorting Questions (2 Minutes)
1. **Can we undo it cleanly?** If yes, in days at modest cost → Two-Way Door.
2. **What is the *real* reversal cost?** Count not just code rollback, but migrated/lost data,
   user habits, public promises, trust, and downstream dependencies.
3. **Who else gets locked in?** External clients, teammates, or users inherit commitments.
4. **What is the safe baseline?** Name the exact state you can return to (feature flag, versioned
   release, snapshot). If no safe baseline exists, it is *not* reversible yet.
5. **Can we shrink a One-Way Door into a Two-Way Door?** Pilot with a small slice, put it behind
   a flag, keep a deprecated alias, run a throwaway spike, or add an explicit exit clause before
   committing permanently.

### Operating Habit
- **For a Two-Way Door:** State the decision in one concrete verb sentence, name the safe
  baseline, attach a **review trigger** (a date, usage count, or failure signal so it doesn't
  become a permanent accident), and move.
- **For a One-Way Door:** Require explicit alternatives (including doing nothing), run a
  Pre-Mortem, check Second-Order effects, and document the recovery/migration plan before locking.

---

## 4. Gary Klein's Pre-Mortem (Prospective Hindsight)

Asking *"What could go wrong?"* triggers polite hedging and defensive justification. Framing the
failure as **already having happened** breaks optimism bias and unlocks concrete, buried doubts.

**Prompt to run before locking any Project or One-Way Door:**

> *"Assume it is 6–12 months from now and this project / thesis has failed badly. Not a minor
> delay—an unmistakable failure. Working backward, write the forensic story of why it failed."*

**Produce four concrete outputs (ranked by probability, not drama):**
1. **Top 3 most likely causes of failure:** One sentence on *what* went wrong + one sentence on
   *why*, grounded strictly in this plan's real details (never invent theatrical filler).
2. **The single most damaging untested assumption:** State what evidence exists today versus
   what you are merely hoping is true.
3. **Design modification to make failure survivable:** One structural tweak that reduces blast
   radius or turns an irreversible bet into a reversible stage.
4. **30-day tripwire (early warning signal):** An observable signal within the first milestone
   that proves this failure mode is already in motion—plus the immediate fallback move if it fires.

---

## 5. Second-Order Thinking ("And Then What?")

First-order thinking asks *"Does this solve today's immediate symptom?"* Second- and third-order
thinking traces what happens **after** the first effect lands.

For any major design or policy choice, trace two hops ahead:
- **Immediate effect (1st order):** What improves right away?
- **Adaptation & incentives (2nd order):** How will users, teammates, downstream systems, or
  maintainers adapt? What new bottleneck, gaming behavior, or maintenance burden does this create?
- **Systemic consequence (3rd order):** Six months later, what becomes harder or impossible to
  change because we made this choice?

---

## 6. Steelmanning & Adversarial Red-Teaming

Before committing to a favored direction, defeat confirmation bias deliberately:

1. **Steelman the strongest rival approach** (including **"do nothing / simplify existing"**):
   Argue the rival's case in its strongest, most charitable form—the version its smartest
   advocate would write. If your preferred option cannot clearly beat the steelmanned rival on
   the user's stated *why*, reconsider.
2. **Red-team your own design:** Switch hats to a skeptical outsider with zero stake in the plan
   looking good. Ask:
   - *"Which assumption here would a polite colleague be most reluctant to challenge?"*
   - *"Where is the hidden single point of failure?"*
   - *"What happens at 10x scale, 0.1x budget, or with an adversarial/confused user?"*

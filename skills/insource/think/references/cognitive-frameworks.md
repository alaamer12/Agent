# Cognitive Frameworks for Breakthrough Ideation

Eight empirically grounded frameworks from cognitive science, applicable across CS/AI research,
software architecture, product strategy, and creative problem solving. Unlike ad-hoc
brainstorming, each framework targets a distinct cognitive operation: combining, reformulating,
analogizing, constraining, inverting, abstracting, exploring boundaries, and holding
contradictions.

**Core rule:** Separate **generative mode** (first) from **evaluative mode** (second). Never
filter ideas while generating them. Push every combination or analogy past surface metaphors to
mechanistic depth.

---

## Contents
1. Combinatorial Creativity (Bisociation)
2. Problem Reformulation (Representational Change)
3. Analogical Reasoning (Structure-Mapping)
4. Constraint Manipulation (Boden's Framework)
5. Negation, Inversion & TRIZ
6. Abstraction & Generalization Laddering (Polya)
7. The Adjacent Possible (Kauffman / Johnson)
8. Janusian & Dialectical Thinking (Rothenberg)
9. Four-Phase Deep Ideation Protocol
10. Common Creative Blocks & Unblocking Strategies

---

## Framework 1: Combinatorial Creativity (Bisociation)

Novel ideas arise from combining existing concepts in unexpected ways. Arthur Koestler called
this **bisociation** — connecting two previously unrelated frames of reference, as distinct from
routine association within a single frame.

**Why it works:** Breadth of knowledge is a consistent precursor to creative output. The
structural combination itself is the creative act.

**Classic Examples:**
- Biological evolution → optimization (genetic algorithms)
- Game theory → networking & marketplaces (mechanism design for routing and auctions)
- Statistical physics → machine learning (Boltzmann machines, energy-based & diffusion models)
- Linguistics → programming (type theory, formal grammars)
- Hospital checklists → software operations (runbooks, incident command systems)

**Systematic Bisociation Workflow:**
1. **Select two domains** (your target problem domain + a distant domain with rich mechanisms).
2. **List core primitives** in each domain (5–10 fundamental concepts per domain).
3. **Create a cross-product matrix:** rows = primitives from Domain A, columns = problems/primitives
   from Domain B.
4. **For each cell**, ask: *"What would it mean to apply A's mechanism to B's problem?"*
5. **Filter:** Which combinations produce a non-trivial, testable question or product insight?
6. **Validate structural depth:** Is the connection mechanistic or merely verbal?

**Cross-Product Example:**

| | Caching | Load Balancing | Fault Tolerance |
|---|---------|---------------|-----------------|
| **Natural Selection** | Evict least-fit entries | Adaptive allocation via fitness | Population-level redundancy |
| **Immune Memory** | Learned threat signatures | Distributed detection | Self/non-self discrimination |
| **Symbiosis** | Cooperative prefetching | Mutualistic resource sharing | Co-dependent resilience |

**Quality Test:** A strong bisociation is not a surface metaphor ("the network is like a brain")
but a structural mapping where the mechanism transfers ("attention implements selective gating
analogous to cognitive attention filtering").

**Self-Check:**
- [ ] Is the connection structural (mechanisms map) or merely verbal (labels map)?
- [ ] Does the combination generate testable predictions or concrete design levers?
- [ ] Would an expert in both fields find the connection non-obvious yet sound?

---

## Framework 2: Problem Reformulation (Representational Change)

Breakthroughs often come not from solving the problem as stated, but from **re-representing the
problem itself** (Kaplan & Simon). Changing the problem space—constraints, abstraction level,
agent, or formalism—dissolves hard problems into tractable ones.

**The Key Shift:** From *"How do I solve this problem?"* to *"Am I even framing this problem in
the right space?"*

**Reformulation Moves:**

| Strategy | Example |
|----------|---------|
| **Change the objective** | "Make the algorithm faster" → "Eliminate the need for this computation" |
| **Change the formalism** | Graph problem → linear algebra / spectral problem |
| **Change the granularity** | Per-token prediction → per-span prediction; per-request → batched/event-driven |
| **Change the agent** | "How should the model learn?" → "How should the data teach?" (curriculum learning) |
| **Change the timescale** | Real-time optimization → amortized inference / precomputation |
| **Invert the direction** | Forward simulation → inverse problem (learning from observations) |

**Workflow:**
1. State the current problem in **one sentence**.
2. Extract the **hidden assumptions** inside that sentence: formalism, objective, granularity,
   agent, timescale, direction.
3. For each assumption, generate the alternative: *"What if [opposite or shifted framing]?"*
4. Ask: *"Does this reformulation make the problem easier, clearer, or qualitatively better?"*

**Classic Examples:**
- **PageRank:** Reformulated "find important web pages" from content scoring to graph eigenvectors.
- **Dropout:** Reformulated "prevent overfitting" from penalty terms to approximate ensembling.
- **Attention:** Reformulated "handle long sequences" from fixed compression to selective querying.

---

## Framework 3: Analogical Reasoning (Structure-Mapping)

Dedre Gentner's **structure-mapping theory** and Kevin Dunbar's studies of working scientists
show that distant structural analogies drive major breakthroughs, whereas nearby analogies mainly
refine existing ideas.

**Levels of Analogical Depth:**

| Level | Description | Value | Example |
|-------|-------------|-------|---------|
| **Surface** | Things look or sound similar | Low | "A neural network is like a brain" |
| **Relational** | Relationships between entities match | Medium | "Attention allocation parallels economic resource allocation" |
| **Structural** | Deep causal mechanisms map | High | "Diffusion models reverse a thermodynamic process; non-equilibrium stat-mech math transfers directly" |

**Structure-Mapping Workflow:**
1. **Strip domain nouns.** Rewrite your problem purely in relational/causal terms:
   - Weak: *"We need to improve transformer attention efficiency."*
   - Strong: *"A system must selectively aggregate context-dependent signals from a large set whose cost scales quadratically with set size."*
2. **Search for structural matches:** What distant systems solve that exact relational problem?
   (e.g., database query planning, visual attention, information retrieval, market clearing).
3. **Pick the most distant match** with genuine causal fidelity.
4. **Map the solution mechanism:** How does the source domain solve it?
5. **Transfer and adapt:** What changes when you translate the mechanism into your domain?
6. **Extract predictions:** The analogy must tell you something non-obvious you did not already know.

**Validation Checklist:**
- [ ] Does the mapping preserve causal/relational structure (not just vocabulary)?
- [ ] Does it generate at least one concrete prediction or design move in your domain?
- [ ] Would a source-domain expert confirm the mechanism is accurately understood?

---

## Framework 4: Constraint Manipulation (Boden's Framework)

Margaret Boden classifies creativity by how it acts on constraints:

| Type | Operation | Example |
|------|-----------|---------|
| **Exploratory** | Search inside the existing rule space | Hyperparameter tuning, UI polish within an existing pattern |
| **Combinational** | Merge elements from distinct spaces | Multi-task learning, hybrid local-first + cloud sync |
| **Transformational** | Change the rules of the space itself | Dropping "training requires human labels" (self-supervised learning) |

**Transformational creativity is the rarest and highest-leverage.**

**Constraint Analysis Workflow:**
1. **List 5–10 constraints** shaping the current approach (computational, methodological,
   architectural, UX, budget, organizational, evaluative).
2. **Classify every constraint:**
   - **Hard:** Physically, mathematically, or legally necessary (cannot violate).
   - **Soft:** Convention, habit, or historical accident (negotiable).
   - **Hidden:** Never stated aloud, yet silently obeyed (the richest territory).
3. **For each Soft or Hidden constraint**, test three moves:
   - **Relax / drop it:** *"Fits in memory"* dropped → streaming algorithms, external memory.
   - **Tighten it dramatically:** Strict compute/latency cap → distillation, edge-first architectures.
   - **Replace it:** Swap the evaluation metric or interaction paradigm entirely.

**Classic Constraint Transformations:**
- "Training requires human labels" → dropped → self-supervised learning
- "Models must be deterministic" → dropped → variational methods, diffusion
- "Inference happens in one pass" → dropped → iterative refinement, test-time compute

---

## Framework 5: Negation, Inversion & TRIZ

Take a widely held assumption and negate or invert it (De Bono's lateral thinking + Genrich
Altshuller's **TRIZ** engineering principles).

**The Pattern:** *"What if [what everyone knows] is wrong, unnecessary, or backwards?"*

**Systematic Negation Workflow:**
1. List 5–10 "everyone knows" assumptions in your domain.
2. Negate each one and sketch the system or product that results.
3. Sort each negation:
   - **Incoherent** → discard.
   - **Tried before** → check if underlying enablers changed (see Framework 7: Adjacent Possible).
   - **Coherent & underexplored** → prime candidate.

**Negation Hall of Fame:**

| Assumption | Negation | Breakthrough |
|-----------|----------|--------------|
| "We need strong consistency" | What if we don't? | Eventual consistency, CRDTs |
| "We need exact answers" | What if approximate is enough? | Sketches, LSH, ANN search |
| "All parameters run per input" | What if we route sparsely? | Mixture of Experts |
| "Training and inference are separate" | What if it adapts at test time? | Online learning, test-time training |
| "Errors must be prevented" | What if we draft fast and verify? | Speculative decoding, optimistic UI |

**High-Leverage TRIZ Principles:**

| Principle | Application |
|-----------|-------------|
| **Inversion** | Reverse the process or role (generative vs. discriminative; pull vs. push) |
| **Segmentation** | Split a monolith into composable units (microservices, MoE, modular skills) |
| **Merging** | Collapse multi-stage pipelines into one unified step (end-to-end learning) |
| **Universality** | One component serves multiple roles (multi-task models, unified protocols) |
| **Nesting** | Place a system inside another instance of itself (meta-learning, recursive agents) |
| **Dynamization** | Make static structure adaptive at runtime (adaptive compute, dynamic routing) |

---

## Framework 6: Abstraction & Generalization Laddering (Polya)

Moving deliberately up, down, and sideways on the abstraction ladder unlocks both unifying
theories and sharp practical insights.

| Move | Core Question | Best Used When |
|------|---------------|----------------|
| **Generalize (Up)** | "Is this specific case an instance of a broader principle?" | You have working results/hacks but no unifying explanation |
| **Specialize (Down)** | "What breaks under extreme constraints (tiny data, 100x scale, adversarial input, 10ms budget)?" | You have grand theory or vague plans with weak grounding |
| **Analogize (Sideways)** | "Where else does this exact abstract skeleton appear?" | Stuck moving either up or down |

**Workflow:**
- **To generalize:** Replace concrete nouns with variables (*"X works on Y"* → *"Under what
  invariants does mechanism M hold for any distribution D?"*).
- **To specialize:** Push one variable to an extreme boundary (zero, one, infinity, adversarial).
  Where the current approach breaks exposes its hidden assumptions.

---

## Framework 7: The Adjacent Possible (Kauffman / Johnson)

Innovation clusters at the boundary of what recently became feasible—the **adjacent possible**.
Ideas become newly buildable the moment their prerequisites cross a threshold.

**Mapping Workflow:**
1. **List recent enablers (last 6–24 months):** new hardware/compute economics, context windows,
   tool-using or multimodal models, open-weight models, synthetic data, new protocols, new
   datasets, or regulatory/market shifts.
2. **Ask per enabler:** *"What was impractical 2 years ago that is now cheap or trivial?"*
3. **Intersect enablers:** The strongest opportunities sit at the intersection of 2–3 new enablers.
4. **Check timing:**
   - Needs tech that doesn't exist yet → **beyond** the adjacent possible (park it).
   - Easy to build 5 years ago → likely already done (check prior art / why it failed then).
   - Became newly viable in the last 6–18 months → **sweet spot**.

---

## Framework 8: Janusian & Dialectical Thinking (Rothenberg)

Holding two seemingly contradictory goals simultaneously—without settling for a lukewarm
compromise—produces category-defining abstractions.

| Contradiction | Synthesis (Not Compromise) |
|--------------|----------------------------|
| Consistency **AND** Availability | CAP theorem framing → Raft / CRDTs separating invariants |
| Security/Privacy **AND** Verification | Zero-knowledge proofs |
| High Expressiveness **AND** Tractability | Probabilistic programming |
| Memorization **AND** Generalization | Grokking / double descent dynamics |
| Compression **AND** Fidelity | Learned neural codecs with strong priors |
| Deep Personalization **AND** Simplicity | Progressive disclosure / smart defaults with escape hatches |

**Workflow:**
1. Name the binary trade-off everyone accepts as fixed: **A vs. B**.
2. Refuse to pick a side. Ask:
   - *"What system achieves both A and B simultaneously?"*
   - *"Under what hidden assumption is the A–B trade-off actually artificial?"*
3. Look for a **new abstraction** that transcends the dichotomy rather than splitting the difference.
4. Test whether the synthesis actually delivers both properties empirically.

---

## Four-Phase Deep Ideation Protocol

Use this structured protocol when running a dedicated research retreat, architecture ideation,
or breakthrough session:

1. **Map the Space**
   - *Constraint Manipulation (F4):* List current constraints; label Hard / Soft / Hidden.
   - *Adjacent Possible (F7):* List recent enablers that reshape feasibility.
2. **Generate Disruptions (Pure Generative Mode — No Filtering)**
   - *Negation (F5):* Negate 3 soft/hidden constraints.
   - *Bisociation (F1):* Cross-product your domain with one distant field.
   - *Reformulation (F2):* Restate the problem 3 radically different ways.
3. **Deepen Surviving Leads**
   - *Analogical Mapping (F3):* Extract structural mechanisms and testable predictions.
   - *Abstraction Laddering (F6):* Push promising leads up (principle) and down (extreme edge case).
   - *Janusian Synthesis (F8):* Spot key tensions and seek transcending abstractions.
4. **Converge & Filter (Evaluative Mode)**
   Apply the **Two-Sentence Test** to every candidate:
   > **"[Domain] currently struggles with [problem] because [reason]. We [approach] by [mechanism], which works because [insight]."**

   Then transition survivors into `references/decision-and-stress-testing.md` (Pre-Mortem &
   Reversibility) or back into the main `think` workflow to scope and design.

---

## Common Creative Blocks & Unblocking Strategies

| Block | Symptom | Framework to Apply |
|-------|---------|-------------------|
| **Fixation** | Repeating one framing over and over | Problem Reformulation (F2) |
| **Tunnel vision** | Every idea looks like the same subfield | Bisociation (F1) or Analogical Mapping (F3) |
| **Self-censoring** | Shooting down weird ideas before unpacking them | Negation & Inversion (F5) — weird is the fuel |
| **Incrementalism** | Every idea is "+2% better" on the same baseline | Constraint Manipulation (F4) — drop a hidden rule |
| **Analysis paralysis** | Too many options, no commitment | Adjacent Possible (F7) + One-Way/Two-Way Doors |
| **False dichotomy** | Trapped choosing between A or B | Janusian Thinking (F8) — synthesize |

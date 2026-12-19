# Rules and self-check

The **single list of rules** every file in the tree must satisfy, as yes/no checks. Run it before reporting; when the source includes
code it is also the audit of the tree against the implementation (`procedure.md`, "Checking").

## Discovery and honesty
- [ ] `_context.md` exists and every row has a basis (observed / probed / stated / not found).
- [ ] Pages documentation was searched for; if absent, no chart documents a redirection and no route is invented.
- [ ] A design system was searched for; if absent, only color **roles** appear, no hex codes or invented palette; with one, roles resolve through tokens in every theme the system has.
- [ ] Themes, locale/direction and viewport requirements the system has are recorded, and conventions say charts adapt to them.
- [ ] Every input entity has a Basis line; stated or probed data is also an open decision.
- [ ] Nothing was assumed silently; every assumption is an open decision with an id.
- [ ] **Number display is the project's decision** (observed formatter or answered), recorded per kind and context in `_conventions.md`; no chart or metric states literal decimals.
- [ ] **Volume is recorded**: expected rows, series and marks per view, the weakest device, and any budget, each with its basis; volume thresholds in `_states.md` come from those, not from a guess.

## Abstraction–Concrete
- [ ] Each shared fact has exactly one owner file; no definition is repeated in a chart (states, formulas, thresholds, aliases, tiers, series modes); shared interaction behaviour is defined once.
- [ ] Chart files contain no raw data, no cleaning rules, no minimum-volume rules.
- [ ] Chart Parameters hold chart-level constants only, each with a reason; algorithm defaults are not restated.
- [ ] Every exclusion rule says how its count reaches the viewer; reducing detail never removes access to it (a range control or "view all" reaches the rest).
- [ ] Derived tables (index chart table, "used by") match their sources.
- [ ] **Traceability** (`format.md`, Owner lines): every owner-filling section starts with an Owner line, ids match the owner's names, every `[EXCEPTION]` names and links the rule it deviates from, every link resolves. Check: the `ac` skill's `scripts/verify.py refs --owner <owner files> --scope <page dirs>` plus its link check, or by hand `[rg -l 'LOW_HISTORY' <pages>]` against `[rg -L '_states.md' <those files>]`.

## Charts
- [ ] Front matter has `name, page, kind, data-shape, interaction, variations, uses`; no status, code path or date.
- [ ] `interaction: static` → no Interaction section; `interactive` → a slot table with aliases from the catalog.
- [ ] `variations: none` unless variations truly exist; a Variations section only if listed.
- [ ] Marks list only data-driven drawables, by role, each saying what it represents; nothing on the plot is unexplained; no stroke weights or colors; deviations are `[EXCEPTION]`.
- [ ] A baseline or control limit is drawn only with the series it was computed from.
- [ ] Every applicable state is mapped to a treatment and message; states that do not apply are omitted; no condition or threshold appears in the chart.
- [ ] Tier B charts fill the four reading aids.
- [ ] Redirections appear only where the chart navigates, to a page that exists.
- [ ] Derived charts have a worked example with computed numbers.
- [ ] Open decisions reference ids and are not duplicated.

## Production and algorithms
- [ ] The tree specifies **production logic**, not the source's shortcuts: no hard-coded sample series, decorative curves, typed-in baselines or hand-typed annotations; each departure from the source is a one-line open decision.
- [ ] Every algorithm has an **Origin** (standard, adapted or custom) and a **Validation** (what was run, what it showed, what is not yet validated).
- [ ] Every custom or adapted algorithm was tested (with `design-algorithm` when that skill is available) and **shown to the user**; unreviewed ones are marked *proposed, awaiting review*.
- [ ] No charting library, option or default behaviour is prescribed, assumed or documented.

## No hard-coding
- [ ] No fixed color lists, tick lists, slice or panel counts, label widths, top-N constants or fixed axis ranges in any chart; each is a helper reference.
- [ ] `_helpers.md` lists every helper used by the charts with its invariants and found / to build status.
- [ ] No chart assumes one visual object per datum for data that can grow: each states its representation by volume (`level-of-detail`) and where aggregation happens.
- [ ] No anti-pattern found in the project's code is copied into a spec.

## Format
- [ ] Pseudo-code is language-neutral; no framework syntax or chart-library names anywhere.
- [ ] No personal data, credentials or full records in examples or inputs.
- [ ] Ids and file names are stable and match the index.

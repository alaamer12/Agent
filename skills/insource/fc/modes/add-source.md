# Mode: `add-source` — Onboard a New Provider Under OCP

Use this mode when adding a new provider, platform, vendor, or tenant (`Provider Z`) to a codebase that already uses `fc`.

---

## Core OCP Litmus Test
Onboarding a new source should modify **ONLY**:
1. The new source's own isolated module/folder (`sources/<new_source>/...`), and
2. The single composition root / DI registration line where descriptors are mounted.

**If adding a source forces edits to shared views, shared normalizers, charts, or shared analytics queries, stop and fix the leaky abstraction first.**

---

## Workflow

### Step 1 — Audit Real Source Capabilities Before Coding
Inspect actual API responses, HTML/DOM captures, or schema docs from the new provider:
- Which baseline capability paths are `Supported` natively?
- Which are `Partial` (e.g., coarse ranges only, sampled counts, slower cadence, missing one sub-column)?
- Which are `Unsupported` natively — and **why** (never silently return `0` or `"Supported"`)?
- Does this provider introduce **new unique capabilities**? Add new capability path entries in the baseline catalog, leaving existing providers explicitly marked `Unsupported` (or `Partial`) with reason for that new path if they lack it.

### Step 2 — Author the Isolated Descriptor & Manifest
Inside the new source module:
1. Declare every baseline capability path (or inherit defaults if the catalog supports explicit defaults, overriding deviations explicitly).
2. Bind any real schema/API artifact coordinates owned by this source.
3. Attach its `SourceLexicon` (native labels in every active language + optional neutral fallback overrides) using [assets/templates/lexicon-table-template.md](../assets/templates/lexicon-table-template.md).
4. Attach any source-specific language/currency/unit packs required by sibling pipelines (`de-pipeline`).

### Step 3 — Verify Parity & Run Gates
1. Generate / re-run `BuildParityReport(...)` and confirm the new source appears in every row automatically.
2. Confirm UI/API consumers degrade gracefully when viewing `[NewSource only]` and `[ExistingSources + NewSource]`.
3. Run the repository's capability, lexicon, and zero-shared-literal gates (`[references/parity-and-gates.md](../references/parity-and-gates.md)`).

---

## Done Checklist (`add-source`)
- [ ] Zero edits to shared UI, shared query logic, or sibling source modules (unless promoting a brand-new baseline capability).
- [ ] Every capability declaration for the new source has an explicit availability and artifact binding/reason.
- [ ] Single-source mode displays the new source's native domain terms; multi-source mode uses neutral canonical terms.
- [ ] Parity matrix and CI source-scan gates pass with the new source registered.

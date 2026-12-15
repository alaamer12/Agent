# CITATION.cff & CITATION.md

## Purpose & When to Include
Tells researchers, engineers, and automated tools (GitHub, Zenodo, Zotero) how to cite the software or dataset accurately.

- **Include when:** Research software, academic projects, ML models/benchmarks, scientific libraries, datasets, or any tool accompanied by a published paper or DOI.
- **Omit when:** Routine commercial web apps, internal CRUD services, or small utilities nobody cites academically (unless the owner specifically wants citation metadata).

## Canonical Names & Placement
- **`CITATION.cff`** at **repository root on the default branch** (required for GitHub to render the sidebar *"Cite this repository"* widget with APA & BibTeX exports).
- **`CITATION.md`** (optional, root): only if the project needs prose citation instructions for multiple papers/modules beyond what `CITATION.cff` expresses; even then, keep `CITATION.cff` as the machine-readable source of truth.

## Best Practices & Standards (CFF 1.2.0)
1. **Mandatory keys (CFF 1.2.0 specification):**
   - `cff-version: 1.2.0`
   - `message`: short instruction telling users how to cite the work.
   - `title`: software or dataset name (as authors write it, not a script filename).
   - `authors`: non-empty list of person objects (`family-names`, `given-names`, optional `orcid`, `affiliation`) or entity objects (`name`).
2. **High-value recommended keys (include only when verified):**
   - `type`: `software` (default) or `dataset`.
   - `version` and `date-released` (`YYYY-MM-DD`, quoted or valid YAML date) — match the real latest release tag/manifest.
   - `identifiers`: list of `{ type: doi, value: "..." }` or `{ type: url, value: "..." }` (e.g., Zenodo concept/version DOI).
   - `repository-code`, `url`, `license` (SPDX ID matching `LICENSE`), `keywords`, `abstract`.
3. **Preferring a paper over software (`preferred-citation`):**
   - If users should cite an accompanying journal/conference paper rather than the repo itself, add a `preferred-citation` block (`type: article` / `conference-paper`, `authors`, `title`, `journal`/`collection-title`, `year`, `doi`). GitHub automatically prioritizes `preferred-citation` in its widget.
4. **Validate before shipping:** Validate YAML syntax and CFF schema (e.g., `cffconvert --validate` if installed, or strict key/type inspection against CFF 1.2.0).

## User-Owned Decisions (Must Ask if Missing from Repo)
- Exact author names, ordering, affiliations, and ORCID URLs.
- Whether to cite the software itself or an accompanying paper (`preferred-citation`).
- Real DOI (e.g., Zenodo/arXiv/publisher DOI) — **never invent a placeholder DOI**.

## Anti-Patterns
- Putting fake DOIs (`10.5281/zenodo.0000000`) or fake ORCIDs into a committed `CITATION.cff`.
- Using `CITATION.md` with hand-written BibTeX when `CITATION.cff` would give GitHub/Zotero native machine-readable support.
- Letting `version` and `date-released` rot across major releases without a release-checklist hook.

# LICENSE / LICENSE.txt / LICENSE.md / COPYING

## Purpose & When to Include
Grants explicit legal permission to use, copy, modify, and distribute the software. Without a license, default copyright law reserves all rights and nobody can legally reuse the code.

- **Include:** Every open-source, public, or shared repository (small, medium, large, research).
- **Omit / Mark Proprietary:** Private internal repositories unless the organization explicitly stamps a proprietary license notice.

## Canonical Names & Placement
- **Location:** **Repository root only.** GitHub explicitly does *not* inherit `LICENSE` from an org `.github` repo because the license must ship with every clone, tarball, and package.
- **Filenames (in order of ecosystem convention):**
  - `LICENSE` (extensionless plain text — most universal across GitHub, Go, Rust, Python, JS).
  - `LICENSE.txt` or `LICENSE.md` (common in Python/Windows or Markdown-heavy repos).
  - `COPYING` (traditional GNU GPL/LGPL/AGPL convention; `COPYING.LESSER` for LGPL).
  - Dual-licensed repos (common in Rust): `LICENSE-APACHE` + `LICENSE-MIT` at root.

## Best Practices & Standards
1. **Use exact canonical SPDX license text.** Do not paraphrase, "simplify", or invent legal clauses. Automated detectors (GitHub Licensee, ClearlyDefined, package registries) match against standard SPDX templates.
2. **Fill only the designated copyright fields:** Year (or year range) and legal copyright holder name (individual or organization). Never leave `[yyyy] [name of copyright owner]` placeholders unreplaced.
3. **Match metadata everywhere:** Sync the SPDX identifier (e.g., `MIT`, `Apache-2.0`, `GPL-3.0-or-later`, `BSD-3-Clause`, `MPL-2.0`, `CC-BY-4.0` for docs/datasets) with `package.json`, `pyproject.toml`, `Cargo.toml`, `CITATION.cff`, and `README.md`.
4. **Apache-2.0 specifics:** Include the full Apache-2.0 text in `LICENSE`; do not paste the Appendix boilerplate header *inside* `LICENSE` itself (the boilerplate goes in source file headers if used). Check `references/legal/notice.md` to decide whether `NOTICE` is needed.
5. **Content vs code:** Creative Commons licenses (e.g., `CC-BY-4.0`, `CC0-1.0`) fit documentation and datasets, not software source code (except CC0 for public-domain dedication, though even CC0 has patent caveats — flag that honestly if asked).

## User-Owned Decisions (Must Ask)
- Which license to adopt (never pick a license silently for an unlicensed project).
- Exact copyright holder name and year.
- Whether dual-licensing or separate docs/data licensing applies.

## Anti-Patterns
- Inventing a "custom simple license" ("do whatever you want, don't sue me").
- Leaving template placeholders like `Copyright (c) [year] [fullname]`.
- Putting `LICENSE` only in `docs/` or `.github/`.
- Copying an `MIT` badge into `README.md` while `LICENSE` is `Apache-2.0` (or missing).
- Giving legal advice disguised as certainty (always note that license selection is the owner's legal decision).

---
name: logos
version: 1.0.0
state: stable
last_updated_at: 2026/12/17
specialized: none
argument-hint: "[brand keywords, category, or slug] [en|ar|bilingual|monogram]"
description: Library of 100 production-ready SVG brand marks for the SNDUK investment funds platform. Use when the user needs a logo, brand mark, app icon, or animated SVG emblem for SNDUK or a similar fintech brand, wants to browse or pick a logo variation, or needs the static master and animated pair of a mark. Covers English, Arabic, bilingual lockups, and square monograms across distinct animation styles. Includes an offline review gallery and a machine-readable manifest. Not for generating new logo artwork from scratch or for non-SNDUK brands.
---
# Logos

A curated collection of 100 unique SVG brand marks for the **SNDUK** investment funds platform, delivered as matched static + animated pairs. Every mark is a distinct design — different concept, palette, typography treatment, and animation — not recolors of one logo.

## Contents

| Path | What it holds |
|---|---|
| `static/` | 100 pure-vector `<path>` master logos. Zero `<text>` dependencies (glyphs are converted to paths), zero shared path data across marks — safe to embed anywhere. |
| `animated/` | The same 100 marks with self-contained CSS/SMIL animation. Each uses a distinct animation style; all validated. |
| `manifest.json` | Machine-readable catalog: one entry per mark with slug, title, language, category, animation name, palette, clearances, and validation status. |
| `index.html` | Offline interactive review gallery — animated/static toggle, light/dark/checker stages, language filters, live search, zoom, per-file download, replay-all. Opens directly in a browser, no server or dependencies. |
| `README.md` | Human catalog: numbered table of all 100 marks with slug, title, language, animation, and palette. |

## Choosing a mark

Do not guess from filenames — read `manifest.json` first. Each entry gives you:

- `slug` — matches the filename in both `static/` and `animated/` (e.g. `08-kufi-vault-ar.svg`)
- `lang` — `English`, `Arabic`, `Bilingual` (EN+AR lockup), or `Monogram` (square app-icon safe)
- `category` — design family (geometric vault, institutional serif, architectural heritage, ...)
- `anim` — the animation style name used in `animated/`
- `palette` — brand hex colors
- `concept` — one-line description of the mark's idea
- `validate_pass` — validation status (all current entries pass)

For human browsing, `index.html` or the `README.md` table is faster than parsing the manifest.

## Usage notes

- **Production/static contexts** (docs, decks, emails, app stores): use `static/`. They are dependency-free vectors.
- **Web/preview contexts** where motion adds value: use `animated/`. Animations are self-contained CSS/SMIL inside each SVG — no external assets or scripts.
- **Arabic marks** use shaped font outlines baked into paths; they render identically everywhere without font installation.
- **Bilingual** marks combine English and Arabic in one lockup; **Monogram** marks are square and icon-safe.
- Filenames are stable identifiers — reference marks by slug, not by title.

## Scope

This skill is fully standalone: it is not a module of `animation` or any other skill, shares no files with them, and owns its assets outright. The animation styles were informed by animation craft generally, but nothing here routes through or depends on another skill.

This is a fixed brand library, not a generative tool. For new logo artwork, customization of these marks, or non-SNDUK brands, say so and use an appropriate design skill instead.

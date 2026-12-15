# Exemplar READMEs — observed patterns

Field notes from three professional open-source READMEs (studied 2026-12).
**Sanitized structural copies live in [`../examples/`](../examples/)** —
same skeletons, register, and HTML patterns, but every name, claim, badge,
link, command, and asset replaced by obvious placeholders. Use the examples
to calibrate *shape and voice*; the notes below explain *why* each pattern
exists. Never copy content — every fact in a real README needs repo evidence.

## The studied set (real repos, for reference only)

| Repo | What it demonstrates | Sanitized copy |
|---|---|---|
| [BitterSecurity/Decepticon](https://github.com/BitterSecurity/Decepticon) | Full header block (logo banner, centered h1, tagline, badge rows, language links), demo `<video>` embeds, benchmark table with real numbers, "What is / Why" narrative sections, docs-site cross-links, sponsor section | [`examples/decepticon-style.md`](../examples/decepticon-style.md) |
| [HKUDS/Game-Anything](https://github.com/HKUDS/Game-Anything) | Badge-dense header (version badges with real requirement links, CI badge, license, npm version), install-command rendered as an SVG badge, feature grid with per-item GIFs, `·`-separated section nav | [`examples/game-anything-style.md`](../examples/game-anything-style.md) |
| [stablyai/orca](https://github.com/stablyai/orca) | Zero-emoji typography, icon + h1 lockup, compact flat badge row (stars/downloads/license/platform), language link row, hero image, alternating text/image feature table (50/50 `<table>` layout), download CTA buttons | [`examples/orca-style.md`](../examples/orca-style.md) |

## Patterns they share (the professional baseline)

1. **Centered header block** — logo, name, one-line positioning, badges, language
   links, `·` nav row. Everything above the first `##` orients; it does not explain.
2. **Real shields.io badges only** — license, stars, platform, version, CI,
   community links. Every badge encodes a verifiable fact and links to its source.
3. **Real visuals, prominently placed** — hero screenshot, demo video/GIF,
   per-feature captures. Orca uses a `<picture>`+poster pattern for fast load.
4. **Emoji restraint** — Decepticon uses exactly one (💖 on "Support"); Orca
   uses zero. Game-Anything's ~15 emoji across a 54KB file is the upper bound,
   and each carries meaning. Decorative emoji-as-bullets: absent everywhere.
5. **Honest specifics over adjectives** — benchmark pass rates, version
   requirements ("Node.js 20.10+"), platform matrices, real command output.
6. **Docs live elsewhere, README links** — deep setup/CLI reference goes to
   `docs/` or dedicated files; the README routes readers there (consistent
   with the INSTALL.md/USAGE.md ownership boundary).

## What this means for the skill

- A README missing visuals on a UI project is under-finished — source or offer
  them (§8 of `method.md`).
- A README with 🚀⚡🎨 on every bullet is over-finished in the wrong direction —
  strip them (§8, §4).
- Badges are earned, not mandatory: include the ones that are true and stable;
  skip the ones that can silently rot.

# .github/FUNDING.yml

## Purpose & When to Include
Configures GitHub's *"Sponsor"* button on the repository header with verified financial sponsorship links.

- **Include ONLY when:** The repository owner explicitly wants to enable sponsorship and provides real, active sponsorship account identifiers/URLs.
- **Omit by default:** Never add `FUNDING.yml` proactively or with placeholder handles.

## Canonical Names & Placement
- **`.github/FUNDING.yml` exclusively** (GitHub ignores `FUNDING.yml` in root or `docs/`). Also supported as an org/user default in the `.github` repository.

## Best Practices & Standards
1. **Supported GitHub keys only:**
   - `github`: username or list of up to 4 usernames (e.g., `github: [octocat, hubot]`).
   - `patreon`, `open_collective`, `ko_fi`, `tidelift`, `community_bridge`, `liberapay`, `issuehunt`, `lfx_crowdfunding`, `polar`, `buy_me_a_coffee`, `thanks_dev`.
   - `custom`: single URL or list of up to 4 custom funding URLs (must be valid `https://` URLs).
2. **Exact value formatting:**
   - Most platform keys take **usernames/slugs only** (not full URLs), except `custom` (which takes full URLs) and `tidelift` (`platform-name/package-name`).
   - Omit unused keys cleanly rather than leaving 15 commented-out boilerplate lines (unless the owner specifically wants a commented template).
3. **Verify ownership:** Confirm every handle/URL directly with the user; never guess a GitHub Sponsors handle from a git author name.

## User-Owned Decisions (100% Owner-Driven)
- Whether to include `FUNDING.yml` at all.
- Exact platform keys and verified handles/URLs.

## Anti-Patterns
- Guessing or fabricating sponsorship handles.
- Placing `FUNDING.yml` in the repository root.
- Putting full URLs inside username-only keys like `ko_fi:` or `github:`.

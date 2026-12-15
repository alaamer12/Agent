# /.well-known/security.txt (RFC 9116)

## Purpose & When to Include
Machine- and human-readable standard (RFC 9116) hosted on a web domain so security researchers and automated tools immediately find where to report vulnerabilities affecting live web services or APIs.

- **Include when:** The repository builds or deploys a public-facing website, web app, SaaS product, or public HTTP API served on a domain.
- **Omit when:** Libraries, desktop/CLI tools, or internal repos that do not serve a public HTTP domain (those use `SECURITY.md`).

## Canonical Names & Placement
- **Served URL:** `https://<domain>/.well-known/security.txt` (over HTTPS, `Content-Type: text/plain; charset=utf-8`).
- **Repo path depends on framework:** inspect the repo first — e.g. `public/.well-known/security.txt` (Next.js, Vite, React, Laravel, Rails), `static/.well-known/security.txt` (SvelteKit, Hugo, Astro), `wwwroot/.well-known/security.txt` (.NET), or web server/CDN config.
- Verify the build/deployment config actually copies dotfiles/dot-directories (`.well-known`) into the build output — some static hosts and bundlers ignore leading-dot directories unless explicitly allowed!

## Best Practices & Standards (RFC 9116)
1. **Two strictly mandatory fields:**
   - `Contact:` — URI with explicit scheme (`mailto:security@domain.com`, `https://domain.com/security`, or `tel:`). May appear multiple times in order of preference.
   - `Expires:` — Single timestamp in ISO 8601 / RFC 3339 format (e.g., `2027-06-01T00:00:00Z`). **RFC 9116 recommends setting `Expires` less than one year in the future** so stale contacts are detected.
2. **Optional standard fields (include only when real and verified):**
   - `Encryption:` — HTTPS URL to PGP key (or `openpgp4fpr:` URI).
   - `Policy:` — HTTPS URL to the vulnerability disclosure policy (often pointing to `SECURITY.md` or `/security`).
   - `Canonical:` — Exact `https://<domain>/.well-known/security.txt` URL (helps detect unauthorized copies).
   - `Preferred-Languages:` — Comma-separated BCP 47 tags (e.g., `en, ar`).
   - `Acknowledgments:` — HTTPS URL to researcher hall-of-fame / credits page.
   - `Hiring:` — HTTPS URL to security careers page.
   - `CSAF:` — HTTPS URL to `provider-metadata.json` for machine-readable security advisories.
3. **Formatting rules:**
   - Plain UTF-8 text; comments start with `#`.
   - Every URL must use `https://` (not plain `http://`).
   - Optional OpenPGP clearsigning is allowed by RFC 9116 if the team manages signing keys.
4. **Renewal reminder:** Flag in the final report that `Expires` must be renewed before expiry (via CI check or calendar reminder).

## User-Owned Decisions (Must Ask)
- Monitored `Contact` URI(s) and production domain (for `Canonical`).
- `Expires` date (within < 1 year) and renewal owner.
- Optional links (`Policy`, `Encryption`, `Acknowledgments`, `Preferred-Languages`).

## Anti-Patterns
- Missing `mailto:` or `https://` scheme on `Contact` (invalid per RFC 9116).
- Setting `Expires` 10 years in the future or letting it lapse into the past.
- Committing `public/.well-known/security.txt` without checking if the framework/host strips `.well-known` or serves an HTML 404 fallback.

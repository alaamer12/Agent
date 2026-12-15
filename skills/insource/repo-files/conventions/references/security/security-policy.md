# SECURITY.md & .github/VULNERABILITY_REPORT.yml

## Purpose & When to Include
Gives security researchers a safe, private way to report vulnerabilities instead of dropping zero-days in public GitHub Issues.

- **Include `SECURITY.md` when:** Libraries, SDKs, CLIs, web/mobile apps, APIs, Docker images, or any software handling untrusted input, auth, secrets, or network traffic.
- **Include `.github/VULNERABILITY_REPORT.yml` when:** The repository uses GitHub Private Vulnerability Reporting (PVR) and maintainers want structured report fields (affected version, component, impact, PoC).
- **Omit when:** Toy scripts, static demos, or repos with no security surface and nobody monitoring reports.

## Canonical Names & Placement
- **`SECURITY.md`:** `.github/SECURITY.md`, root `SECURITY.md`, or `docs/SECURITY.md` (GitHub precedence: **`.github/` > root > `docs/`**). Also check org `.github` defaults.
- **`VULNERABILITY_REPORT.yml` (or `.yaml`):** **`.github/` directory exclusively.**

## Best Practices & Standards
1. **Supported versions table:** State clearly which versions/branches receive security patches and which are EOL — derived from real git tags, release branches, or package versions (never invent fake version numbers).
2. **Private reporting channel (mandatory):**
   - **Preferred on GitHub:** GitHub Private Vulnerability Reporting (`Security` tab → `Report a vulnerability`) — note in the final report that the maintainer must ensure PVR is enabled in repository Settings.
   - **Email / external portal:** Only use a real, monitored security email or disclosure platform (e.g., HackerOne/Bugcrowd) confirmed by the owner. Include PGP key fingerprint/link only if one actually exists.
   - Explicitly ask reporters **not** to disclose vulnerabilities in public issues, PRs, or discussions.
3. **What to include in a report:** Concise list — affected version, reproduction steps/PoC, impact assessment, and suggested fix (if known).
4. **Honest response & disclosure expectations:** State realistic timelines confirmed by the maintainer (or explicitly say "best-effort volunteer response" rather than fabricating a 24-hour SLA). Clarify coordinated disclosure expectations if relevant.
5. **Scope clarification (when helpful):** Distinguish in-scope code from out-of-scope issues (e.g., vulnerabilities in third-party demo sites, missing rate limits on self-hosted dev servers, or social engineering).
6. **`VULNERABILITY_REPORT.yml` syntax:** Uses GitHub form schema (`name`, `description`, `body` with `markdown`/`input`/`textarea`/`dropdown`/`checkboxes`) — keep it lightweight so researchers aren't blocked from reporting.

## User-Owned Decisions (Must Ask)
- Private reporting channel (GitHub PVR, dedicated email, external program).
- Which release lines are actively supported for security fixes.
- Realistic acknowledgment/response window (never fabricate an SLA).
- Whether bug bounties exist (never imply a bounty exists if it doesn't).

## Anti-Patterns
- Putting `security@example.com` or an unmonitored personal inbox.
- Copying GitHub's default table (`5.1.x`, `5.0.x`, `4.0.x`) verbatim onto a `v0.3.0` project.
- Promising strict SLAs ("patched within 48 hours") that a small team cannot meet.
- Leaving public bug-report templates without a redirect to `SECURITY.md`.

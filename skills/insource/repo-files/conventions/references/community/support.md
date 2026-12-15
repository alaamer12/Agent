# SUPPORT.md

## Purpose & When to Include
Routes users asking "how do I use X?" to the right help channels so the issue tracker stays focused on actionable bugs and feature work.

- **Include when:** Public projects receiving usage questions, configuration help requests, or troubleshooting threads in GitHub Issues.
- **Omit when:** Small personal repos with no external user base, or private internal repos with no external support boundary.

## Canonical Names & Placement
- Root (`SUPPORT.md`), `.github/SUPPORT.md`, or `docs/SUPPORT.md`.
- GitHub precedence: **`.github/` > root > `docs/`**. GitHub surfaces a link to `SUPPORT.md` on the "New Issue" chooser page.

## Best Practices & Standards
1. **List only live, verified channels:** GitHub Discussions, Stack Overflow tag, Discord/Matrix/Slack, mailing list, documentation URL — verify every link exists and is actually active.
2. **Draw a clear boundary between support and bugs:**
   - Support questions → Discussions / community chat / Q&A forum.
   - Reproducible bugs → GitHub Issues (link to bug report template).
   - Security vulnerabilities → `SECURITY.md` (never public support channels).
3. **State what is NOT supported honestly:** e.g., unpaid 1-on-1 debugging, EOL versions, custom third-party integrations, or commercial SLAs (unless commercial support genuinely exists).
4. **Help users ask answerable questions:** Briefly list what speeds up answers (version, OS/runtime, minimal reproduction, exact error output).
5. **Pair with `.github/ISSUE_TEMPLATE/config.yml`:** Add matching `contact_links` so users opening a new issue see the support channel directly in GitHub's UI.

## User-Owned Decisions
- Which real support channels are active and monitored.
- Whether commercial/paid support exists (and its real URL/contact).

## Anti-Patterns
- Inventing a Discord invite, Stack Overflow tag, or support email that does not exist.
- Promising response times ("we reply within 24 hours") for volunteer-run open source.
- Duplicating long FAQ/troubleshooting guides inside `SUPPORT.md` instead of linking to docs.

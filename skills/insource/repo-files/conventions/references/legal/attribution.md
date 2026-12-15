# AUTHORS / CONTRIBUTORS.md / THANKS

## Purpose & When to Include
Credits the people who created and contributed to the project — while keeping legal authorship distinct from community recognition.

- **`AUTHORS`:** Formal list of copyright-holding authors (common in GNU projects, C/C++, Python, Go, and long-lived OSS).
- **`CONTRIBUTORS.md` (or `THANKS`):** Human-friendly recognition of code, docs, design, and issue contributors.
- **Include when:** Multi-contributor open-source projects, GNU-style projects, or repos whose license headers reference "the authors listed in `AUTHORS`".
- **Omit when:** Single-author personal repos (where git history and `LICENSE` already state the author) or teams that rely solely on GitHub's Contributors graph and do not want another manually maintained list.

## Canonical Names & Placement
- Root of the repository: `AUTHORS`, `AUTHORS.md`, `CONTRIBUTORS.md`, or `THANKS`.

## Best Practices & Standards
1. **Separate legal authorship (`AUTHORS`) from general thanks (`CONTRIBUTORS.md` / `THANKS`):**
   - If source file headers say `Copyright (c) The <Project> Authors`, `AUTHORS` has legal meaning and should list copyright holders (individuals or organizations) accurately.
   - `CONTRIBUTORS.md` can credit non-code contributions (bug reports, translations, design, docs) that never appear in `git log`.
2. **Derive from Git + `.mailmap`, never from guesswork:**
   - Inspect `git shortlog -sne --all` (after configuring `.mailmap` if duplicate names/emails exist) to avoid missing or duplicating contributors.
   - Respect privacy: do not publish personal email addresses that contributors did not already commit publicly, or omit emails in `CONTRIBUTORS.md` and use names / GitHub handles instead.
3. **Decide maintenance strategy upfront:**
   - Either automate updates (e.g., `all-contributors`, release script running `git log --format='%aN' | sort -u`) or state clearly how new contributors add themselves in their PR.
4. **Order neutrally:** Alphabetical or chronological order avoids awkward ranking politics (unless the project explicitly distinguishes founders/core maintainers).

## User-Owned Decisions
- Whether to maintain an explicit file vs rely on git history/GitHub UI.
- Whether emails should be omitted for privacy.
- How non-code contributors should be credited.

## Anti-Patterns
- Creating a static `CONTRIBUTORS.md` with one name and abandoning it for years so active contributors are omitted.
- Exposing private/work emails scraped from commits without considering `.mailmap` or privacy preferences.
- Confusing `MAINTAINERS.md` (current active decision-makers) with `AUTHORS` (historical creators).

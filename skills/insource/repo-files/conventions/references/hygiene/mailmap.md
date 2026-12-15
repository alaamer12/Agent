# .mailmap

## Purpose & When to Include
Maps multiple Git author names and email addresses belonging to the same person onto one canonical identity so `git shortlog`, `git log`, `git blame`, and `CONTRIBUTORS.md` generators stay accurate.

- **Include when:** `git shortlog -sne --all` reveals duplicate identities for the same contributor (e.g., personal vs work email, GitHub `noreply` vs real email, capitalization typos) or in active multi-contributor repos.
- **Omit when:** Single-identity repos with clean git history and no duplicate entries.

## Canonical Names & Placement
- **`.mailmap` at repository root.**

## Best Practices & Standards (Git `gitmailmap(5)`)
1. **Supported mapping forms (canonical first, commit identity second):**
   - Canonical name for one email:
     `Proper Name <commit@email.xx>`
   - Canonical email for one commit email:
     `<proper@email.xx> <commit@email.xx>`
   - Canonical name + email from commit email:
     `Proper Name <proper@email.xx> <commit@email.xx>`
   - Canonical name + email from specific commit name + email:
     `Proper Name <proper@email.xx> Commit Name <commit@email.xx>`
2. **Ground strictly in real `git shortlog -sne --all`:** Never guess old emails or merge two people who merely share a first name — verify ambiguous cases with the maintainer.
3. **Privacy-conscious canonical emails:** Prefer GitHub `noreply` addresses or publicly agreed contact emails when mapping away accidental private emails.
4. **Verify after writing:** Run `git shortlog -sne --all` (or `git check-mailmap`) to confirm duplicates collapse cleanly without unintended merges.

## User-Owned Decisions (Must Ask When Ambiguous)
- Which canonical name and email a contributor prefers (especially if privacy/noreply email is involved).
- Confirming whether two similar commit identities actually belong to the same person.

## Anti-Patterns
- Creating an empty or boilerplate `.mailmap` when `git shortlog` has zero duplicates.
- Merging distinct people because their names look similar.
- Reversing the syntax (putting the old email first instead of the canonical identity first).

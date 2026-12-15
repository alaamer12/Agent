# .gitignore & .gitattributes

## Purpose & When to Include
Prevents build artifacts, secrets, and OS junk from entering version control (`.gitignore`), and ensures deterministic line endings, binary handling, diff drivers, and export behavior across operating systems (`.gitattributes`).

- **Include `.gitignore`:** Almost **every** repository.
- **Include `.gitattributes`:** Any cross-platform repo (Windows + macOS/Linux), repos with shell/batch scripts, binary assets, generated/vendored files (for clean GitHub diffs & Linguist language stats), or Git LFS.

## Canonical Names & Placement
- **`.gitignore`** at repository root (plus optional subdirectory `.gitignore` files for scoped exclusions).
- **`.gitattributes`** at repository root.

## Best Practices & Standards

### `.gitignore`
1. **Tailor to the actual stack:** Inspect manifests and directories first — include ignores only for languages, frameworks, build outputs, test caches, and secret files relevant to *this* project (e.g., `.env`, `.env.local`, `node_modules/`, `.venv/`, `__pycache__/`, `target/`, `dist/`, `.next/`).
2. **Never ignore lockfiles for applications** (`package-lock.json`, `pnpm-lock.yaml`, `bun.lock`, `uv.lock`, `poetry.lock`, `Cargo.lock` for binaries) — preserve the project's established lockfile policy.
3. **Keep personal editor/OS junk minimal** (or document global `~/.gitignore` for personal IDE files while keeping common `.DS_Store` / `Thumbs.db` if the team wants them).
4. **Secrets guard:** Ignore `.env` and local credential files while allowing `.env.example` (`!.env.example`) when used.
5. **Remember already-tracked files:** Adding a path to `.gitignore` does *not* untrack files already committed to Git — check with `git ls-files` and warn the user if tracked artifacts/secrets exist (never run destructive history rewrites without explicit instruction).

### `.gitattributes`
1. **Line-ending normalization (cross-platform safety):**
   - `* text=auto eol=lf` (normalizes text files to LF in repo and working tree).
   - Explicitly force LF on shell scripts (`*.sh text eol=lf`) and CRLF on Windows batch/cmd files (`*.bat text eol=crlf`, `*.cmd text eol=crlf`).
   - Explicitly mark binary formats (`*.png binary`, `*.pdf binary`, `*.zip binary`, `*.woff2 binary`, etc.) so Git never corrupts them with newline conversion.
2. **GitHub Linguist & diff hygiene (only when relevant):**
   - Collapse noisy generated/lock/vendored files in PR diffs: `package-lock.json linguist-generated=true`, `vendor/** linguist-vendored`.
   - Exclude non-product files from `git archive` exports using `export-ignore` (e.g., `.github export-ignore`, `.editorconfig export-ignore`) when distributing source archives.
3. **Align with `.editorconfig`:** Line-ending rules in `.gitattributes` and `.editorconfig` must agree completely.

## User-Owned Decisions
- Whether to untrack already-committed build artifacts or `.env` files.
- Whether `export-ignore` or Git LFS rules are desired.

## Anti-Patterns
- Pasting a 500-line generic "all languages + all IDEs" `.gitignore` dump.
- Putting `*.env` in `.gitignore` and accidentally ignoring `.env.example` without `!.env.example`.
- Setting `eol=crlf` on `.sh` scripts (breaks execution on Linux/CI with `$'\r': command not found`).
- Enabling `* text=auto` in an existing repo without warning that a normalization commit may touch many files.

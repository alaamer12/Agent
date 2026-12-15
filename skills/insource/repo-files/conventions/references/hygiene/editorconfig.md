# .editorconfig

## Purpose & When to Include
Enforces consistent basic whitespace, indentation, charset, and line endings across editors (VS Code, JetBrains, Zed, Neovim, Visual Studio, Sublime) before code even hits a formatter or git diff.

- **Include when:** Almost **every** repository (small, medium, or large) — cheap, zero-dependency, editor-native hygiene.
- **Omit only when:** The user explicitly declines dotfiles or the repo has a strict external generator controlling it.

## Canonical Names & Placement
- **`.editorconfig` at repository root.**

## Best Practices & Standards
1. **Always put `root = true` at the very top** so editors stop traversing parent directories and don't inherit unrelated settings from a developer's home folder.
2. **Align strictly with existing project formatters/linters:**
   - Inspect `.prettierrc*`, `eslint.config.*`, `biome.json`, `pyproject.toml` (Ruff/Black), `rustfmt.toml`, `.clang-format`, `go.mod`, etc. **before** picking `indent_style`, `indent_size`, or `max_line_length`. Never create a `.editorconfig` that fights the project's formatter!
3. **Standard safe baseline (`[*]`):**
   - `charset = utf-8`
   - `end_of_line = lf` (unless the repo is explicitly Windows-CRLF, e.g., legacy `.bat`/`.cmd` overrides)
   - `insert_final_newline = true`
   - `trim_trailing_whitespace = true`
   - `indent_style` and `indent_size` matched to the repo's dominant stack.
4. **Essential per-file overrides (add only for file types present in the repo):**
   - `Makefile` / `*.go`: `indent_style = tab` (Makefiles break with spaces!).
   - `*.md`: `trim_trailing_whitespace = false` (two trailing spaces in Markdown signify a hard line break).
   - `*.py`: `indent_style = space`, `indent_size = 4`.
   - `*.{yml,yaml,json}`: `indent_style = space`, `indent_size = 2`.
   - `*.{bat,cmd,ps1}` (Windows scripts): `end_of_line = crlf` if appropriate.

## User-Owned Decisions
- Only ask if the codebase has mixed/conflicting indentation styles and no formatter config resolves it.

## Anti-Patterns
- Omitting `root = true`.
- Setting `indent_style = space` globally without overriding `Makefile` to `tab`.
- Setting `trim_trailing_whitespace = true` without exempting `*.md`.
- Contradicting `.prettierrc` or `pyproject.toml` indentation settings.

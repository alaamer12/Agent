# NOTICE / NOTICE.txt & THIRD_PARTY_NOTICES

## Purpose & When to Include
Preserves legally required third-party attributions and Apache-2.0 §4(d) attribution notices without bloating `LICENSE`.

- **`NOTICE` (or `NOTICE.txt`) — Include when:**
  - The project forks or bundles Apache-2.0 software that already ships a `NOTICE` file (Apache-2.0 §4(d) legally requires retaining readable attribution notices from upstream `NOTICE` files).
  - The project itself is distributed under Apache-2.0 and needs a minimal top-level attribution notice.
- **`THIRD_PARTY_NOTICES.md` (or `.txt`) — Include when:**
  - The project distributes compiled binaries, desktop/mobile apps, Docker images, or bundled SDKs containing third-party dependencies whose licenses require reproducing copyright/license texts in binary distributions.
- **Omit when:** A standalone non-ASF repository has no bundled third-party code and no upstream `NOTICE` obligations.

## Canonical Names & Placement
- `NOTICE` (or `NOTICE.txt`) at **repository root**, right next to `LICENSE`.
- `THIRD_PARTY_NOTICES.md` (or `THIRD_PARTY_NOTICES.txt` / `LICENSES/`) at root or in distribution artifacts.

## Best Practices & Standards
1. **Apache-2.0 `NOTICE` minimalism (strict rule):** Per ASF guidance on Apache 2.0 §4(d), `NOTICE` is a **legal burden passed downstream** to every redistributor. Keep it strictly limited to legally required notices:
   - Never add general "thank you" lists, contributor bios, or marketing copy.
   - Never copy ASF's `"This product includes software developed at The Apache Software Foundation"` unless the software was actually developed at the ASF.
   - Never try to modify or add license restrictions inside `NOTICE` (Apache-2.0 §4(d) states `NOTICE` is informational only and cannot modify the License).
2. **Generate `THIRD_PARTY_NOTICES` from lockfiles, never by hand:**
   - Hand-written dependency license files drift on the next dependency update.
   - Prefer tooling wired into build/release scripts (e.g., `cargo-about`, `pip-licenses`, `license-checker` / `pnpm licenses list`, `go-licenses`, `FOSSA`, `REUSE`).
   - Record for each bundled dependency: package name, exact version, SPDX license ID, copyright holder, and license text (or pointer within `LICENSES/`).
3. **Preserve upstream `NOTICE` content faithfully** when vendoring or forking Apache-2.0 components, noting which bundled component each notice belongs to.

## User-Owned Decisions
- Confirming whether artifacts ship bundled dependencies (binaries/containers/bundles) vs source-only packages.
- Choosing the automated license-notice generation tool if none is configured yet.

## Anti-Patterns
- Copying Apache's boilerplate ASF attribution into a non-ASF project.
- Listing every dev-only/test-only dependency in a runtime `NOTICE` file.
- Writing a 2,000-line `THIRD_PARTY_NOTICES.md` manually from memory instead of inspecting lockfiles and vendored code.

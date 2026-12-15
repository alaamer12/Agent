# 05 - Harness Engineering: Mechanical Enforcement & Inferential Review

## 1. The 2x2 Agent Control Matrix (Fowler / Böckeler 2026)

Prose instructions alone decay under long context windows. Durable architectural integrity requires covering all four quadrants of the **Feedforward/Feedback x Computational/Inferential** matrix:

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Editing)** | `arch_harness.py map --root .` extracts a compact **Living Architecture Map** of real slices, ports, and hubs so the agent plans against ground truth. | `playbook.md` Decision Tree + **5-Line Boundary Plan Gate** + Anti-Rationalization table. |
| **Feedback (After Editing)** | `arch_harness.py check --changed-only` (+ stack-native linter + git/Claude hooks) fails the build on any graph/core breach and prints actionable fix instructions. | **Inferential Diff Review Rubric** (below) catching Capability Regression, Anemic Entities, Duplication mistakes, and Convention Divergence. |

### The Steering Loop (Turning Lessons Into Code)

Whenever the Inferential Review or a human PR catches a repeating architectural mistake:
1. Do NOT just write a longer paragraph in `SKILL.md`, `playbook.md`, or `AGENTS.md`.
2. Encode the rule into `arch-contract.json` (e.g., add a newly adopted SDK to `forbidden_externals`, tighten `max_core_file_lines`, or add a custom contract in `dependency-cruiser` / `import-linter`).
3. Prove the new sensor fails on a deliberate violation, then commit it.

---

## 2. Primary Tool: `scripts/arch_harness.py` (Zero-Dependency Python 3)

Bundled inside this skill so it works immediately in any TypeScript, JavaScript, Python, Go, Rust, C#, or Java repository without installing packages. (Rust `use` statements are extracted for scanning; deep `crate::` path resolution is not yet performed - treat Rust import-graph findings as advisory.)

### Command 1: `init` (Detect Layout & Generate `arch-contract.json`)

```bash
python scripts/arch_harness.py init --root .
# Or explicitly pick OpenAI forward-only layers:
python scripts/arch_harness.py init --root . --mode forward-layers
```

Auto-detects whether the repo uses Classic Clean layers/slices (`domain`, `application`, `adapters`, `infrastructure`) or OpenAI forward-only layers (`types`, `config`, `repo`, `service`, `runtime`, `ui` + `providers`), and writes a tailored `arch-contract.json`.

### Command 2: `map` (Extract Living Architecture Map for Feedforward Planning)

```bash
python scripts/arch_harness.py map --root .
```

Outputs a compact (<80-line) architectural map showing:
- Discovered vertical slices and layer distribution
- Existing Port / Interface / Protocol definitions available for reuse
- Top highest fan-in hub modules (so the agent knows what is already shared)
- Unmapped source folders (catches rogue `utils/` dumping grounds)

### Command 3: `check` (8 Deterministic Rules + Baseline Ratchet + Changed-Only)

```bash
# Fast local check on git-modified files (recommended during development):
python scripts/arch_harness.py check --root . --changed-only

# Full repository check (recommended in CI):
python scripts/arch_harness.py check --root .

# Brownfield baseline ratchet (fails ONLY on violations not in baseline):
python scripts/arch_harness.py check --root . --write-baseline .arch-baseline.json
python scripts/arch_harness.py check --root . --baseline .arch-baseline.json

# Machine-readable JSON output:
python scripts/arch_harness.py check --root . --json
```

**The 8 Deterministic Rules Checked Automatically:**

1. `dependency-rule-inward-only`: Monotonic layer-rank check (supports both `classic-clean` and `forward-layers` contracts).
2. `no-external-framework-in-core`: Blocks ORM, web framework, UI library, and vendor SDK imports inside Circle 1 & Circle 2 (including TS `import type` and Python `TYPE_CHECKING`).
3. `no-driving-to-driven-bypass`: Blocks Driving adapters (`http/`, `actions/`, `cli/`, `routes/`) from importing Driven persistence adapters (`db/`, `repositories/`, `sql/`) directly.
4. `no-circular-dependencies`: Canonical DFS cycle detection across internal modules.
5. `no-ambient-globals-in-core`: Detects non-deterministic/hidden runtime globals inside Core (`new Date()` with zero args, `Date.now()`, `Math.random()`, `crypto.randomUUID()`, `process.env`, `os.environ`, `os.getenv`, `datetime.now()`, `datetime.utcnow()`, `uuid.uuid4()`, `time.time()`, `cookies()`, `headers()`).
6. `no-orm-or-web-decorators-in-core`: Detects ORM/framework decorators (`@Entity`, `@Column`, `@Injectable`, `@Table`, `@app.get`, `@router.post`) and ORM base-class inheritance (`DeclarativeBase`, `models.Model`, `DbContext`) inside Core.
7. `no-transport-exceptions-in-core`: Detects HTTP/ORM exception classes (`HTTPException`, `BadRequestException`, `NotFoundException`, `PrismaClientKnownRequestError`, `SQLAlchemyError`, `IntegrityError`) thrown or caught inside Core.
8. `no-file-sprawl-in-core`: Flags Core files exceeding `max_core_file_lines` (default `350` lines) to curb AI God-module sprawl.

Every failure prints `Location`, `Rule`, `Problem`, and a concrete **`Fix`** remediation instruction written directly for the coding agent.

---

## 3. Escalation Path: Stack-Native Gates & Automatic Hooks

Use `arch_harness.py` immediately as the universal default. For permanent CI hardening in single-stack repos, adopt the stack-native gate in `assets/core/`:

- **TypeScript / JavaScript:** Copy `assets/core/dependency-cruiser.clean-arch.cjs` -> `.dependency-cruiser.cjs` and run `bunx depcruise src --config .dependency-cruiser.cjs` (with `tsPreCompilationDeps: true`).
- **Python:** Append `assets/core/import-linter.clean-arch.toml` to `pyproject.toml` and run `lint-imports` (includes `broken_contract_guidance` remediation prompts and `exhaustive = true`).
- **Go:** Combine native `internal/` visibility with `golangci-lint` `depguard` rules blocking `database/sql`, `net/http`, `gorm.io/`, and web frameworks from `**/domain/**` and `**/application/**`.
- **C# (.NET) / Java / Kotlin:** Encode layer dependency assertions directly in unit tests using `NetArchTest` / `ArchUnit` so `dotnet test` / `mvn test` enforces the Dependency Rule on every build.
- **Rust / C / C++:** Use Cargo's crate/workspace DAG plus `cargo-deny`/`cargo-machete` or module-visibility rules (`pub(crate)`), and for C/C++ a lightweight import/include-graph check (e.g. `include-what-you-use`, `cppcheck --enable=all`, or a small script over `#include` edges) enforcing the same inward-only rule. For stacks without a listed tool, `arch_harness.py` remains the universal gate - these are convenience reinforcements, not requirements.

### Zero-Forgetfulness Hooks (`assets/core/hooks/`)

Because agents can forget to run manual CLI checks during long sessions, wire automatic execution:

- **Claude Code / Agent Hook:** Adapt `assets/core/hooks/claude-posttooluse-hook.json` so every file write automatically runs `arch_harness.py check --changed-only` and feeds violations right back into the agent loop.
- **Git Pre-Commit Hook:** Copy `assets/core/hooks/pre-commit-arch-check.py` to `.git/hooks/pre-commit` (or register it in `pre-commit` / `husky`).

---

## 4. Inferential Sensor: Semantic Diff Review Rubric

Run this 4-point checklist on `git diff` after the computational gate passes. Static AST tools cannot verify these reliably:

1. **Capability Preservation Check (Anti-Regression):**
   - List every authorization guard, input check, idempotency check, transaction boundary, retry, and error status mapping that existed before the change.
   - Verify every single one still exists in its proper circle after the change.
2. **Domain Richness Check (Anti-Anemic & Anti-Pass-Through):**
   - Does every new Circle 1 Entity/Value Object reject at least one illegal state or compute a real domain decision?
   - Does every new Circle 2 Use Case orchestrate real application policy (not a 1-line pass-through for a pure read query)?
3. **Duplication & Membrane Check:**
   - Did we avoid copying any business rule that already exists in `arch_harness.py map` (True Duplication)?
   - Did we keep DB row models, Domain Entities, and Public API responses decoupled (Accidental Duplication)?
   - Did we avoid pointless DTO cloning *within* Circle 1-2?
4. **Convention & Two-Speed Calibration Check:**
   - Did we invert volatile external dependencies behind domain-named Ports while avoiding single-implementation `IFoo` interfaces on pure internal helpers?
   - Does naming, error handling (`Result` vs. typed Domain Errors), and folder placement match the rest of the repository?

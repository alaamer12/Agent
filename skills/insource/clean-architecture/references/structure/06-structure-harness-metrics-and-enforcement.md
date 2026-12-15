# 06 - Structure Harness CLI, Component Metrics, Native Tools & Inferential Rubric

## 1. The 2x2 Structural Control Matrix

| Timing \ Mechanism | **Computational (Deterministic, Fast, CPU)** | **Inferential (Semantic, LLM-Driven)** |
| :--- | :--- | :--- |
| **Feedforward (Before Structural Edits)** | `structure_harness.py map --root .` + `structure_harness.py metrics --root .` (Screaming Score, Facades, Component Graph, $I / A / D$ table, SDP edges, single-consumer shared warnings). | `playbook.md` Decision Tree + **5-Line Structure & Coupling Plan Gate** + Anti-Rationalization Table. |
| **Feedback (After Structural Edits)** | `structure_harness.py check --changed-only` (**12 rules**) + Compiler visibility (`internal/`, `pub(crate)`, `exports`) + Sheriff / Tach / Spring Modulith / ArchUnit + Git/Claude Hooks. | **6-Point Inferential Structural Review Rubric** (Screaming Newcomer Test, Actor SRP Split, Volatility Check on Low-$I$/Low-$A$, CCP Change Coupling, Plugin Deletion Immunity, Compiler Visibility). |

---

## 2. Primary Tool: `scripts/structure_harness.py` (V2 - Zero-Dependency Python 3)

Works out of the box across TypeScript/JavaScript, Python (`ast`), Go, Rust, C#, and Java.

### Subcommand 1: `map` (Living Component & Encapsulation Map)

```bash
python scripts/structure_harness.py map --root .
```

Prints Screaming Score, every business component + its Public Facade + Dowalil public/total file visibility ratio, the coarse Component Dependency Graph, and Single-Consumer `shared/` warnings (CRP).

### Subcommand 2: `metrics` (Robert C. Martin Part IV Quantitative Metrics)

```bash
python scripts/structure_harness.py metrics --root .
# Machine-readable JSON for CI trend tracking (plotting D over releases!):
python scripts/structure_harness.py metrics --root . --json
```

Computes for every component:
- `Fan-in` ($C_a$), `Fan-out` ($C_e$), and **Instability** $I = \frac{C_e}{C_a + C_e}$
- `Na` (polyglot abstract contracts), `Nc` (total types/units), and **Abstractness** $A = \frac{N_a}{N_c}$
- **Distance from Main Sequence** $D = |A + I - 1|$ + **Mean $D$ & StdDev $\sigma$** across the codebase
- **Zone classification** (`Main Sequence`, `Zone of Pain`, `Zone of Uselessness`, `Non-Volatile Leaf (exempt)`)
- **SDP Edge Audit:** Lists every directed cross-component edge $X \to Y$ violating $I(X) \ge I(Y)$

### Subcommand 3: `check` (12 Deterministic Structural, Cohesion & Coupling Rules)

```bash
python scripts/structure_harness.py check --root . --changed-only
# Brownfield baseline ratcheting:
python scripts/structure_harness.py check --root . --write-baseline .structure-baseline.json
python scripts/structure_harness.py check --root . --baseline .structure-baseline.json
```

Enforces all **12 rules**:
1. `no-tech-bucket-screaming-violation` (Ch. 21)
2. `no-rogue-dumping-ground` (Ch. 13 CRP)
3. `no-deep-cross-component-import` (Ch. 34 Encapsulation)
4. `no-wildcard-barrel-reexport` (`export *` / `import *`)
5. `no-intra-component-barrel-import` (no self-importing own facade)
6. `no-peripherique-bypass` (Ch. 34 Web -> DB bypass)
7. `no-plugin-inversion-leak` (Ch. 17 Core -> Plugin leak)
8. `no-over-exported-component-surface` (Ch. 34 Organization != Encapsulation + leaky facade)
9. `no-cross-component-cycles` (Ch. 14 **ADP**)
10. `no-sdp-instability-inversion` (Ch. 14 **SDP**: stable component depending on significantly more unstable component)
11. `no-zone-of-uselessness` (Ch. 14 **SAP**: high-$A$, high-$I$ / zero-dependent dead abstraction slop)
12. `no-volatile-zone-of-pain` (Ch. 14 **SAP**: concrete high-fan-in component outside non-volatile `shared/kernel`)

---

## 3. Stack-Native Reinforcement & Hooks (`assets/structure/`)

- **TypeScript:** `assets/structure/sheriff.clean-arch.config.ts` (Softarc Sheriff module encapsulation + tag rules) + `package.json` `"exports"` in monorepos.
- **Python:** `assets/structure/tach.clean-arch.toml` (Rust-powered Gauge Tach strict interfaces) + `ArchUnitPython` for $I/A/D$ metrics in pytest.
- **Java / Kotlin:** `assets/structure/spring-modulith-verify.java` + `assets/structure/archunit-component-metrics.java` (built-in Robert C. Martin $I/A/D$ + Herbert Dowalil Visibility + `FreezingArchRule`!).
- **Automatic Hooks:** `assets/structure/hooks/claude-posttooluse-structure-hook.json` and `assets/structure/hooks/pre-commit-structure-check.sh`.

---

## 4. Inferential Sensor: 6-Point Semantic Structure & Component Rubric

Run after `structure_harness.py check` exits `0`:

1. **5-Second Screaming Test (Ch. 21):** Does `src/` immediately reveal the product's business capabilities without opening a file?
2. **Actor SRP Split Check (Ch. 7):** Could two different business actors (e.g., Finance vs. HR, Buyer vs. Admin) collide inside the same module or shared helper?
3. **CCP Change-Coupling Check (Ch. 13):** Did this feature require editing files across 4+ components (shotgun change), or did it stay cleanly localized to 1 component?
4. **Volatility Calibration Check (Ch. 14):** If `metrics` flagged any low-$I$/low-$A$ component, check `git log` - is it truly non-volatile leaf data (safe) or frequently edited concrete code (Zone of Pain -> refactor!)?
5. **Plugin Deletion Immunity Test (Ch. 17):** If we delete any optional plugin or delivery shell, does Core still compile and pass Ring 1/2 tests untouched?
6. **Compiler Visibility Check (Ch. 34):** Are internal implementations genuinely hidden with native language visibility (`internal/`, `pub(crate)`, package-private, `exports`), not just placed in folders?

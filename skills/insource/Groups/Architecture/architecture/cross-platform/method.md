# Cross-Platform Architecture Pillar

## 1. Overview & Philosophy

The **cross-platform** pillar keeps one codebase honest across operating systems and form factors.
It replaces conditional soup with explicit axes: platform concepts are modeled separately from
platform components, shared views compose through View Barrels, filenames carry one axis each, and
capability differences are expressed as contracts rather than the lowest common denominator. The
goal is not "runs everywhere"; it is "behaves natively on each target without the shared layer
knowing how".

The pillar's doctrine:

- **Platform divergence is an axis, not a branch.** `#if`, runtime platform checks, and platform
  idioms scattered through shared code are coupling; isolate the axis in a named file or layer.
- **One axis per filename.** A name that compounds platform + channel + region is a defect no
  matter how convenient it looks (the Single-Axis Filename Law).
- **View Barrels are the composition boundary.** Shared layout and view models compose platform
  widgets through a barrel; they never import platform components directly.
- **Concepts and components are different problems.** The same widget shape (a button) is a
  PlatformComponent; a flow whose architecture differs per platform (navigation, background work)
  is a PlatformConcept and needs its own abstraction.
- **Escalate isolation only when forced.** Three levels: single-axis directory split, two-axis
  coexistence, full layered resolution. Name the level; do not build level 3 for a level 1 problem.
- **Capabilities are contracts.** Asymmetric hardware and platform features use
  `PlatformCapability<T>` with a declared fallback and degradation rule, not a `try` around a call.
- **Desktop is not stretched mobile.** Window architecture, pointer/hover, keyboard accelerators,
  and native menus are first-class requirements on that axis.
- **Multi-instance identity is explicit.** App identity, data directory, registry entries, and
  sandboxing are designed for side-by-side coexistence, not left to chance.
- **Boundary with seams:** axis *naming and dispatch* lives here; who may *know* the platform SDK
  is a seams decision. A View Barrel is a framework seam whose vendor knowledge is sealed behind it.

**Owns:** platform and form-factor axes, View Barrels, PlatformComponents vs PlatformConcepts,
platform capability contracts, filename and directory law, escalation levels, desktop-native
behavior, side-by-side identity and sandboxing, parity audits.

**Does NOT own:** vendor containment and import walls (`seams/`), visual/interaction contracts
(`ui/`), test lanes for platform-specific tests (`testing/`), enforcement gates
(`gates/`), language conventions (`language/`).

## 2. Directory Structure & Assets

```text
cross-platform/
├── method.md                                                  # This file: doctrine and workflow
├── references/
│   ├── 01-ui-mechanics-and-platform-concepts.md               # Dichotomy, View Barrels, build-time vs runtime
│   ├── 02-desktop-native-feel-and-responsiveness.md           # Windowing, pointer, keyboard, menus
│   ├── 03-anti-coupling-remedies-and-patterns.md              # Anti-pattern catalog and remedies
│   ├── 04-asymmetric-capabilities-and-tokens.md               # PlatformCapability<T>, fallbacks
│   ├── 05-three-tier-unit-hierarchy-and-units-md.md           # Unit lineage and UNITS.md governance
│   ├── 06-multi-axis-isolation-and-escalation-levels.md       # Axes, filename law, 3-level ladder
│   ├── 07-capability-vs-policy-separation.md                  # Dependency direction and policy boundary
│   ├── 08-side-by-side-identity-and-sandboxing.md             # Multi-instance coexistence
│   ├── 09-polyglot-ecosystems-matrix.md                       # Toolchain matrices per ecosystem
│   └── 10-scout-verification-and-parity-audits.md             # Dual-scout verification doctrine
├── specs/
│   └── layer-boundary-audit-spec.md                           # Audit script specification
├── assets/
│   └── templates/
│       ├── cross-platform-conventions-template.md             # Binding document template
│       ├── multi-axis-isolation-plan-template.md              # Axes, escalation, coexistence checklist
│       ├── platform-capability-contract-template.md           # Capability contract per language
│       └── view-barrel-template.md                            # Barrel structure and implementation
└── examples/
    ├── classification-drill-cases.md                          # Standard and edge classification drills
    ├── multi-axis-layer-resolution-walkthrough.md             # Resolution trace and conflict handling
    ├── polyglot-full-walkthrough.md                           # Checkout flow across four stacks
    └── worked-cross-platform-trees.md                         # Trees for escalation levels 1-3
```

## 3. Workflow & Conversational Discovery

When the parent `architecture` skill routes to this pillar:

1. **Pre-Analysis:** Inventory target operating systems and form factors, the UI framework(s),
   project layout, current `#if`/runtime platform checks, native modules, and any platform-specific
   directories. Detect accidental multi-axis names early.
2. **Contextual Interview:** Ask Step 6 of
   [`../references/discovery-interview.md`](../references/discovery-interview.md): which targets and
   form factors are confirmed, which axes vary (platform, channel, region, form factor), whether
   View Barrels and the zero-`#if` rule should bind, and which capabilities are asymmetric.
3. **Live Web Research:** Verify the framework's current platform mechanism:
   `"<framework> <version> platform-specific code"`, `"<framework> view barrel pattern"`,
   `"KMP expect actual <version>"`, `"MAUI handler architecture <version>"`,
   `"<platform> sandbox app identity"`.
4. **Design in Order:** Axes inventory → escalation level → View Barrel placement →
   PlatformComponent vs PlatformConcept classification → capability contracts and fallbacks →
   identity/sandbox rules → filename and directory law.
5. **Author Specification:** Draft `<docs>/architecture/cross-platform-architecture.md` (or the
   agreed docs root) using
   [`assets/templates/cross-platform-conventions-template.md`](assets/templates/cross-platform-conventions-template.md)
   and, when multiple axes coexist,
   [`assets/templates/multi-axis-isolation-plan-template.md`](assets/templates/multi-axis-isolation-plan-template.md).
   Add capability contracts from
   [`assets/templates/platform-capability-contract-template.md`](assets/templates/platform-capability-contract-template.md)
   and barrel shapes from [`assets/templates/view-barrel-template.md`](assets/templates/view-barrel-template.md).
6. **Audit and Hand Off:** Turn [`specs/layer-boundary-audit-spec.md`](specs/layer-boundary-audit-spec.md)
   into the project's boundary check, run the dual-scout parity audit from
   [`references/10-scout-verification-and-parity-audits.md`](references/10-scout-verification-and-parity-audits.md),
   hand SDK-knowledge questions to `seams/`, and register audit rules in `gates/`.

## 4. Escalation Levels

| Level | Shape | Use when | Cost |
|---|---|---|---|
| 1 | One axis directory (e.g. `platform/android/`) | Standard mobile/desktop split | Lowest; default |
| 2 | Two orthogonal axes coexist (e.g. platform × channel) | Distribution or region changes behavior independently | Filename law and dispatch must be explicit |
| 3 | Layered resolution with precedence rules | Enterprise multi-axis, side-by-side instances | Highest; justify it in writing |

A compound filename such as `auth.android.playstore.ts` is a level-2 violation even when the code
works: it hides two decisions in one name and makes the resolution order unknowable.

## 5. Route Map

| File | Read when |
|---|---|
| [`references/01-ui-mechanics-and-platform-concepts.md`](references/01-ui-mechanics-and-platform-concepts.md) | Deciding PlatformComponent vs PlatformConcept, or designing a View Barrel |
| [`references/02-desktop-native-feel-and-responsiveness.md`](references/02-desktop-native-feel-and-responsiveness.md) | The target includes desktop: windows, pointer, keyboard, menus |
| [`references/03-anti-coupling-remedies-and-patterns.md`](references/03-anti-coupling-remedies-and-patterns.md) | Shared code already leaks platform idioms |
| [`references/04-asymmetric-capabilities-and-tokens.md`](references/04-asymmetric-capabilities-and-tokens.md) | A capability exists on some targets but not others |
| [`references/05-three-tier-unit-hierarchy-and-units-md.md`](references/05-three-tier-unit-hierarchy-and-units-md.md) | Classifying units or updating UNITS.md |
| [`references/06-multi-axis-isolation-and-escalation-levels.md`](references/06-multi-axis-isolation-and-escalation-levels.md) | Choosing the escalation level and enforcing the filename law |
| [`references/07-capability-vs-policy-separation.md`](references/07-capability-vs-policy-separation.md) | Dependency direction or policy-shaped platform behavior is in question |
| [`references/08-side-by-side-identity-and-sandboxing.md`](references/08-side-by-side-identity-and-sandboxing.md) | Multiple instances or editions must coexist |
| [`references/09-polyglot-ecosystems-matrix.md`](references/09-polyglot-ecosystems-matrix.md) | Mapping the rules to a specific ecosystem |
| [`references/10-scout-verification-and-parity-audits.md`](references/10-scout-verification-and-parity-audits.md) | Verifying leakage and abstraction parity |
| [`specs/layer-boundary-audit-spec.md`](specs/layer-boundary-audit-spec.md) | Generating the boundary audit script |
| [`examples/worked-cross-platform-trees.md`](examples/worked-cross-platform-trees.md) | A concrete tree for levels 1-3 would help |
| [`examples/classification-drill-cases.md`](examples/classification-drill-cases.md) | The case is a hybrid device or a compound-axis name |

## 6. Cross-Pillar Reconciliation

- **`seams/`** — View Barrels are framework seams; the seam decides who may know the platform SDK.
  Axis naming and dispatch stay here; vendor sealing stays there.
- **`ui/`** — visual contracts stay platform-neutral in the shared layer; platform overrides live
  on their axis without changing the shared contract.
- **`language/`** — platform types use the same typing tiers; capability contracts are typed, not
  stringly dispatched.
- **`testing/`** — platform-specific tests run in declared lanes; parity checks are part of the
  test architecture, not an afterthought.
- **`gates/`** — the filename scan, dependency-direction check, and leak audit each need a gate row
  or an explicit advisory marker.
- **`plugin/`** — extension points are subject to the same axis and identity rules; a plugin may
  not reintroduce platform branches into shared code.

## 7. Evidence Standard

The evidence is structural: the axis inventory, the escalation level in writing, the directory
trees per level, a filename scan with zero compound-axis hits, the dependency-direction report, the
dual-scout leak and parity counts, and the boundary audit's planted violations firing. A
cross-platform document that promises "no platform code in shared views" without the scan output and
a fired fixture is describing a preference, not an architecture.

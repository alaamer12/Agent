# Composition with Runtime Feature Flags (`/ff`)

`fc` and `ff` solve **orthogonal problems** and compose cleanly without conflating structural reality with operational control:

| Dimension | `fc` (Feature Capability) | `ff` (Feature Flag) |
|---|---|---|
| **Question answered** | Can this provider / platform *inherently* support this capability? | Should this capability/surface be *enabled right now* for this deployment/cohort/OS? |
| **Changes when** | Provider APIs change or new sources are onboarded (slow/structural) | Releases ramp up, incidents trigger kill switches, or experiments run (operational) |
| **Default when absent** | `Unsupported` (fail-closed) or explicit ancestor inheritance | Deliberate safe default per flag type (`off` for new feature, `on` for kill switch) |
| **Persistence / Registry** | Immutable provider manifest + code/schema bindings | `FeatureFlags` registry + runtime overrides + dossier per closed feature |

---

## Evaluation Order (Chokepoint Rule)

Never let consumers evaluate raw `ff` flags independently of `fc` when a feature depends on both — compose them **once** inside the capability evaluator:

```text
EffectiveAvailability(source, capabilityPath, flagContext):
  1. Resolve optional runtime feature flag mapped to capabilityPath (if any):
       If FlagEvaluator.IsEnabled(mappedFlag, surface/context) == false:
         return Unsupported("Disabled by operational feature flag")
  2. Otherwise evaluate structural capability from source's manifest (+ ancestor rules):
       return ManifestResult(source, capabilityPath)
```

### Why This Ordering Matters
1. **Kill switch wins instantaneously:** Turning a flag `OFF` turns coverage `Unavailable` across *all* sources uniformly — zero per-source conditional hacks needed.
2. **Structural truth stays pure:** Source manifests stay immutable declarations of platform capability rather than mutating based on env vars or `preferences`.
3. **Zero leaky states:** UI components and API endpoints ask one evaluator one question and handle `Unavailable` identically whether caused by a missing platform feature or a tripped kill switch.

### Boundary Rule
Only map **operational toggles** (e.g., an experimental scoring pipeline, an analytics chart card behind canary rollout, an optional enrichment pass) to `ff`. Never wrap an immutable platform limitation (e.g., "Provider B has no itemized tax breakdown") as a feature flag.

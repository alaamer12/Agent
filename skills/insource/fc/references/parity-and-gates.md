# Derived Parity Matrices & Mechanical Gates

Documentation parity tables rot within days of a schema or provider change. Under `fc`, parity is **computed from live manifests**, and architectural invariants are enforced by **automated source scans** on every build/PR.

---

## 1. Generated Parity Matrix (`BuildParityReport`)

Instead of editing a Markdown feature matrix by hand:
1. Maintain an authoritative baseline list of known capability definitions (paths, descriptions/label keys, default artifact expectations).
2. Iterate across **all registered sources** (`SourceRegistry.All`) and evaluate every capability path.
3. Produce a structured `ParityReport`:
   - Rows: capability paths (grouped or flat, preserving arbitrary tree order)
   - Columns: one per registered provider, holding `(Availability, Reason, BoundArtifacts)` plus an aggregate cross-source coverage summary
4. Consumers (diagnostics dashboard, CI artifact generator, PR summary script) render directly from `ParityReport`.

Adding a 3rd, 4th, or 5th provider automatically adds its column to every parity report without updating docs manually.

---

## 2. Five Mechanical Gates (Zero-Trust Verification)

In CI or unit test harnesses, implement source scans with a **minimum scanned-file floor** (`scanned >= N` so an empty directory glob never passes silently):

| Gate | What it catches | Fail condition |
|---|---|---|
| **No provider-ID literals in shared code** | `if (source == "vendor_a")` creeping back into UI/API/shared services | Any registered `SourceId.Value` appearing as a string literal in shared dirs (excluding source-specific folders, composition roots, and explicitly marked compatibility shims) |
| **Artifact binding verification** | Capability claiming `Supported` while pointing to a renamed/deleted DB column or endpoint | Any `SchemaColumnRef` / API binding on a declaration that does not exist in live schema/API metadata |
| **Mandatory reason on degraded nodes** | Silent `Unsupported` / `Partial` entries with blank explanations | Any non-`Supported` declaration with empty/whitespace `Reason` |
| **Lexicon & LabelKey completeness** | Missing translations or raw `cap.xyz` keys showing in UI | Any `SemanticTerm` or declared `LabelKey` resolving blank or equal to its raw key in shipped languages |
| **Zero inline locale literals in Core/Shared** | Hardcoded UI phrases inside capability catalogs or evaluators | Non-key display literals outside designated language pack files |

Keep parity/gate errors actionable: print the offending file path, line number, provider ID, or missing key directly in test failure messages.

# Migrating Legacy Business Docs Into `steering-perception`

> Rules and mapping table for extracting business understanding from legacy docs without rewriting or losing originals. See [`index.md`](index.md).

## Migration Rules

1. **Preserve originals:** Retain legacy sources in place or in a declared archive folder; never silently destroy source material.
2. **Split by passage:** Evaluate mixed documents paragraph by paragraph ([`placement.md`](placement.md)). Hand technical/structural passages out to `steering-topology`, `steering-tech`, or Specialist Lenses.
3. **Expose conflicts openly:** If two legacy docs contradict each other, record both with sources and block settlement until the user resolves the conflict.
4. **Account for every passage:** Maintain a source-to-destination mapping table during migration so nothing drops silently.
5. **Minimalist shared scope:** Apply the [Universal Scope Test](layout.md#universal-scope-test) before putting any migrated passage in `shared/`.
6. **Structured markers only:** Unanswered gaps discovered during migration use `Pending (Drafting)` ([`conventions.md`](conventions.md)).

## Starting Map

| Legacy Passage Content | Target Folder | Rationale |
|---|---|---|
| Product purpose, audience summary, business objectives | `<area>/product/` | Core offering overview |
| Entities, roles, lifecycle states, domain relationships | `<area>/domain/` | Nouns and ontology |
| Platform-wide system behaviors and calculations | `<area>/capabilities/` | Cross-feature system verbs |
| Business constraints, entitlements, authority limits | `<area>/policy/` | Modal rules (`must`/`may`/`only`) |
| Stack, topology, runtime doctrine, playbooks | Outside perception | Route to `steering-tech` / `steering-topology` / Specialist Lenses |

*(Substitute `shared` for `<area>` only when the Universal Scope Test passes.)*

# Viber Documentation Topology & Pattern-First Structure Authoring

> Governs **where documentation lives** alongside repository codebase tiers under Viber v2, plus pattern-first tree authoring rules inherited from `steering`. Owns all structural layouts so `steering-tech/` stays tree-free.

---

## 1. Two Viber Documentation Topologies

Confirm the documentation topology explicitly (recorded under `## Viber` in `AGENTS.md`):

| Topology Mode | Best For | Concrete Specs Path | Shared Underscore Owners (`_*`) |
|---|---|---|---|
| **`project-driven`** *(default)* | Small to large interconnected projects | `<docs-root>/<lens>/<area>/<item>.md` | `<docs-root>/<lens>/_*` |
| **`feature-driven`** *(enterprise)* | Systems with many semi-autonomous features | `<docs-root>/features/<feature>/<lens>/<item>.md` | Local in `features/<feature>/<lens>/_*`; **mandatory promotion** to `<docs-root>/_shared/<lens>/_*` when a 2nd feature uses it. |

### Mandatory Shared-Root Promotion Law (`feature-driven` Mode)
- An underscore owner (`_inputs/`, `_metrics/`, `_algorithms/`, `_invariants/`, `_fixtures/`, `_seams/`, `_layouts/`, `_guards/`, `_conventions.md`, `_states.md`) may start inside `features/<A>/<lens>/` while only Feature A needs it.
- **The moment Feature B references it, promote it to `<docs-root>/_shared/<lens>/_*`** and link both features up via YAML frontmatter `uses:`.
- Copy-pasting an underscore primitive across two feature folders is strictly forbidden.

---

## 2. Backbone Placement & Cross-Layer Boundaries

Inside `<docs-root>/`, `steering-topology` coordinates with the other two Backbone skills without overlap:

```text
<docs-root>/
├── index.md                      # Root map of backbone + active specialist lenses
├── steering-perception/          # Business understanding (product, domain, capabilities, policy)
├── steering-topology/            # Codebase root/tier topology ADR + docs topology + boundary contracts
├── steering-tech/                # Thin runtime stack, steering function folder, concise doctrine, playbooks ONLY
└── <specialist-lenses...>        # pages/, analysis/, testing/, ... (or under features/ + _shared/)
```

- **Hard Separation:** Never place directory trees or `structure/` folders inside `steering-tech/`.
- Every folder under `<docs-root>/steering-topology/` keeps an updated `index.md` (never `README.md`).

---

## 3. Pattern-First Structure Authoring Rule

When documenting any codebase or docs directory tree inside `steering-topology`:

1. **Label tree authority explicitly:** Mark every tree as an **Observed current snapshot**, **Approved target**, or **Illustrative example** — never treat example paths as rigid mandates.
2. **Mark open vs. closed groups cleanly:**
   - Growable groups use `...` (or `…`) paired with a compact membership/extension rule explaining how the next item joins.
   - True closed sets (taxonomy roots, security boundaries, fixed contract layers) remain closed with no ellipsis.
3. **Never freeze old inventories:** Describe placement rules rather than relying on manually enumerated snapshots that rot on the next commit.

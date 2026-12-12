# Anti-patterns

Each one is a real way these files fail, with the symptom that reveals it and the repair. Review a draft
against this list before showing it; most of it is a reading pass, not a tool.

| Anti-pattern | Symptom in the file | Why it hurts | Repair |
|---|---|---|---|
| **Cross-section restatement** | the same fact written in two sections (or a section re-deriving a doc's procedure) | two copies agree today and disagree after the first edit - the drift the maintenance duty cannot see, because both places were "updated" | **one owner per fact**: the owner holds the rule, everyone else writes a brief plus a pointer ("see section 3", "Read: `<docs>/versioning.md`") | | **Encyclopedia drift** | sections explaining how the sync engine / diff algorithm / auth flow works | the file is loaded every session and now competes with the docs it should point to; it will be wrong first | one-line pointer + the duty to read it |
| **Invented defaults** | a package manager, env strategy, or branch rule with no evidence and no marking | the agent enforces a rule the user never chose, and the user cannot tell it apart from one they chose | disclose immediately; use `(inferred from X)` for evidence-backed inference or a structured `Pending (Drafting)` marker after explicit deferral |
| **Missing negative scope** | "read `v1/`" with no statement about `v2/` | reading is not permission - the agent adopts future requirements as current truth | the excluded column in the active-context table |
| **Directory as context** | "read everything in `docs/`" | 40 documents, none of them actually consulted; the agent skims and proceeds | list the specific files that govern decisions |
| **Index mistaken for content** | a table pointing only at READMEs, with no "follow the links" rule | the agent reads a summary and believes it read the spec | state that indexes are routers |
| **Block fork** | the subagent block edited by hand, body untouched (or vice versa) | every subagent inherits a different rulebook from the repo | regenerate the block from the body; lint clause-by-clause |
| **Mandated option list** | "use one of: Redux, Zustand, Jotai" with no escape hatch | closes the option space the user did not intend to close | bracket notation or "e.g." - options as examples |
| **Unrouted prohibition** | "do not edit `.env`" with no permitted route | the agent stalls or invents a route | prohibition + route + where the route is documented |
| **Vague obligation** | "write clean code", "be careful", "follow best practices" | unfalsifiable, so unenforced, and it wastes attention every session | either a concrete rule or delete it |
| **Off-mode phrasing** | obligations written in a register the chosen writing mode does not name (descriptive lines under imperative, commands under descriptive) | the mode is a rule like any other; drift makes the file read as two rulebooks and blurs every obligation's force | rephrase the drifted lines in the chosen mode; `[mixed]` must name which sections carry which |
| **Silent deletion during merge** | an old rule vanishes with no report line | the rule was probably added after an incident; it comes back as the same incident | the map table, and a report of anything dropped |
| **Dead references** | paths that do not resolve | trains the agent to ignore the file, and the gap stays invisible | run the link check; report missing targets with an owner |
| **Over-reach into other skills' work** | agents-md creates `docs/UNITS.md` (units-md owns that file) or a `.repertoire/agents/` folder to make its pointers valid | a stub implies a capability that does not exist, and the ownership of the real thing gets muddied | report the gap; write only `AGENTS.md` |
| **Unbounded fan-out** | `x->2x->4x->8x` with no worker cap, no failure rule | cost surprises and a silent redo of failed leaves | depth cap + total-worker cap + failure reporting |
| **Parallel-write amnesia** | delegation rules never mention file ownership | two subagents append to the same lockfile/generated file and produce a corrupt merge | disjoint `SCOPE` per agent, sequencing for shared files |
| **Unsynced twins** | one meaning lives in several writable homes (two SDKs of one feature, a doc pair, version declaration sites) and only one home gets edited | the untouched home silently keeps the OLD rule - and because each home legitimately phrases per its idiom, the diff never looks suspicious | declare the homes as a sync block (section 19): one table per block, location + line anchor + what each carries; the same-change duty routes every edit to that block's meaning |
| **Report overwrite by default** | reports keyed by role name with no collision policy | the second run deletes the first run's evidence, and audits lose their trail | decide the filename pattern explicitly in section 6 |
| **Unmanaged rulebook growth** | the file grows a new section per incident, or absorbs technical docs | compliance dilutes: when everything is mandatory nothing is - and a long inline rulebook is paid every turn | either extract detail to `rules/...` (with the user's agreement) or keep it inline deliberately; size is advisory, not a lint failure |
| **Unwieldy section** | the whole file is short but section 3 has run to 80 lines | that section may be documentation wearing a rule's clothes - paid every session, needed occasionally | if the user chose inline, keep it navigable; otherwise extract to a doc + `Read:` pointer |
| **Stale active scope** | file still says `V1` while the project is on `V3` | every session starts in the wrong context, including every subagent | add the update duty as a rule; keep the table diff-visible at the top of section 2 |
| **Harness leakage** | machine- or tool-specific quirks written as project rules | teammates on other setups get nonsense constraints | split project rules (shared file) from machine rules (local file) |
| **Documentation of the agent's own tooling** | long explanations of how the CLI reads instruction files | the agent does not need the mechanism, and the facts change | a pointer, or drop it |
| **Aspirational tooling** | "run the visual regression suite to verify" when no such suite exists | the agent tries to invoke a capability that isn't there and reports a false verification | record only what the project actually has |
| **Unasked dimension (overlooking)** | one version rule, one path table - while the app actually ships per-user AND machine-wide editions, or schema migrations carry a lineage the app version never mentions | the rulebook is internally consistent and externally wrong; the failure surfaces mid-task, when the missing dimension's rules fight the written ones | run the hidden-dimensions probe per settled concern ([`02`](02-interview-guide.md)); record plausible-but-absent dimensions as "confirmed absent" |
| **Speculative dimension (overengineering)** | a REACH row, sync table, or `rules/` file for a split the project does not have ("channels" configured for a product that ships one binary) | every session pays attention to a distinction that never fires, and the phantom structure invites agents to act as if the dimension is real | probe with evidence, write only what the repo or user confirms, delete the rest - an unasked real dimension and an invented one are the same defect, mirrored |

## The meta-failure

A rulebook that *looks* complete. Pending items hidden by plausible filler, dead references that read as
routes, a subagent block that disagrees with the body, and no way for the reader to tell which parts were
decided. The honest file is shorter, has a numbered pending list, and reports exactly what it does not yet
know - that is the difference between an artifact and a performance.

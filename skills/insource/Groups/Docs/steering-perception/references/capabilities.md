# capabilities

> Defines `capabilities/`: what the system provides or does across features at the business level. Lives in `steering-perception/`; see [`index.md`](index.md).

**Scope rule.** Default to `<area>/capabilities/`; use `shared/capabilities/` only after the [Universal Scope Test](layout.md#universal-scope-test) passes. Area files link to shared facts and write only their local delta.

**Holds.** Business-level functional capabilities: what the system does, calculates, or provides across features and surfaces (sentence shape: *"The system does X"* or *"The console provides Y"*). Core platform capabilities that remain true across tech rewrites belong here.

**Shape.** Topic-named Markdown files describing system actions (e.g., `virtual-trading.md`, `periodic-sync.md`, `cms-authoring.md`).

**Does not hold.**
- Business rules about what is allowed, forbidden, or who decides ([`policy.md`](policy.md)).
- Conceptual entities, roles, and states ([`domain.md`](domain.md)).
- Technical runtime mechanisms, caching, or protocol details (belongs in `steering-tech/`'s steering function folder).
- Single-feature implementation mechanics (belongs in feature docs outside perception).

**The test.** System verbs.
- *Capabilities vs. Policy:* "The system updates standings roughly once per minute" is `capabilities`. "Users cannot trade while standings recalculate" is `policy`.
- *Capabilities vs. Domain:* Competition states (`open`, `active`, `concluded`) belong in `domain`. The transition that closes a competition on its end date belongs in `capabilities`.

**Example (`<area>/capabilities/virtual-portfolio.md`).**
"Every user account starts with an initial virtual cash balance and can allocate funds across listed external assets. The system calculates holding valuations and net profit/loss based on periodic price feeds received from the data provider."

**Example (`admin/capabilities/cms-controls.md`).**
"The operator console allows administrators to author, update, and publish interface strings, educational questions, and level thresholds dynamically without requiring application deployments."

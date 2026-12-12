## General skills stay polyglot (`single-language`)

A skill that declares `specialized: none` promises its method works across technologies — the [polyglot](../Groups/Tooling/polyglot/SKILL.md) skill owns the authoring doctrine. `manager.py lint` checks the promise mechanically: it parses every fenced code block in the skill's own documents, classifies the language named on each fence into a paradigm family, and warns when **all** labeled code blocks land in a single family.

```text
all 17 labeled code blocks are shell while the skill declares specialized: none;
add polyglot examples across paradigm families or declare the technology
binding (see the polyglot skill)
```

### What counts as a code block

- Fenced blocks (```` ``` ```` or `~~~`) whose info string names a language in the detector's family table: `typescript`, `javascript`, `python`, `go`, `rust`, `java`, `kotlin`, `csharp`, `fsharp`, `cpp`, `c`, `ruby`, `php`, `swift`, `dart`, `scala`, `elixir`, `lua`, `r`, `julia`, `haskell`, `perl`, `groovy`, `sql`, `shell`, `css`. Aliases collapse (`ts`/`tsx`/`typescript` → `typescript`, `bash`/`pwsh`/`cmd` → `shell`, `scss`/`sass` → `css`).
- The first recognizable token in the info string wins, so ```` ```python linenos ````, ```` ```{.ts .numbered} ```` and ```` ```c++ ```` all resolve.
- At least `SINGLE_LANGUAGE_MIN_BLOCKS` (3) labeled blocks must exist; one or two snippets never fire the rule.

### What never counts

- **Unlabeled fences** — their language cannot be proven, so they are ignored entirely (templates, checklists and pseudo-code live here).
- **Markup, data, diagram and output fences** — `markdown`, `text`, `json`, `yaml`, `mermaid`, `console`, `diff`, `html`, `xml`, and anything unmapped. A skill whose only labeled blocks are `mermaid` diagrams or `json` payloads has no paradigm examples to judge.
- **Nested skills** — Meta-Skill children are separate skills and lint themselves; their fences never leak into the parent's count. Battery-Skill modules have no `SKILL.md`, inherit the battery's `specialized` value, and *do* count toward the parent.
- **Specialized skills** — the rule only runs when `specialized` is exactly `none`. A `specialized: git` skill showing only `bash` fences, or `specialized: daisyui` showing only `css`, is declaring its binding on purpose.

### When the finding is wrong

Two honest outcomes exist, and `lint-accept` records whichever applies — see [lint-accept.md](lint-accept.md):

- **The skill really is language-bound** → fix `specialized` to name the technology (and follow [specialization.md](specialization.md) for canonical values). The `specialized` rule fires first when the key is missing or invalid.
- **The single family is incidental** — e.g. a docs skill whose labeled blocks are all `shell` because they are *commands the agent runs*, not paradigm illustrations → waive it on the skill:

```yaml
lint-accept:
  single-language: "Fences are operational commands (mkdir/python script invocations), not language examples; the method itself is language-agnostic."
```

The detector is deliberately strict — it fires on *all* labeled blocks sharing one family, not on a dominant majority, so a skill that already shows two paradigm families never warns. Widening the family table or the threshold is a `manager.py` change, not a per-skill decision.

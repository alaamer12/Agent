# Helper contract (fill before writing code)

**Name:** `<helperName>`
**Layer:** convention | primitive | shorthand | business
**Owner file:** `<path>`
**Depends on (downward only):** `<helpers>`

## Purpose (one sentence, in the caller's words)
<what the call site wants, not how>

## Input domain
- Declared type: `<type>`
- Tolerated garbage: `null`, `undefined`, `""`, whitespace, `NaN`, `Infinity`, wrong type (via `unknown`)

## Output by input

| Input | Output | Why |
|---|---|---|
| typical valid | | |
| `null` / `undefined` | | |
| `""` / whitespace | | |
| `NaN` / `Infinity` | | |
| negative / zero / huge | | |
| wrong type | | |
| boundary (cap, rounding half, DST, skew) | | |

## Return shape
sentinel string | `null` | discriminated outcome | neutral value, and **why** the caller needs this shape.

## Injected environment
`now`, `locale`, `timeZone`, calendar: <which, and the default source>

## Deliberately NOT handled
<so nobody assumes it is>

## Convention contracts relied on
<registry ids, e.g. C-001, C-003>

## Tests required
- [ ] edge battery (null/undefined/blank/NaN/Infinity/wrong types)
- [ ] boundaries
- [ ] idempotence (if normalizing)
- [ ] golden vectors (if cross-platform)

## Existing call sites that will change behavior
<list, with old vs new behavior, or "none (new helper)">

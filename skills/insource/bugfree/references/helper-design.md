# Designing a good Bugfree helper

> **Standing note.** Names, prefixes, return shapes and layouts below are examples. A hybrid or unlisted design is always acceptable. **The name is what fits the business, not what this skill says.**

## Contents
1. The contract first
2. Totality for values, fail-fast for configuration; purity
3. Return shapes
4. Inject the environment
5. Naming: fit the business
6. Doc comment at the definition site
7. Testing: the edge battery
8. Changing a contract later
9. Anti-patterns

## 1. The contract first

Before code, answer (template: `assets/templates/helper-contract.md`):
1. **Input domain:** what types may arrive, including garbage?
2. **Output for each edge input:** absent, empty, whitespace, `NaN`/infinity, negative, zero, huge, wrong type.
3. **What is deliberately not handled**, so nobody assumes it is.
4. **Which convention contracts it depends on** (presence, timezone, locale).
5. **The owner** (file and layer).

If you cannot write these in a few lines, it is probably two helpers.

## 2. Totality for values, fail-fast for configuration; purity

- **Total over values:** defined for every input of its declared type, and tolerant of values that lie about their type (JSON, `any`, `object`). Never throws on messy *data*. Throwing hides the decision in a stack trace; returning makes it part of the contract.
- **Fail fast over configuration:** an unknown profile key, a malformed table, an invalid timezone name are *programmer* errors. Validate once at startup/load and fail loudly there, not on a user's screen.
- **Pure:** same input, same output. No hidden clock, randomness, locale or global reads; pass them in (section 4). The one helper that exists *to* read the environment (a clock provider) owns that read.

## 3. Return shapes

Choose by what the **caller** needs; document it; never mix shapes in one helper.

| Situation | Return |
|---|---|
| display text; callers always render something | **sentinel string** (`formatNumber(absent)` returns the placeholder) |
| caller may want to omit a fragment | **absent value** (`formatClockTime(bad)` returns absent so the UI drops "as of …" rather than showing "as of —") |
| callers must branch on *why* | **discriminated outcome** (extension) |
| computation with a natural neutral | **neutral value** (documented) |

Discriminated outcome across languages (extension; use when continuing with a bogus value, such as an empty string as a key, is more dangerous than the verbosity):

```typescript
// TypeScript
type DedupKeyOutcome =
  | { ok: true; key: string }
  | { ok: false; reason: "empty" | "no-identity"; candidate: string };
```
```python
# Python 3.10+
@dataclass(frozen=True)
class DedupOk: key: str; ok: Literal[True] = True
@dataclass(frozen=True)
class DedupFailed: reason: Literal["empty", "no-identity"]; candidate: str; ok: Literal[False] = False
DedupKeyOutcome = DedupOk | DedupFailed
```
```go
// Go: idiomatic (value, error) with a typed reason
type DedupError struct{ Reason, Candidate string }
func (e DedupError) Error() string { return "dedup key: " + e.Reason }
func DedupKey(candidate string) (string, error) { /* ... */ }
```
```rust
// Rust: Result with a typed error
enum DedupError { Empty, NoIdentity }
fn dedup_key(candidate: &str) -> Result<String, DedupError> { /* ... */ }
```

## 4. Inject the environment

Anything that varies between machines or moments is a parameter: the clock (`now`), `locale`, `timeZone`, calendars. Defaults come from one provider. Benefits: deterministic tests, and every consumer shares the same clock.

## 5. Naming: fit the business

**The name is what fits the business, not what the skill says.** This skill prints names such as `isBlank`, `formatNAV`, `UNKNOWN`, `presence.ts`, "primitive/shorthand/business" only as illustrations.

- Use the project's own vocabulary and existing style. If the domain says `emptyNav`, `nav7`, `stale`, `settled`, use that. If the team writes `snake_case` or `PascalCase`, follow it.
- Pick names that let a reader guess what the helper means in **business** terms, not mechanics (`canonicalLocale`, not `lowerThenTrim`).
- Do not rename what the user already chose.
- Whatever the name, the meaning lives once, in a doc comment at the definition (next section).

## 6. Doc comment at the definition site

Every helper states its contract where it is defined:

```typescript
/**
 * NAV is "empty" when it was not updated today (market timezone). A missing value is also empty.
 * Total. Pure (`now` injected). Owner: business/funds.
 */
```
```python
def empty_nav(nav, as_of, now):
    """NAV is "empty" when not updated today (market tz); missing is also empty. Total, pure."""
```
```go
// EmptyNav reports whether the NAV was not updated today (market timezone). Missing is also empty.
// Total; `now` is injected. Owner: funds/nav.
```

One click from any call site to the meaning.

## 7. Testing: the edge battery

Test rules, not just the implementation. Table-driven, with at least: absent, `""`, whitespace; `NaN`, infinity, `-0`; `0`, `1`, `-1`, huge, tiny; wrong types; boundaries (truncation limit, rounding halves like 1.005 / 2.5, unit rollovers like 999,950); non-ASCII text (Arabic with diacritics, combining marks, other digit scripts); time (clock skew, invalid ISO, midnight, DST); **idempotence** for normalizers.

Reference suites (one test file per layer, mirroring the folders): `assets/reference-implementations/typescript/tests/` and `.../python/tests/`. For anything shared across codebases add golden vectors (`cross-platform.md`). Mutation-check your tests once: break the helper on purpose and confirm a test fails.

## 8. Changing a contract later

A helper change is a behavior change for **every** consumer:
1. State the old and new contract in one line each.
2. List the affected call sites.
3. Add a failing test for the new behavior.
4. Change the helper; run all consumers' tests.
5. Update the registry (`CONTRACTS.md`) and, where shared, the golden vectors.

Single origin is what makes this cheap and safe.

## 9. Anti-patterns

- **Per-call-site option bags:** each caller picks `{compact, round, dash}` itself. They drift. The disciplined alternative is a named business scenario defined once (`notation-profiles.md`).
- **Silent coercion:** catching an error and returning `0`. Return the sentinel, absent, or an outcome.
- **Hidden global reads:** a clock or locale read inside a helper.
- **A rename with no meaning:** `lengthOf`, `add`. (A thin wrapper that *names a convention*, such as a project-canonical `lowercase`, is not this; see `when-not-to-wrap.md`.)
- **Two helpers, one decision** (`normalizeSearch` and `cleanQuery`). Merge them, or document why they differ.
- **A file that mixes layers** (`format.py` holding `format_number` and `format_age`). One file, one layer (`layers.md` sections 3 to 5).
- **One function that formats and decides meaning** when the meaning is needed alone (split a `navState` from `formatNAV`).
- **Lazy configuration validation:** a typo in a table that only breaks one screen in production.

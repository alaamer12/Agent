# Example 2: One value with a freshness rule, through the layers

> **NAV (a fund's net asset value) is a throwaway example domain.** Swap it for prices, invoices or inventory counts; the lessons are the layering and the decisions, not funds. Names are examples. Runnable code: `assets/reference-implementations/typescript/business/funds/nav.ts` and `.../python/bugfree_ref/business/funds/nav.py`.

## The problem

```typescript
parseFloat(fund.nav).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ",")          // TypeScript
```
```python
f"{round(float(fund.nav), 2):,}"                                                # Python
```
```go
fmt.Sprintf("%.2f", fund.Nav)                                                   // Go
```

Each link is a private decision:

| Fragment | Implicit decision | Failure |
|---|---|---|
| `parseFloat` / `float()` | leniency | `"12.5abc"` shows `12.50` (JS); `"1_000"` parses (Python) |
| 2 decimals | precision | NAV needs 4; `1.005` shows `1.00` in JS `toFixed` and `1.0` in Python `round` |
| thousands separators | locale | mobile shows different separators |
| missing NAV | none | crash, `NaN`, or `0.00` ("worthless") |
| "today" | none | stale NAV shown as current |

## Layering

```typescript
// TypeScript
export const NAV_PLACES = 4;
export const formatNAV = (nav: unknown) => formatDecimal(nav, NAV_PLACES);       // business
export function navState(nav: unknown, asOf: unknown, now: Date): NavState { /* missing | stale | fresh */ }
export const emptyNav = (nav: unknown, asOf: unknown, now: Date) => navState(nav, asOf, now).kind !== "fresh";
```
```python
# Python
NAV_PLACES = 4
def format_nav(nav): return format_decimal(nav, NAV_PLACES)
def empty_nav(nav, as_of, now): return nav_state(nav, as_of, now).kind != "fresh"
```
```go
// Go
const NavPlaces = 4
func FormatNAV(nav any) string { return FormatDecimal(nav, NavPlaces) }
func EmptyNAV(nav, asOf any, now time.Time) bool { return NavStateOf(nav, asOf, now).Kind != "fresh" }
```

"Empty NAV means not updated today" is the project's convention contract. The name (`emptyNav`, `isStaleNav`, `nav7`) is whatever fits the business; the meaning is defined once, with a doc comment.

## Decisions this example had to make (your domain will have its own)

In a real project the skill asks you these rather than guessing; here they are just settled so the example is concrete. Treat each as a placeholder for the equivalent question in your domain.

1. **Whose "today"?** The reference uses the market timezone (`America/New_York`). A Cairo user at 1 AM Saturday must not see Friday's NAV flagged stale.
2. **Weekends?** Friday's NAV is fresh on Saturday/Sunday, stale on Monday until Monday's arrives.
3. **Holidays?** Not modelled; swap in a trading calendar.
4. **Is zero valid?** Reference: yes.
5. **Is missing also "empty"?** Reference: yes.
6. **Precision per fund type?** One-place change to `formatNAV`.
7. **Timestamps without an offset?** Both implementations read them as UTC. (JS `Date.parse` alone would use local time, so the TypeScript code appends `Z`; a test pins the shared behavior.)

## Screen behavior

| State | Display |
|---|---|
| fresh | `12.3457` |
| stale | `12.3457` plus qualifier "as of 03 Dec" (caller reads `navState`) |
| missing | `—` |

## Many screens, many scenarios?

If NAV is one of seven numeric scenarios (rank, XP, axis, delta...), do not write seven functions: see `07-notation-profiles.md`; `fund_nav` is just a row in the table.

## Beyond display

For **calculations**, apply the same idea to arithmetic: integer minor units or a decimal type with named operations (`multiply_nav`, `allocate`).

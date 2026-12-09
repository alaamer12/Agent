# Guard script spec (a script written as a procedure, not as one language's code)

A "guard" finds raw micro-operations outside the places where the project allows them. This file is the **procedure**; you (the agent) carry it out in the project's own language, with whatever the repo already has (a test, a lint plugin, a small script, an AST tool). Do not ship a fixed list of method names: **capture them from the language itself.**

> **Standing note.** Anything in `[brackets]` is an example, not a closed menu. Names, groupings, tools and thresholds are the project's to choose; a hybrid or an unlisted approach is always acceptable.

## Contents
1. Inputs and outputs
2. Step 1: capture the universe by reflection
3. Step 2: mine the owner folders (calibrate to the project)
4. Step 3: ratify with the user
5. Step 4: build the matcher
6. Step 5: scan safely
7. Step 6: group by decision, find divergent twins
8. Step 7: report, ratchet, emit enforcement config
9. Gotchas
10. Upgrade path: receiver-aware AST

## 1. Inputs and outputs

**Inputs:** repo root; language(s) in use; owner folders (where raw primitives are allowed); optional `guard-config` from a previous run (`assets/templates/guard-config.template.yaml`).
**Outputs:** (a) a ratified *guarded set*, (b) a hit report grouped by **decision** (not by file), (c) divergent twins, (d) a number for the CI ratchet, (e) optionally generated config for the project's lint tool.

If there are no owner folders yet (greenfield or first adoption), skip Step 2 and run in **cold-start** mode: Step 3 classifies the universe by the decision-bearing signals below and asks the user.

## 2. Step 1: capture the universe by reflection

Goal: the complete set of operations the language gives you on *value types that carry decisions* (text, numbers, date/time, collections, maps), plus free functions and module functions that read the environment (clock, randomness, locale). Ask the **language** for the names; never type them.

Capture three shapes, because call syntax differs:

| Shape | Example | Capture from |
|---|---|---|
| method on a value | `name.trim()` | members of the value types |
| free/builtin function | `parseFloat(x)`, `float(x)` | the global/builtin namespace |
| qualified function | `Date.now()`, `time.time()`, `strings.ToLower(s)` | members of selected modules/classes |

Pick the *value types* by thinking about which values flow through your pipeline (storage, transport, display): text, numbers, dates are nearly universal; add collections or maps if sorting/equality matters.

Capture examples (pick the one matching the project; add the language you actually have):

```javascript
// JavaScript/TypeScript. Only functions: `length` etc. are properties.
const methodsOf = (proto) =>
  Object.getOwnPropertyNames(proto).filter(n => n !== "constructor" && typeof proto[n] === "function");
const universe = new Set([String.prototype, Number.prototype, Date.prototype].flatMap(methodsOf));
const freeFns  = Object.getOwnPropertyNames(globalThis).filter(n => typeof globalThis[n] === "function");
```
```python
# Python. dir() lists dunders and attributes too: filter both.
import builtins, datetime, time
def methods_of(tp): return {n for n in dir(tp) if not n.startswith("_") and callable(getattr(tp, n, None))}
universe  = set().union(*(methods_of(t) for t in (str, float, int, datetime.datetime)))
free_fns  = methods_of(builtins)
qualified = {f"{m.__name__}.{n}" for m in (time, datetime.datetime) for n in methods_of(m)}
```
```ruby
# Ruby. Ask each class; include inherited methods only if you care about them.
universe = [String, Integer, Float, Time].flat_map { |k| k.instance_methods(false) }.uniq
```
```kotlin
// Kotlin/Java. Reflection lists JVM methods; Kotlin extension functions (lowercase(),
// trim()) live in kotlin.text and are NOT members of String: capture them from the stdlib facade
// class (e.g. kotlin.text.StringsKt) the same way.
val universe = String::class.java.methods.map { it.name }.toSet()
```
```csharp
// C#
var universe = new[] { typeof(string), typeof(double), typeof(DateTime) }
    .SelectMany(t => t.GetMethods()).Select(m => m.Name).ToHashSet();
```
```text
Go / Rust / Swift: no runtime reflection over the standard library.
Read the documented API instead: `go doc -short strings` (parse the func names), rustdoc JSON
for `str`/`f64`, or the compiler's symbol-graph tooling for Swift. Same output: a set of names.
```

Result: a few dozen to a few hundred names. That is the **universe**, not the ban list.

## 3. Step 2: mine the owner folders (calibrate to the project)

The owner folders are where raw primitives are *allowed*, so what they call is what the project has **already decided to centralize**. Scan the owner files for call shapes and intersect with the universe:

```python
# Python. Works on any language whose calls look like `.name(`; adapt the call shape.
import re
from collections import Counter
CALL = re.compile(r"\.([A-Za-z_]\w*)\s*\(")
def mine(owner_files, universe):
    used = Counter()
    for f in owner_files:
        for m in CALL.finditer(code_only(f.read_text(errors="replace"))):   # code_only: Step 5
            if m.group(1) in universe: used[m.group(1)] += 1
    return used          # keys = GUARDED candidates; counts = how central
```

Produce three lists:
- **guarded candidates:** in the universe and used by owners (the project already treats these as decisions).
- **undecided:** in the universe, not used by any owner. Do *not* dump hundreds of names. Group by family (case, whitespace, parse, format, compare, clock) and show only families that carry decisions (signals below).
- **inert:** left alone unless the user says otherwise.

**Decision-bearing signals** (use these to classify the undecided names, never a fixed list):
1. it **transforms or reinterprets** the value (case, trim, replace, pad, normalize, round, format);
2. it depends on **locale, timezone, clock, encoding or rounding mode**;
3. it **coerces between representations** (parse, to-string, to-number);
4. it **compares or orders** (compare, sort, equals-ignoring-case);
5. it has an **edge case** on null/empty/NaN/overflow.
A name with none of these (a pure structural read) is inert.

## 4. Step 3: ratify with the user

Present the guarded candidates and the decision-bearing undecided families, e.g. `[guard]` `[ignore]` `[ask me later]`, and record the answer in `guard-config`. Constants are not exempt by default: a case-fold on an enum or locale code is still a decision (a value that crosses storage, transport and display can be `"en"` in one stage and `"EN"` in another), so guard it and let a helper own the canonical form. Record the user's exceptions with a reason.

## 5. Step 4: build the matcher

From the ratified set build one pattern per call shape. Always **escape** the names, join with `|`, and **sort longest-first** so `trimStart` is not shadowed by `trim`.

```javascript
// JavaScript. The shape: escape, join, anchor on the call.
function createMethodRegex(methods) {
  const escaped = methods.map(m => m.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return new RegExp(`\\.(${escaped.join("|")})\\s*\\(`, "g");
}
```
```python
# Python. `\??` also matches optional chaining (`?.`).
import re
def method_regex(names):
    alt = "|".join(sorted(map(re.escape, names), key=len, reverse=True))
    return re.compile(r"\??\.(" + alt + r")\s*\(")
```

Call-shape adjustments by language family:
- **Calls without parentheses** (Ruby `s.strip.downcase`, property-style members in Kotlin/Swift/C#): anchor with a word boundary instead of `\(`: `\.(name)\b(?!\s*=)`.
- **Qualified calls** (`Date.now`, `time.time`, `strings.ToLower`): match `\bQualifier\.(names)\b` using names captured per module.
- **Free functions** (`parseFloat`, `float`, `round`): `(?<![\w.])(names)\s*\(`; the lookbehind avoids matching `obj.float(`.
- **Safe navigation** (`?.`, `&.`): allow an optional leading `?`/`&`.
- **Multi-line chains:** `\s*` already spans newlines, but scan per statement, not only per line, if your chains wrap.

## 6. Step 5: scan safely

Before matching, for each file:
1. **Skip** owner folders, generated/vendored/build output (`node_modules`, `dist`, `vendor`, `target`, `__generated__`, lockfiles, minified files).
2. **Strip comments** (and ideally string literals) with the language's comment syntax. Skipping this is a common source of false positives: `// legacy.trim()` matches.
3. **Honor the allow marker** on the same or previous line (`bugfree-allow: <reason>`); count them and list them in the report so they get reviewed.
4. Record `file:line`, the matched name, and the whole statement.

```python
# Python. Crude but adequate for `#` and `//` styles; use the language's lexer if you have one.
import re
def code_only(text): return re.sub(r"(?m)(^|\s)(#|//).*$", r"\1", text)
```

## 7. Step 6: group by decision, find divergent twins

Group hits by **decision**, not by file or by method: the same decision can be spelled different ways (`.trim().toLowerCase()`, `.strip().lower()`, `strings.ToLower(strings.TrimSpace(s))`). Build the decision map from the ratified families (text-normalize, number-format, clock, ...), saved in `guard-config`, not hard-coded in the script.

**Divergent twins:** for each hit take the **chain shape**, i.e. the ordered guarded names applied to one expression (`trim → toLowerCase`, `toLowerCase`). Two or more different shapes inside one decision = the same decision made differently = **bug candidate**.

```python
# Python: shape per line, then compare shapes within a decision.
from collections import defaultdict
shapes = defaultdict(lambda: defaultdict(list))              # decision -> shape -> locations
for loc, line in statements:                                  # statements already comment-stripped
    shape = tuple(m.group(1) for m in method_regex(guarded).finditer(line))
    if shape: shapes[decision_of(shape)][shape].append(loc)
divergent = {d: s for d, s in shapes.items() if len(s) >= 2}
```

Example result: a guarded set *mined* from the owner folders, with no names typed by hand, separates `toLowerCase` (no trim) from `trim → toLowerCase`.

## 8. Step 7: report, ratchet, emit enforcement config

Report per decision (see `examples/04-audit-report-sample.md`): divergent twins first, then money/identity/permission paths, then user-visible text, then the rest. State what was **not** checked.

CI ratchet: store the hit count; fail if it rises (`hits <= baseline`); lower the baseline as migration proceeds; `hits == 0` once complete.

Emit config for the project's linter from the ratified set so enforcement and the guard never disagree. For example, one Semgrep rule per decision (works across languages):

```python
# Python: turn the guarded set into a Semgrep rule instead of hand-writing patterns.
def semgrep_rule(rule_id, lang, names, msg):
    pats = "\n".join(f"      - pattern: $X.{n}(...)" for n in sorted(names))
    return f"  - id: {rule_id}\n    languages: [{lang}]\n    severity: WARNING\n    message: {msg}\n    pattern-either:\n{pats}\n"
```
Other targets `[ESLint no-restricted-syntax selectors]`, `[ruff banned-api for module-level functions]`, `[a custom Pylint checker]`, `[golangci-lint forbidigo]`: see `references/audit-and-enforcement.md` for what each can and cannot match.

## 9. Gotchas

- Comments match (a `// legacy.trim()` produced a false hit). Strip them first.
- Reflection returns **properties** too (`length`); a `(`-anchored regex never matches them. Filter to functions, or use the no-paren shape.
- Alternation order matters: longest-first or use a boundary.
- **Receiver-blind:** a regex cannot know `x` is a string, so `.trim()` on a custom class matches too. Treat hits as candidates and triage; upgrade to AST (section 10) if noise is high.
- Mining only learns what owners already use. A decision nobody has centralized yet shows up in the **undecided** list, not the hits.
- Aliased imports (`from datetime import datetime as dt; dt.now()`) defeat qualified-name regexes; AST/semantic tools resolve them (Ruff's `banned-api` does).
- Dynamic access (`obj[name]()`, `getattr`) is invisible to any static matcher: say so in the report.

## 10. Upgrade path: receiver-aware AST

When regex noise is too high, use a tool that parses code: `[Semgrep]`, `[ast-grep]`, `[tree-sitter queries]`, the language's own AST (`ast` in Python, TypeScript compiler API), or a lint plugin with type information. Keep the *same* inputs: the ratified guarded set and the owner folders. Only the matcher changes.

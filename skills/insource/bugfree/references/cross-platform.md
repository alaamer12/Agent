# Sharing across consumers (platforms, apps, services, jobs)

> **Standing note.** A second platform is only one way to get a second consumer. Anything that renders or decides the same thing counts: another app, a backend service, a batch job, a report, an admin console, a partner API, another team's code. Tools and layouts named here are examples; a hybrid is always acceptable.

Bugfree pays off most when logic must be shared. Adding a mobile client to a web app is where the author first saw it, but a second backend consumer, an admin console beside a customer app, or a nightly export job create the same exposure. Without shared helpers every inline micro-operation is a place where consumers silently diverge. With them, sharing is *importing the same contract* instead of re-deriving it. (A single codebase with one consumer still benefits; see `when-not-to-wrap.md`.)

## Contents
1. Two cases: shared runtime vs different languages
2. Shared package (same language)
3. Different languages: contract + golden vectors
4. What must be shared vs may differ
5. Parity process when porting
6. Pitfalls

## 1. Two cases

| Case | Mechanism |
|---|---|
| Same language/runtime (e.g. TS web + TS Node service, or Python API + Python jobs) | a shared package imported by all consumers |
| Different languages (TS web + Swift iOS + Kotlin Android + Python jobs) | a written contract + **golden test vectors** every implementation must pass |

## 2. Shared package (same language)

- Put **rules that decide meaning** (normalize, dedup, staleness, business functions) in a shared package (`packages/domain/...`).
- Display formatters may live per-app if UI toolkits differ, but they must call the shared primitives for decisions (`UNKNOWN`, `toNumber`).
- Keep the package free of platform APIs (no DOM, no `window`). Inject clock/locale.
- Version the package; a contract change is a visible version bump.

## 3. Different languages: contract + golden vectors

Each helper that must agree across languages gets:
1. a **contract** entry (`CONTRACTS.md`),
2. **golden vectors**: language-neutral JSON of `input -> expected output` (`assets/fixtures/golden-vectors.json`; for profile tables also `metric-profiles.json` + `metric-vectors.json`),
3. a tiny **test runner per language** that loads the same JSON and asserts every row.

Any change to a contract changes the vectors; every platform's CI fails until it matches. This replaces "we hope iOS does the same thing" with a mechanical guarantee.

Vector row shape:

```json
{ "helper": "plural", "input": [1, "video"], "expected": "1 video" }
```

Notes:
- Inputs that don't exist in some languages (`undefined` vs `null`) get an explicit tag: `{"$": "undefined"}`, `{"$": "nan"}`, `{"$": "infinity"}`.
- Include the nasty cases: Arabic with diacritics, `1.005`, `NaN`, clock skew, whitespace-only.
- Floating-point and locale libraries differ by platform; vectors reveal this early. If exact equality is impossible, the contract states the tolerance.

**Worked example of drift.** Two implementations can each look correct and still disagree. The shipped golden vectors pin down three such cases: `Number("0x10")` is `16` in JS while Python's `float()` rejects it; Python's `float("1_000")` and `float("nan")` succeed while JS rejects them; and `True` is an `int` in Python. Without the vectors each side would have been "correct" on its own.

## 4. What must be shared vs may differ

| Must match everywhere | May differ per platform |
|---|---|
| presence semantics (omitted/null/empty) | native widgets, fonts |
| normalization for search/match/dedup | animation, gestures |
| numeric parsing and rounding | layout mechanics |
| business states (stale/missing/fresh) | haptics, navigation |
| wire serialization | caching strategy |
| plural/age wording (if same product language) | platform-native date pickers (but not the date *rules*) |

## 5. Parity process when porting

1. Inventory every inline micro-operation in the source feature (run the audit script on the feature folder).
2. Map each to an existing helper; **create missing helpers in the shared layer first**, not in the new app.
3. Write the vectors for any helper that will exist in a second language.
4. Implement in the new platform by importing (same language) or by passing vectors (different).
5. Compare behavior on a fixed dataset (fixture JSON) rendered on both; diff the output strings.
6. Record deviations (and why) in the registry.

## 6. Pitfalls

- Reimplementing "just this once" in the new app because the shared package is inconvenient. That is the drift source.
- Web-only APIs inside shared helpers (`Intl` support differs on older mobile runtimes; check the engine).
- Timezone assumptions baked into "today".
- Different JSON decoders treating omitted vs `null` differently (`convention-contracts.md` section 2).
- Sorting and `localeCompare` differ between engines; vector-test them.

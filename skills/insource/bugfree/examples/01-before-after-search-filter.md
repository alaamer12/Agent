# Example 1: Search filter drift (text normalization), in four languages

> Names (`normalize_text`, `textIncludes`, ...) are examples; use what fits your business.

## Before: two features, two private decisions

```typescript
// TypeScript
const needle = filter.value.trim().toLowerCase();                     // TopicsScreen
const rows = topics.filter(t => t.title.toLowerCase().includes(needle));
const text = needle.value.toLowerCase();                              // ReviewView: forgot trim
const hits = items.filter(i => i.name.toLowerCase().includes(text));
```
```python
# Python
needle = query.strip().lower()                                        # topics view
rows = [t for t in topics if needle in t.title.lower()]
text = query.lower()                                                  # review view: forgot strip
hits = [i for i in items if text in i.name.lower()]
```
```go
// Go
needle := strings.ToLower(strings.TrimSpace(q))                       // topics
text := strings.ToLower(q)                                            // review: forgot TrimSpace
```
```kotlin
// Kotlin
val needle = q.trim().lowercase()                                     // topics
val text = q.lowercase()                                              // review: forgot trim
```

Observed bugs (none caught by tests on ASCII mock data): `"abc "` matches in one view only; `القران` never finds `القُرْآن`; `١٢٣` never finds `123`; the needle is normalized but the haystack is only lowercased.

## Guard signal

The guard (`references/guard-script-spec.md`) mines the owner folders, learns that the project already centralizes `trim`/`toLowerCase`, and reports two **chain shapes** in one decision: `trim → toLowerCase` vs `toLowerCase`. Divergent twins.

## Contract (record in CONTRACTS.md)

Matching text is normalized by one helper (NFC, trim, lowercase, collapse whitespace, strip zero-width/tatweel/tashkeel, fold Alef variants and Alef Maqsura, fold Arabic-Indic digits), applied to **both** needle and haystack, never stored over the original.

## After

```typescript
const rows = topics.filter(t => textIncludes(t.title, filter.value));
const hits = items.filter(i => textIncludes(i.name, needle.value));
```
```python
rows = [t for t in topics if text_includes(t.title, query)]
hits = [i for i in items if text_includes(i.name, query)]
```
```go
// Go
rows := filter(topics, func(t Topic) bool { return TextIncludes(t.Title, q) })
```
```kotlin
// Kotlin
val rows = topics.filter { textIncludes(it.title, q) }
```

## Behavior changes to list in the PR

| Where | Before | After |
|---|---|---|
| Review search, trailing space | no match | match |
| Both, Arabic with diacritics | no match | match |
| Both, Arabic-Indic digits | no match | match |

## Lock-in

A lint/guard rule on the ratified names outside owner folders, plus golden vectors for the helper so every implementation is tested against the same rows.

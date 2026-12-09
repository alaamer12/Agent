# Example 3: Omitted vs null vs empty across a JSON boundary

> Names are examples. The convention (omitted = unchanged, null = clear, "" = set empty) is one common choice; the project decides.

## Scenario

Two clients call `PATCH /funds/:id` with a partial body, in different languages:

```typescript
// Web (TypeScript)
await api.patch(`/funds/${id}`, { description: form.description });      // "" when the box is empty
```
```swift
// Mobile (Swift): synthesized Codable OMITS nil
struct Patch: Encodable { var description: String? }
```
```python
# Server (Python)
if body.get("description"):            # "" and omitted are both ignored
    fund.description = body["description"]
```

Result: nobody can clear a description; each client "works" in demos where the field is filled in.

## Decide the convention (record as a registry entry)

| Wire | Meaning |
|---|---|
| omitted | do not change |
| `null` | clear |
| `""` | set to the empty string (only where the field allows empty text; otherwise reject) |

Reads: unset fields return `null`, never omitted and never `""`.

## One implementation at the edge

```typescript
// TypeScript
type Patch<T> = { kind: "unchanged" } | { kind: "clear" } | { kind: "set"; value: T };
function readPatchText(body: Record<string, unknown>, key: string): Patch<string> {
  if (!(key in body)) return { kind: "unchanged" };
  const v = body[key];
  if (v === null) return { kind: "clear" };
  return typeof v === "string" ? { kind: "set", value: trimText(v) } : { kind: "unchanged" };
}
```
```python
# Python
def read_patch_text(body: dict, key: str) -> Patch:
    if key not in body:            # omitted
        return Unchanged()
    v = body[key]
    if v is None:                  # explicit null
        return Clear()
    return Set(trim_text(v)) if isinstance(v, str) else Unchanged()
```

The deliberate `key in body` and `is None`/`=== null` appear once. Clients: web serializes through one `toPatchBody(form)` mapping "cleared" to `null`; Swift needs a custom `encode(to:)` that emits `null`. Both are tested against golden vectors (`{state: "cleared"} -> {"description": null}`).

## Why this is a Bugfree problem

Same disease as `trim().toLowerCase()`, one level up: three states that look alike and several functions deciding privately. Convention contracts come first; value contracts build on them.

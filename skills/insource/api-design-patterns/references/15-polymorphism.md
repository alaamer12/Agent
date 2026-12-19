# 15: Polymorphism (Chapter 16)

## 1. First-Principles Motivation (The "Why")

In OOP, interfaces (`interface Shape { countSides(): number }`) let `Triangle` and `Square` share behavior without duplicating code. Translating polymorphism to a JSON/HTTP Web API is subtle: unlike local OOP where polymorphism serves code reuse, in Web APIs polymorphism is driven by **access patterns and unified listing** -- e.g., a chat room contains `text`, `photo`, `audio`, and `video` messages that consumers MUST list together chronologically in a single `ListMessages` call rather than calling 4 separate endpoints and manually interleaving timestamps.

---

## 2. Decision Gate: Polymorphic Resource vs. Independent Resources

Apply the **Unified Listing & Behavioral Parity Test**:

- **Use a Polymorphic Resource** when subtypes share the same core lifecycle, permissions, and standard methods, AND callers naturally want to **list all subtypes together in one collection** (e.g., `Message` with `type: 'text' | 'photo' | 'audio' | 'video'`).
- **Use Independent Resources** when two concepts look superficially similar but diverge sharply in permissions, ownership, or interaction patterns (e.g., `ChatRoom` vs. admin-only unidirectional `Broadcast` -- cramming `Broadcast` into `ChatRoom` via `type: "broadcast"` pollutes every method with special-case exceptions).
- **Exercise 1 (`Bookmark` vs. `Folder`):** Folders hold children and cascade deletes; Bookmarks store URLs. Separate unless a unified mixed-node folder view requires single-call paginated listing.

---

## 3. Formal Contract: Structure, Immutability & Lenient Extra-Field Validation

### 3.1 The `type` Discriminator Field
- **Data Type:** Use a server-validated **`string`** (NOT a numeric enum, per Ch 5), e.g., `type: 'text' | 'image' | 'audio' | 'video'`. Because it is a regular string field, consumers can filter directly via `ListMessages({ filter: 'type = "photo"' })`.
- **Immutability Rule (`T2`):** Once a polymorphic resource is created with `type: "video"`, **forbid morphing its `type` to `"text"` via `Update`**. Morphing types silently breaks downstream resources referencing that ID under assumptions about its subtype. Require delete + recreate instead.

### 3.2 Three Data-Structure Options for Subtype-Specific Fields
Abstract only as far as it remains natural and self-explanatory:

1. **Superset Fields (Best for Strict IDLs / Protobuf `oneof`):** Resource declares optional fields for every subtype (`text?: string; photoUri?: string; videoUri?: string;`).
2. **Polymorphic Single Field (Same Type):** Single `content: string` interpreted differently by `type` (raw text for `'text'`, URI for `'photo'`).
3. **Discriminated Union Field (Rich Subtype Structs - Recommended for Complex Subtypes):**

```typescript
interface Message {
  id: string;
  sender: string;
  type: "text" | "image" | "audio" | "video";
  content: string | Media;
}

interface Media {
  uri: string;
  contentType: string;
}

interface Shape {
  id: string;
  type: "square" | "circle" | "triangle";
  dimension: SquareDimension | CircleDimension | TriangleDimension;
}
```

### 3.3 Subtype-Aware Validation Rules (Crucial Nuance!)
- **Required Subtype Fields -> Strict Rejection (`400`):** If `type === "photo"` and `content` is not a valid URI (or `type === "square"` lacks `dimension.length`), **reject with `400 Bad Request`**.
- **Irrelevant / Extra Subtype Fields -> Ignore & Discard (Do NOT Error!):** If a caller sends `CreateShape({ type: "square", dimension: { length: 10, radius: 10 } })`, validate that required `length` is valid and **silently discard `radius`** (consistent with ignoring unknown fields on resource create/update across versions).

### 3.4 Polymorphic Behavior
Standard and custom methods operate on the generic resource normally (`POST /shapes/1:countSides` returns `{ sides: 4 }` for a square and `{ sides: 3 }` for a triangle), letting server dispatch vary by `resource.type`.

---

## 4. HARD BAN: Why Polymorphic Methods Are Forbidden (`T1`)

Never build a single generic method operating across *independent* resource types via wildcard paths:

```typescript
// BANNED ANTI-PATTERN (T1 Violation!)
abstract class GenericApi {
  @delete("/{id=*/*}")
  DeleteResource(req: DeleteResourceRequest): void;
}
```

### Why Polymorphic Methods Destroy API Evolution
1. **False Behavioral Equivalence:** Just because `DeleteUser` and `DeleteChatRoom` share a signature `(id: string) => void` does NOT mean they behave identically. Tomorrow `ChatRoom` needs Soft Deletion (Ch 25) or `validateOnly` (Ch 27) or returns an LRO (Ch 10), while `User` requires immediate GDPR hard deletion.
2. **Permanent Evolutionary Handcuffs:** A polymorphic method encodes two impossible promises: **(a)** these types are different enough to be separate resources, yet identical in behavior, AND **(b)** their behavior will remain uniform forever.
- **Rule:** Accept the extra boilerplate of per-resource methods (`DeleteChatRoom`, `DeleteUser`). Each resource stays free to evolve independently.

---

## 5. Trade-Offs & Anti-Use Cases

- **Hard to Un-Merge Later:** Merging distinct concepts into one polymorphic resource is effectively a one-way door; splitting them into independent collections later is a major breaking change. When in doubt and unified listing is NOT needed, prefer independent resources.
- **Adding/Removing `type` Values Is Compatibility-Sensitive:** Adding a new `type` value can break existing clients running exhaustive `switch (msg.type)` statements! Always treat new polymorphic subtypes carefully under your versioning policy (Ch 24).

---

## 6. Cross-Chapter Contracts

- **Ch 16 -> Ch 5 (Data Types):** `type` discriminator uses validated `string`, not numeric enum.
- **Ch 16 -> Ch 22 (Filtering):** Polymorphic `type` enables clean subtype filtering (`filter: 'type = "image"'`).
- **Ch 16 -> Ch 23 (Import/Export):** `DataSource` (`S3DataSource`, `SambaDataSource`) and `DataDestination` are textbook applications of polymorphic interfaces!

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Polymorphic resources with immutable string `type` discriminator, discriminated union or superset fields, strict validation of required fields + silent discard of irrelevant subtype fields, and a hard ban on polymorphic methods (`/*/*`).
- **2026 Bridge:** In **OpenAPI 3.1**, model discriminated unions cleanly with `oneOf` + `discriminator: { propertyName: "type", mapping: {...} }`. In **Protobuf**, use `oneof` wrapped with explicit subtype messages. Never use `any` / `google.protobuf.Any` for known finite domain subtypes.
- **Audit Codes:** `API-140` (Polymorphic method like `DELETE /*/*` or `UpdateResource` operating across distinct resource types), `API-141` (Polymorphic `type` field allows in-place mutation/morphing via `PATCH`), `API-142` (Polymorphic `type` uses numeric enum instead of string), `API-143` (Divergent concepts forced into one polymorphic resource without shared listing need), `API-144` (Missing subtype-specific validation on required fields).

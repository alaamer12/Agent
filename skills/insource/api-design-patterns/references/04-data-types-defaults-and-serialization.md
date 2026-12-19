# 04: Data Types, Defaults & Cross-System Serialization (Chapter 5)

## 1. First-Principles Motivation (The "Why")

Programming languages do not share a single type system. When an API server serializes an in-memory object into bytes (JSON, Protobuf, XML) and a client in another language deserializes it, **every serialization protocol is inherently lossy**. You cannot assume "the serialization library will do the right thing" because every consumer runs a different language and library with conflicting rules for precision, bit-width, Unicode encoding, and missing vs. null values.

---

## 2. Cross-System & Wire Semantics: The 4-State Problem

For any field (e.g., `Fruit.color`), a wire payload can express **four distinct states** that different systems routinely conflate:

```json
{ "name": "Apple", "color": "red" }   // 1. Explicit Value
{ "name": "Apple", "color": "" }      // 2. Zero Value (empty string, 0, false, [], {})
{ "name": "Apple", "color": null }    // 3. Explicit Null (non-value)
{ "name": "Apple" }                   // 4. Missing / Undefined (key omitted)
```

### Why Cross-System Misinterpretation Breaks APIs
- **JSON vs. Protobuf v3:** JSON supports `null` and missing keys, but has **no `undefined` value**. Classic Protobuf v3 primitives cannot hold `null` at all, collapsing **Missing** and **Zero Value** (`""`, `0`, `false`) into identical wire states.
- **Language Traps:** In Python, `payload.get("color")` returns `None` for BOTH explicit `null` AND a missing key (requiring `"color" in payload` to distinguish them). In JavaScript, `payload.color` returns `null` vs. `undefined`, while `JSON.stringify` strips `undefined` keys silently.
- **Type-Context Ambiguity:** Without explicit type contracts, operators diverge (`2 + 4 = 6` vs. `"2" + "4" = "24"`), and coercion of `null + 2` (as `0`?) or `null + "value"` (as `""`?) produces silent bugs.
- **Mandatory Contract Rule:** Every API contract MUST explicitly define how `missing`, `null`, and `zero-value` behave for every data type on `Create`, `Update (PATCH)`, and `Get`.

---

## 3. Deep Dissection of All 6 Data Types

### 3.1 Booleans
- **Future Extensibility Trap:** Booleans lock a concept into binary yes/no. If `allowChatbots: boolean` later expands to moderators, children, and anonymous users, you end up with a sprawling graveyard of flags (`allowChatbots`, `allowModerators`, `allowChildren`, `allowAnonymousUsers`). Whenever a category may expand past two states, use a structured policy or list/set of strings instead.
- **Positive Naming Rule:** Always name booleans positively (`allowChatbots`, `enableArchiving`) rather than negatively (`disallowChatbots`). Double negatives (`if (room.disallowChatbots === false)`) raise cognitive load and bug rates.
- **The Zero-Value Default Trap (Protobuf v3):** In formats where unset booleans always serialize as `false`, you cannot tell "user omitted the field (use default)" from "user explicitly set `false`." Some teams invert the name (`disallowAnonymousUsers`) so zero-value `false` means "allowed by default." **Cost:** This **permanently locks the default into the field name**; you can never flip the default later without a breaking change. Use explicit presence (`optional` / wrapper / JSON omission) instead whenever supported.
- **Wire Representation:** Always use named boolean literals (`true`/`false`), never integers (`0`/`1`).

### 3.2 Numbers
- **Arithmetic Eligibility Rule:** Use numeric types ONLY when arithmetic makes logical sense (counts, weights, prices, measurements). **Never use numbers for identifiers** (even if stored as `AUTO_INCREMENT` integers in SQL): adding two user IDs is meaningless. Numeric-looking tokens (IDs, postal codes, phone numbers) MUST be `string`.
- **Bounds & Cross-Language Storage:**
  - Always define minimum, maximum, and zero-value semantics.
  - Default internally to **64-bit signed integers** (`int64`) unless a tighter bound is strictly required; underestimating bit-width early causes painful migrations later.
  - Consumers must know how much storage to allocate; languages differ wildly (JavaScript has ONLY IEEE-754 double-precision `Number`, safe only up to `2^53 - 1 = 9,007,199,254,740,991`; Python 2 split 32-bit `int` vs. arbitrary `long`).
- **Default Value Trap (`0`):** Never overload `0` to mean "pick the server default (e.g., 57)" if `0` is a valid meaningful value; doing so makes it impossible to intentionally pass `0` and violates predictability.
- **Serialization Corruption (Proven in Code):**
  1. **Large Integer Precision Loss:** In Node.js/JS, `JSON.parse('{"value": 9999999999999999999999999}').value == JSON.parse('{"value": 9999999999999999999999998}').value` evaluates to **`true`**!
  2. **IEEE-754 Floating-Point Drift:** `JSON.parse('{"value": 0.1}').value + JSON.parse('{"value": 0.2}').value` returns **`0.30000000000000004`**.
  - **Canonical Fix:** Serialize >53-bit integers (64-bit ints in JSON) and exact decimals (currency, financial ratios, scientific precision) as **JSON strings** (`"0.1"`, `"9223372036854775807"`) so clients parse them into `BigInt` / `Decimal.js` / `decimal.Decimal` without lossy native JSON parsing. Even if your server uses Python 3 (arbitrary-precision ints), **clients in JS/Go/Java still break** if you emit raw huge JSON numbers!

### 3.3 Strings
- **Versatility:** Primary type for text, unique IDs, Base64 binary payloads, and string-encoded big/decimal numbers.
- **Bounds & Storage Math (Code Points vs. Bytes):**
  - Round maximum lengths **up** generously; shrinking or expanding limits later hurts consumers' storage schemas.
  - Because 1 Unicode character != 1 byte on disk, measure API limits in Unicode code points and allocate worst-case **UTF-32 (4 bytes per character)** in storage planning.
  - **Reject, Never Silently Truncate:** If input exceeds max length (or contains trailing junk like `"10sec"` when a number is expected), return `400 Bad Request`. Silent truncation destroys data unpredictably and forces consumers to guess which fields truncate vs. reject.
- **Default Values:** If `""` is invalid for the field, `""` (or omission) can trigger the default. If `""` is a valid explicit choice, support a documented sentinel like `"default"` or require explicit omission/`null`.
- **Encoding & Unicode Normalization (Critical Wire Trap):**
  - Standardize on **UTF-8** everywhere (even for Japanese-only APIs: UTF-16 breaks universal JSON/HTTP tooling and interoperability).
  - **The Byte-Equivalence Trap:** Visually identical character `"è"` has TWO different UTF-8 byte sequences: precomposed `U+00E9` (`è`) vs. decomposed `U+0065` + `U+0301` (`e` + combining accent). Exact byte matching treats them as different keys/IDs!
  - **Mandatory Rule:** Require **UTF-8 encoded in Unicode Normalization Form C (NFC)**. Reject non-NFC strings (recommended globally, **mandatory `T1`** for any string acting as an identifier or map key).

### 3.4 Enumerations
- **Why Classic Enums Hurt Web APIs:**
  1. **Opaque Numeric Wire Values:** Protobuf/numeric enums (`Color.Blue = 2`) turn logs and raw payloads into unreadable magic numbers (`eyeColor: 2`).
  2. **Client-Server Coupling on Additions:** Adding `Color.Hazel = 4` on the server breaks or confuses older clients that lack the local enum mapping until they upgrade SDKs. With strings (`"hazel"`), an unknown value is still self-describing.
- **Canonical Book Rule:** Avoid enums when a **server-validated `string`** works instead, especially when values will grow over time or an external standard exists (e.g., use IANA MIME strings `"application/pdf"`, `"application/msword"`, or BCP-47 language tags `"en-US"`, `"ar-EG"` instead of custom enums).

### 3.5 Lists (Arrays)
- **Rule of Thumb (Atomic Value Semantics):** Treat a list field as if it were a **JSON-encoded string** (`"[\"history\",\"science\"]"`). You would never expose an API to mutate character #3 of a string; likewise, **never allow updating or deleting a single list item by index**. Replace the entire list atomically.
- **No Dual-Entry-Point Mutations:** Even if backed by a normalized SQL join table (`BookCategories`), never allow editing a list both inline on `Book` AND via a separate `UpdateBookCategory` endpoint. Concurrent edits bypass even `ETag` isolation and corrupt state.
- **Homogeneity:** Keep every list strictly single-type (never mix strings and numbers, especially since big/decimal numbers may be serialized as strings).
- **Bounds (Dual Limit):** Bound BOTH max element count AND max size per element; reject overflow (never truncate). If size can grow unbounded, **promote the list to a Subcollection** of resources (or use Intra-Resource Pagination in Ch 21 as a last resort).
- **Default Value Trap (`[]` vs. `null`):** Because an empty list `[]` is almost always a valid intentional value, formats that collapse `[]` and `null` leave no clean way to ask for "server default" on update. Either apply defaults strictly on creation or promote to a subcollection.

### 3.6 Maps vs. Custom Data Types
Both serialize as JSON objects, but serve opposite purposes:

| Aspect | Custom Data Type (`SecurityConfig`) | Dynamic Map (`Map<string, string>`) |
|---|---|---|
| **Schema** | Predefined, fixed keys and per-field types. | Arbitrary keys unknown at API design time; keys vary per resource instance (e.g., `GroceryItem.ingredientAmounts`). |
| **Bounds** | Bounded naturally by its static schema. | **MUST bound:** max entry count + max key length (~100 chars) + max value length (~500 chars). Avoid a single "total characters" cap (slippery slope to dumping blobs in maps). |
| **Key Type** | Static identifier names. | **Always `string` (UTF-8 NFC)**. Never numeric keys (float/precision issues). |
| **Defaults** | Per-field defaults. | Cleanly distinguishes `{}` (explicitly empty map) from `null` (use default) in almost all formats. |

---

## 4. Deep Edge-Case Dissection & Exercise Traps (Ch 5.8)

1. **UTF-16 for a Japanese-Only API?** Still choose **UTF-8**. Even though Japanese Kanji takes 3 bytes in UTF-8 vs. 2 bytes in UTF-16, UTF-8 is the universal standard of JSON (`RFC 8259`), HTTP tooling, and polyglot SDKs; UTF-16 breaks standard parsers and introduces BOM/endianness (`UTF-16LE` vs. `UTF-16BE`) bugs.
2. **Disabling 24-Hour Archiving:** Do NOT name the field `disableAutoArchive` (negative boolean) AND question whether a boolean is even right: users will soon want 48 hours, 7 days, or never. Prefer `archiveAfterHours: number | null` (or `messageRetentionDuration`) so common and future cases work cleanly.
3. **Python 3 Server Emitting Big Ints to JSON?** **Still serialize >53-bit integers as JSON strings!** API serialization must protect the *weakest* consumer language (JavaScript `Number`), not the server's native capabilities.
4. **Chat Room Native Language:** Do NOT use a custom enum (`1=EN, 2=ES`). Use a `string` validated against **BCP-47 / ISO 639-1** standard codes (`"en"`, `"ar-EG"`, `"ja"`).
5. **Uneven Map Value Sizes:** Prefer explicit per-key and per-value bounds; if one value genuinely dwarfs others (e.g., a large payload alongside small flags), extract the large item into its own field or a **Singleton Sub-Resource** (Ch 12) instead of adopting a loose total-character map cap.

---

## 5. Cross-Chapter Contracts

- **Ch 5 -> Ch 6 (IDs):** String IDs + UTF-8 NFC leads directly to ASCII-only Crockford Base32 identifiers.
- **Ch 5 -> Ch 8 (`FieldMask`):** The 4-state distinction (`value` / `zero` / `null` / `missing`) is the exact foundation for implicit masks and deleting dynamic map keys via explicit `FieldMask` + omitted key.
- **Ch 5 -> Ch 12 (Singletons):** When a `SecurityConfig`-like custom data type grows too large, sensitive, or volatile, promote it from an inline custom type to a Singleton Sub-Resource.
- **Ch 5 -> Ch 16 (Polymorphism):** Polymorphic `type` discriminators follow Ch 5's string-over-enum rule.

---

## 6. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** Reject silent truncation, serialize big ints (>53-bit) and exact decimals as strings in JSON, enforce UTF-8 NFC on IDs/map keys, prefer server-validated strings over enums, keep lists atomic and bounded, bound map count + key + value lengths.
- **2026 Bridge:** In OpenAPI 3.1 / JSON Schema 2020-12, express string-encoded integers with `type: string, format: int64` (matching Google's Protobuf JSON mapping) and exact decimals with `type: string, pattern: "^-?\\d+(\\.\\d+)?$"`. For **closed, truly immutable sets** (e.g., HTTP methods), string-valued OpenAPI `enum` is fine (`T3`), provided clients treat unknown future values defensively (`x-extensible-enum` / open union).
- **Audit Codes:** `API-030` (Undefined null vs. missing vs. zero-value contract), `API-031` (Negative boolean field name), `API-032` (Numeric type used for non-arithmetic ID/token), `API-033` (Raw JSON number for >53-bit int or currency/decimal), `API-034` (Silent string/list truncation instead of `400` rejection), `API-035` (Missing UTF-8 NFC normalization check on IDs or map keys), `API-036` (Numeric wire enum instead of self-describing string), `API-037` (Unbounded list or map field), `API-038` (Dual mutation entry points or index-based mutation on a list), `API-039` (Heterogeneous array mixing types).

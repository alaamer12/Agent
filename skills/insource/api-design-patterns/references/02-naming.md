# 02: Naming (Chapter 3)

## 1. First-Principles Motivation (The "Why")

In compiled private code, variable and function names vanish at compile or minification time, and an IDE refactor can rename every call site in seconds. In a **Web API**, names are permanent public wire tokens consumed by private source code you cannot see or update. Renaming a public API field is like changing your phone number: you cannot reach every caller, and even those you reach may be too busy to update their address books.

---

## 2. Cross-System & Linguistic Semantics

### Good Name Attributes (3 of the 4 API Pillars)
A name cannot be "operational" (it does not execute), so good names balance three forces:

1. **Expressive:** Immediately conveys *what* it names to a reader who lacks your team's tribal context. Watch out for domain collisions: `topic` means pub/sub channels in Kafka/RabbitMQ *and* latent clusters in NLP topic modeling. If an API spans both, disambiguate (`messaging_topic` vs. `model_topic`).
2. **Simple:** Every word must earn its keep. Do not bloat (`UserSpecifiedPreferences`) and do not strip vital scope (`Preferences` when system/admin preferences may arrive later). Sweet spot: `UserPreferences`.
3. **Predictable (Axiom of Consistency):** **Use the same name for the same concept everywhere, and different names for different concepts.** Mixing `message.topic` on a resource with `messagingTopic` in `PurgeTopic()` forces consumers to wonder whether two different concepts exist and breaks educated guessing.

### Language: American English Universally
- Standardize on **American English** spelling (`color` not `colour`, `BookStore` not `Libreria`) even if your primary audience is in France, Egypt, or Japan.
- **Why:** Consumer engineering teams integrate dozens of APIs globally; American English is the shared interoperability layer and stays cleanly inside ASCII.
- **Documentation exception:** Generated human docs and comments may be localized into any language without changing the wire identifiers.
- **Future-proofing through deliberate generality:** Prefer `image_uri` over `jpeg_uri` so supporting PNG/WebP later never creates a misleading field name.

### Grammar Rules

1. **Imperative Mood for Actions (Commands, Not Questions):**
   - Standard and custom actions MUST read like drill-sergeant orders (`CreateBook`, `DeleteWeatherReading`, `ArchiveLogEntry`).
   - **Avoid Indicative Mood** (`isValid()`, `hasAccess()`): on a Web API, `isValid()` misleads callers into thinking it might be a local check AND leaves the response shape ambiguous (boolean? error list?). Prefer `GetValidationErrors()` or `ValidateDocument()` where the response shape is unambiguous.

2. **Prepositions Are API Smells (`with`, `to`, `for`):**
   - Resource or RPC names containing prepositions (e.g., `BookWithAuthor`, `ListBooksWithAuthors`) signal a combinatorial explosion: add `Publisher` and you get `ListBooksWithAuthorsAndPublishers` (30+ RPCs).
   - **Fix:** Solve inclusion/embedding via `FieldMask` / views (Ch 8) or query parameters, not prepositional resource/method variants.
   - *Nuance:* Not an absolute ban on all prepositions in scalar fields (`bits_per_second` is fine), but treat every preposition in a resource or RPC name as a design smell requiring investigation.

3. **Pluralization (Never Assume `singular + "s"`):**
   - Resource types are **singular** (`Book`, `Author`, `Person`, `Foot`, `Octopus`).
   - Collection path segments and list RPCs are **plural** (`/books/1234`, `/feet/1234`, `/people/1234`, `/octopuses/1234`).
   - Never auto-pluralize blindly by appending `"s"` (produces broken `/foots`, `/persons`, `/octopuss`). Follow standard American English grammar and lock irregular plurals explicitly in the contract.

### Syntax Rules

1. **Casing (Pick Per-Layer Standard and Never Mix):**
   - **Protobuf / gRPC:** `UpperCamelCase` for messages/RPCs (`UserSettings`), `snake_case` for fields (`first_name`).
   - **OpenAPI / JSON REST:** `UpperCamelCase` for schemas, `camelCase` for fields (`firstName`).
   - **Never mix casings for the same component tier** (naming a Protobuf message `user_settings` fools readers into thinking it is a field).

2. **Reserved Keywords Across Target Languages:**
   - Avoid keywords across common consumer languages (`from`, `to`, `class`, `import`, `type`, `default`, `in`, `string`).
   - Replace generic keywords with richer domain nouns: instead of `from`/`to` (`from` is a Python keyword!), use `sender`/`recipient` (messaging) or `payer`/`payee` (payments). Even if today's client is JS-only, avoiding cross-language keywords costs almost nothing and saves future SDKs.

---

## 3. Context, Units & Rich Data Types

### Context Cuts Both Ways
Names inherit meaning from their API context (`book` = noun in Library API, verb in Flight API; `record` = meaningful in Audio API, vague alone). Always evaluate a name *inside* the surrounding API context so context clarifies rather than misleads.

### Primitives Need Units; Multi-Value Concepts Need Rich Types
- **Ambiguous scalar:** `AudioClip.size` and `Image.size` (bytes? seconds? megapixels?).
- **Unit-suffixed scalar:** `sizeBytes`, `sizeMegapixels`, `durationSeconds`.
- **Avoid Primitive Obsession:** Do NOT cram structured multi-number concepts into formatted unit strings like `dimensionsPixels: "1024x768"` that force custom string parsing. Use a richer composite type:

```typescript
interface Image {
  content: string;
  sizeBytes: number;
  dimensions: Dimensions;
}

interface Dimensions {
  lengthPixels: number;
  widthPixels: number;
}
```

---

## 4. Deep Edge-Case Dissection & Famous Case Studies

### Case Study 1: Subtle Semantic Omission (`pageSize` vs. `maxPageSize` - The Krispy Kreme Trap)
- If you order "10 donuts" and receive 8, you assume the shop ran out. If you ask for "up to 10 donuts", getting 8 (or even 0) is unsurprising.
- Historically, Google APIs named the pagination input `pageSize` instead of `maxPageSize`. Those **3 missing characters (`max`)** repeatedly caused consumers to stop paginating early whenever `results.length < pageSize`, silently dropping data!
- **Lesson:** When an input is a ceiling, lower bound, or estimate, encode that exact contract in the name (`maxPageSize`, `resultCountEstimate`).

### Case Study 2: Missing Units (NASA Mars Climate Orbiter, 1999)
- Lockheed Martin output `impulse` in US `lbf-s` (pound-force seconds); NASA consumed `impulse` as SI `N-s` (Newton seconds, 1 lbf-s = 4.45 N-s). The orbiter plunged to 35 miles (below its 50-mile survival floor) and burned up.
- Naming the contract `impulsePoundForceSeconds` vs. `impulseNewtonSeconds` makes piping output directly into input immediately visibly wrong.

### Exercise Insights (Ch 3.7 Deep Traps)
1. **Recurring Schedules (`seconds` vs. Calendar Units):** Storing `"once per month"` as `intervalSeconds` is **semantically broken** because months vary (28/29/30/31 days), plus leap years and DST shifts. Model calendar recurrence explicitly (`unit: "month"`, `count: 1`, or a structured `RecurrenceRule` interface) rather than collapsing human calendar concepts into raw seconds.
2. **Subtle Binary vs. Decimal Unit Collisions (`sizeGB` vs. `bandwidthLimitGib`):** Mixing decimal gigabytes (`GB` = 10^9 bytes) and binary gibibits (`Gib` = 2^30 bits) with single-letter case differences (`B` vs. `b`, `G` vs. `Gi`) is dangerously error-prone. Spell units out cleanly (`sizeGigabytes`, `bandwidthLimitGibibits` or standardize on `Bytes`/`Bits` with explicit binary/decimal naming).

---

## 5. Trade-Offs & Anti-Use Cases

- **Verbosity vs. Clarity:** Over-qualifying every field (`userAccountEmailAddressString`) hurts readability; stop adding qualifiers the instant the context makes meaning unambiguous.
- **Breaking Renames:** Even if a shipped name is slightly awkward, fixing it in-place is a breaking change (Ch 24). Weigh annoyance against ecosystem breakage before renaming.

---

## 6. Cross-Chapter Contracts

- **Ch 3 -> Ch 5 (Data Types):** Positive boolean naming (`allowChatbots`) and string units tie directly into default-value semantics.
- **Ch 3 -> Ch 7/21 (Standard Methods & Pagination):** Directly mandates `maxPageSize` and `resultCountEstimate`.
- **Ch 3 -> Ch 13/14 (Relationships):** Enforces `*Id` suffix for references and singular-owner + plural-target naming (`ListGroupUsers`, `ListUserGroups`).

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** American English, imperative actions, no prepositions in resource/method names, unit-suffixed primitives, rich composite types for structured measurements, cross-language keyword avoidance.
- **2026 Bridge:** Enforce casing, pluralization, reserved-word checks, and unit-suffix rules automatically via **Spectral** (OpenAPI) or **AIP Linter / Buf** (Protobuf) in CI.
- **Audit Codes:** `API-010` (Non-American English or mixed-language identifiers), `API-011` (Indicative mood RPC name like `isValid`), `API-012` (Preposition smell in resource/RPC name), `API-013` (Unitless ambiguous numeric field like `size` or `timeout`), `API-014` (Misleading ceiling/estimate omission like `pageSize` or exact-sounding `totalCount`), `API-015` (Reserved language keyword used as field name), `API-016` (Mixed casing within same schema tier), `API-017` (Primitive obsession encoding structured values in strings).

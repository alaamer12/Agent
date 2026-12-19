# 08: Custom Methods (Chapter 9)

## 1. First-Principles Motivation (The "Why")

Standard methods cover ~90% of resource-oriented APIs, but forcing the remaining ~10% into CRUD breaks the spirit of predictability. Classic breaking point: **State Transitions with Side Effects** (e.g., sending a draft email).

### Why `PATCH /emails/1 { state: "sent" }` Is an Anti-Pattern
1. **Conflated Intent:** Updating scalar content (`subject`) and triggering an irreversible state transition (`send`) are conceptually distinct operations. `state` should be server-managed (output-only), not client-written.
2. **Hidden Side Effects & Downstream Dependencies:** Updating `subject` touches only your database. Setting `state: "sent"` suddenly connects to external SMTP servers, introduces multi-second latency spikes, and creates partial-failure modes inside a standard `Update` method whose contract guarantees zero side effects and predictable latency!
3. **Why Resource-Shuffling Isn't Always Better:** You *could* eliminate custom methods by inventing `EmailDraft` + immutable `Email` (where `CreateEmail` sends via SMTP), but that still hides an external side effect inside a standard `Create` and contorts your resource model just to worship REST purity. Standard methods are a means to an end (operational, expressive, simple, predictable), not dogma.

---

## 2. Formal Contract & Wire Mechanics

### HTTP Mapping Syntax (`POST` + Colon `:`)
```text
POST  /  rockets / 1234567  :  launch
----     -----------------  -  ------
Verb     Target Resource    Sep Action
```

- **HTTP Verb:** Almost always **`POST`**. **NEVER `PATCH`**. Use **`GET`** ONLY if the custom method is strictly read-only, safe, and idempotent (e.g., `GET /operations/*:wait`, `GET /messages/*:listRevisions`, `GET /chatRooms:batchGet`; otherwise consider a Singleton Sub-Resource in Ch 12). Use **`DELETE`** only in rare explicit delete variants (`DELETE /messages/*:deleteRevision`).
- **Colon Separator (`:`):** MUST use `:` (NOT `/`) between the resource/collection path and the action verb (`/rockets/1234:launch`, never `/rockets/1234/launch`). A `/` is structurally ambiguous with a child subcollection or singleton sub-resource.
- **Naming Convention:** Strictly imperative `<Verb><Noun>` (`LaunchRocket`, `SendEmail`, `UnsendEmail`, `ArchiveDocument`). **No prepositions** (`CreateRocketForMars` is banned -- custom methods are NOT a backdoor for parameterizing standard methods!).

### Side Effects Are Explicitly Welcome (and Documented)
Unlike standard methods, custom methods have zero prohibition on side effects: calling external SMTP/payment gateways, mutating multiple resources, launching background jobs, or returning LROs. Document every side effect explicitly.

---

## 3. Targeting Rules: Resource vs. Collection vs. Multi-Parent Wildcard

| Scope of Action | Target | Canonical HTTP Path | Example |
|---|---|---|---|
| **Single Resource** | Resource instance | `POST /{id=users/*/emails/*}:send` | `SendEmail` (1 email) |
| **Whole Parent + Sub-data** | Parent resource | `POST /{id=users/*}:export` | Export user profile + all their data |
| **Multiple Items of One Collection** | Collection | `POST /{parent=users/*}/emails:export` | `ExportEmails` (NOT `users/1:exportEmails`) |
| **Multiple Items Across Parents** | Wildcard `-` collection | `POST /users/-/emails:archive` | Archive emails across multiple users (IDs in body) |

---

## 4. Stateless Custom Methods & Future-Proofing Trap

Sometimes data privacy regulations (e.g., GDPR) or pure computation require an API method that stores **zero state** (e.g., on-the-fly text translation or email format validation):

```typescript
abstract class TranslationApi {
  // Purely stateless (rare - usually only for free utilities)
  @post("/text:translate")
  TranslateText(req: TranslateTextRequest): TranslateTextResponse;

  // Anchored to a billing/permission container (common in production)
  @post("/{parent=projects/*}/text:translate")
  TranslateProjectText(req: TranslateProjectTextRequest): TranslateTextResponse;

  // Anchored to a domain resource (future-proof for custom ML models/glossaries)
  @post("/{id=translationModels/*}/text:translate")
  TranslateWithModel(req: TranslateWithModelRequest): TranslateTextResponse;
}
```

### The Stateless Trap (Ch 9.3.3 & Exercise 3)
Purely stateless top-level endpoints (`/text:translate`) look clean on Day 1, **but paint you into a corner** the moment you need:
1. Per-tenant billing, quotas, or IAM permissions (needs a `projects/*` or `organizations/*` parent anchor).
2. Domain customization (e.g., medical translation models, user-uploaded glossaries -> needs `translationModels/*` resource anchor).
Retrofitting an unanchored stateless endpoint to require a parent/resource ID later is a breaking change. Anchor early unless the method is genuinely free and permanently context-free (like `POST /emailAddress:validate`).

---

## 5. Deep Edge-Case Dissection & Exercise Traps (Ch 9.5)

1. **What if creating a resource inherently requires a side effect?** Keep `Create` pure if you can split "draft/configure" (`CreateEmail`) from "trigger side effect" (`SendEmail`), OR if creation itself is an async multi-system workflow (like provisioning a cloud VM), return an LRO (Ch 10) or model the trigger as a Custom Method so standard `Create` expectations are never violated silently.
2. **Custom Methods as Duct Tape (The #1 Misuse):** Poorly designed APIs use custom methods everywhere (`CreateUserAndSendWelcome`, `UpdateUserEmail`, `FetchActiveUsers`) to hide a broken resource layout. Before adding ANY custom method, prove why a Standard Method + proper Resource Layout (or `FieldMask` / `Filter`) cannot cleanly express it.

---

## 6. Cross-Chapter Contracts

- **Ch 9 -> Ch 10 (LRO):** Slow custom methods (`:export`, `:analyze`, `:backup`) return `Operation<Response, Metadata>`.
- **Ch 9 -> Ch 11 (Jobs):** Heavily parameterized recurring custom methods evolve into `Job` resources + parameterless `POST :run`.
- **Ch 9 -> Ch 15, 17, 18, 19, 20, 23, 25, 28:** `:add`/`:remove`, `:copy`/`:move`, `:batch*`, `:purge`, `:write`, `:import`/`:export`, `:undelete`/`:expunge`, `:createRevision`/`:restoreRevision`/`:deleteRevision`/`:listRevisions` all obey Ch 9's `:` syntax.

---

## 7. Canonical Book Rule vs. Modern 2026 Bridge & Audit Codes

- **Book Rule:** `POST` + `:` separator (`/{target}:action`), imperative `<Verb><Noun>`, collection-targeted for multi-resource actions, `-` wildcard across parents, anchor stateless methods to billing/model resources when future state is plausible.
- **2026 Bridge:** Matches **Google AIP-136** verbatim. Note for OpenAPI/Express/FastAPI/Nginx routers: ensure your URL router treats literal `:action` suffixes as static path segments (not dynamic path parameters like Express `:id`!) -- configure explicit regex or dedicated route registration order.
- **Audit Codes:** `API-070` (State transition with side effects hidden inside `PATCH` standard update), `API-071` (Custom method uses `/` instead of `:` creating path ambiguity), `API-072` (Custom method uses `PATCH` HTTP verb), `API-073` (Collection-wide action attached to parent resource like `users/1:exportEmails` instead of `users/1/emails:export`), `API-074` (Custom method used as duct tape to parameterize a standard method with prepositions), `API-075` (Unanchored stateless method lacking billing/permission parent where tenant scoping is needed).

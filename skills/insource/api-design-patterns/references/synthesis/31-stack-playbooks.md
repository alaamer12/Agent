# 31: Polyglot Stack Playbooks (TS / Python / Go / Rust / C#)

Translate the 30 chapters cleanly into idiomatic production code across five major backend ecosystems without violating wire contracts.

---

## 1. TypeScript (OpenAPI 3.1 + Zod + Hono / Fastify)

- **Exact 64-bit / Decimal Safety:** Validate string-encoded decimals and `int64` with Zod regex + `BigInt`/`Decimal.js` transforms; never accept raw JS `number` for money or >53-bit ints.
- **Unicode NFC & Strict Bounds:** Apply `.refine((s) => s === s.normalize("NFC"), "Must be UTF-8 NFC")` on IDs and map keys; never `.slice()` (truncate) over-length inputs!
- **Custom `:` Routing Gotcha (Express/Hono):** Express treats `:action` as a path parameter! Register explicit regex routes or custom dispatch middleware so `POST /chatRooms/:id\\:archive` maps cleanly to `ArchiveChatRoom`.
- **Dynamic Map Key Deletion (`FieldMask`):** Check `Object.prototype.hasOwnProperty.call(body.settings, key)` to distinguish explicit `null` from omitted key (`undefined` -> delete key!).
- **Error Envelope:** Central `onError` middleware emitting `Content-Type: application/problem+json` (`RFC 9457`).

```typescript
// Hono / Zod snippet: strict NFC + FieldMask dynamic map deletion
const NfcString = (max: number) =>
  z.string().max(max).refine((v) => v === v.normalize("NFC"), {
    message: "String must be UTF-8 NFC normalized",
  });

function applyDynamicMapPatch(
  target: Record<string, unknown>,
  patch: Record<string, unknown> | undefined,
  maskKeys: string[],
) {
  for (const key of maskKeys) {
    if (!patch || !Object.prototype.hasOwnProperty.call(patch, key)) {
      delete target[key]; // Explicit FieldMask + omitted key -> REMOVE key!
    } else {
      target[key] = patch[key]; // Explicit value OR explicit null -> SET!
    }
  }
}
```

---

## 2. Python (FastAPI + Pydantic v2 / Django DRF)

- **Critical Python Trap (`null` vs. `missing` in PATCH!):** Never use `payload.get("description")` or raw Pydantic defaults alone! In Pydantic v2, ALWAYS inspect **`model.model_fields_set`** (exact set of fields present in the raw JSON body) to separate:
  - Field absent from `model_fields_set` -> **Missing** (untouched in implicit PATCH, OR **delete key** if explicitly named in `fieldMask`!).
  - Field in `model_fields_set` with value `None` -> **Explicit `null`**!
- **Exact Decimals & 64-bit Ints:** Serialize `Decimal` and `int64` to JSON strings (`PlainSerializer(str, return_type=str)`) even though Python 3 handles arbitrary precision natively (protecting JS clients!).
- **Unicode NFC Check:** `unicodedata.is_normalized("NFC", value)` -> raise `400` if `False` (never silently normalize IDs if strict contract requires rejection, or document behavior clearly).
- **Repeated Query Params (`FieldMask`):** In FastAPI, declare `field_mask: list[str] = Query(default=[], alias="fieldMask")` so `?fieldMask=title&fieldMask=settings.theme` parses cleanly without comma splitting.
- **Dedup Middleware:** Store `(tenant_id, endpoint, idempotency_key, sha256_hash, status, response_body)` in the **same PostgreSQL transaction** as the resource write (using `SELECT ... FOR UPDATE` or unique constraint for in-flight `409` protection).

```python
import unicodedata
from pydantic import BaseModel, field_validator

class UpdateChatRoomBody(BaseModel):
    title: str | None = None
    description: str | None = None
    settings: dict[str, str | None] | None = None

    @field_validator("title")
    @classmethod
    def check_nfc(cls, v: str | None) -> str | None:
        if v is not None and not unicodedata.is_normalized("NFC", v):
            raise ValueError("title must be UTF-8 NFC normalized")
        return v

def apply_patch(room: dict, body: UpdateChatRoomBody, explicit_mask: list[str] | None):
    mask = explicit_mask if explicit_mask else list(body.model_fields_set)
    for field in mask:
        if field in body.model_fields_set:
            room[field] = getattr(body, field)  # Explicit value or explicit None
        else:
            room.pop(field, None)               # Explicit mask + missing -> remove
```

---

## 3. Go (`net/http` 1.22+ / Connect-RPC / Protobuf + AIP)

- **Native AIP Alignment:** Go + Protobuf (`google.api.http` + `google.protobuf.FieldMask` + `google.longrunning.Operation` + `buf breaking` + `api-linter`) is the native home of the book's patterns!
- **Protobuf v3 Presence:** Always declare scalar fields where `missing` vs. `zero-value` matters using **`optional`** (supported in Proto3 since v3.15 / Editions 2023) so `req.Title == nil` cleanly distinguishes unset from `""` -- never invert boolean names (`disallow_*`) as a workaround!
- **JSON `int64` Mapping:** `protojson` automatically encodes `int64`/`uint64` as JSON strings per the Proto3 JSON spec (automatically preventing JS precision loss!).
- **Unicode NFC:** Validate with `golang.org/x/text/unicode/norm` (`norm.NFC.IsNormalString(s)`).
- **Raw Body Digest (`RFC 9421`/`9530`):** Read `r.Body` once via `io.ReadAll(io.LimitReader(r.Body, maxBytes))`, compute `sha256.Sum256(rawBytes)` for `Content-Digest`, then reset `r.Body = io.NopCloser(bytes.NewReader(rawBytes))` before JSON decoding -- NEVER hash re-marshaled structs!
- **Filtering:** Use `cel-go` or an AIP-160 AST parser translating strictly into parameterized SQL (`$1, $2`).

```go
// net/http — read the body ONCE; the same raw bytes feed the signature digest AND the decoder.
raw, err := io.ReadAll(io.LimitReader(r.Body, maxBodyBytes))
if err != nil {
	writeProblem(w, http.StatusRequestEntityTooLarge, "PAYLOAD_TOO_LARGE")
	return
}
defer r.Body.Close()

sum := sha256.Sum256(raw) // Content-Digest component — NEVER hash re-marshaled structs!

var in renameRequest
dec := json.NewDecoder(bytes.NewReader(raw))
dec.DisallowUnknownFields() // mass assignment rejected at the boundary
if err := dec.Decode(&in); err != nil {
	writeProblem(w, http.StatusBadRequest, "VALIDATION_FAILED")
	return
}
if !norm.NFC.IsNormalString(in.DisplayName) { // Unicode NFC enforcement
	writeProblem(w, http.StatusBadRequest, "NON_NFC_STRING")
	return
}
```

---

## 4. Rust (Axum + Serde + Tower)

- **3-State Patch Fields (Zero-Ambiguity Type System!):** Use a custom enum to model `Missing` vs. `Null` vs. `Value(T)` at compile time:

```rust
#[derive(Debug, Default)]
pub enum PatchField<T> {
    #[default]
    Missing,       // Key omitted from JSON
    Null,          // Key set explicitly to null
    Value(T),      // Key set to concrete value
}
```

- **Exact Decimals & 64-bit Ints:** Use `rust_decimal::Decimal` with `#[serde(with = "rust_decimal::serde::str")]` and `serde_with::DisplayFromStr` for `i64` IDs/counters.
- **Tower Middleware Stack:** Compose `RFC 9421` signature verification (over raw `Bytes` body), rate-limiting (`429` + `Retry-After` integer seconds), and `Idempotency-Key` deduplication as clean Tower layers.
- **Unicode NFC:** Check with `unicode_normalization::is_nfc(s)`.
- **Opaque Cursor Tokens:** Serialize cursor struct -> encrypt with `aes-gcm` (12-byte random nonce + authenticated tag) -> `base64::engine::general_purpose::URL_SAFE_NO_PAD`.

---

## 5. C# / .NET (ASP.NET Core Minimal APIs / Controllers)

- **Built-In `RFC 9457 Problem Details`:** Enable `builder.Services.AddProblemDetails()` and `app.UseExceptionHandler()` / `app.UseStatusCodePages()` so even framework `405` and `400` responses emit uniform `application/problem+json`.
- **Null vs. Missing in `PATCH`:** Inspect `JsonElement` / `JsonObject` (`obj.ContainsKey("test")`) or wrap patch DTO fields in a `PatchValue<T>` converter (`IsSpecified` + `Value`), avoiding plain nullable properties that collapse missing and `null`.
- **String-Encoded Decimals & `long`:** Use `JsonNumberHandling` / custom `JsonConverter<decimal>` and `JsonConverter<long>` writing strings for public JSON contracts.
- **Unicode NFC:** Check `value.IsNormalized(NormalizationForm.FormC)`.
- **Cryptographic IDs & Signatures:** Use `RandomNumberGenerator.GetBytes(sizeBytes)` (never `System.Random`!) and `NSec` / `ECDsa` / `RSA` for `RFC 9421` signatures.

```csharp
// ASP.NET Core minimal API — RFC 9457 everywhere + strict unknown-field rejection + allowlisted response DTO.
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddProblemDetails();
builder.Services.ConfigureHttpJsonOptions(o =>
    o.SerializerOptions.UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow);

var app = builder.Build();
app.UseExceptionHandler();   // framework 400/405 also emit application/problem+json
app.UseStatusCodePages();

app.MapPost("/api/v1/users", async (CreateUserRequest req, UserService svc, CancellationToken ct) =>
{
    var user = await svc.CreateUserAsync(req, ct);      // narrow validated input only
    return Results.Created($"/api/v1/users/{user.Id}", UserResponseDto.From(user)); // public fields only
});
```

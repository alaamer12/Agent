# Examples 01: Naming, Hierarchy & Data Types (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Ambiguous Names, Units & Preposition Smells (Ch 3)

### BEFORE (Unitless Numbers, Indicative Verbs & Prepositional Explosion)
```typescript
abstract class MediaApi {
  @get("/booksWithAuthors")              // Preposition smell -> 30+ combinatorial RPCs!
  ListBooksWithAuthors(): BookWithAuthor[];

  @post("/audio/isValid")                // Indicative mood -> ambiguous return shape!
  IsValidAudio(req: { id: number; from: string }): boolean; // `from` is Python keyword!
}

interface MediaAsset {
  size: number;                          // Bytes? Seconds? Megapixels?
  dimensionsPixels: string;              // Primitive obsession: "1024x768"
  disallowDownload: boolean;             // Double-negative cognitive load
}
```

### AFTER (Imperative, Unit-Safe, Rich Composite Types)
```typescript
abstract class MediaApi {
  @get("/books")
  ListBooks(req: { fieldMask?: string[]; maxPageSize?: number; pageToken?: string }): ListBooksResponse;

  @post("/{id=audioClips/*}:validate")   // Imperative custom action
  ValidateAudioClip(req: { id: string; senderId: string }): ValidationReport;
}

interface MediaAsset {
  id: string;
  sizeBytes: number;
  dimensions: { lengthPixels: number; widthPixels: number };
  allowDownload: boolean;
}
```

---

## Contrast 2: Deep Hierarchy & Mutable Parent Path (Ch 4 & Ch 6)

### BEFORE (5-Level Chain + Mutable Shelf Parent)
```http
GET /universities/u1/schools/s2/courses/c3/semesters/f26/documents/d4
GET /shelves/sh1/books/b9   # Moving book b9 to shelf sh2 BREAKS its permanent ID!
```

### AFTER (Shallow Ownership-Only Hierarchy + Mutable References)
```http
GET /universities/u1/courses/c3/documents/d4
# Course carries: { schoolId: "universities/u1/schools/s2", year: 2026, semester: "fall" }

GET /books/b9
# Book carries mutable reference: { shelfId: "shelves/sh2" }
```

---

## Contrast 3: JSON Big-Int / Decimal Corruption & Unicode NFC Collisions (Ch 5)

### BEFORE (Raw IEEE-754 Numbers & Unnormalized Keys)
```json
// Wire response sent to Node.js / Browser client:
{
  "accountId": 9999999999999999999999999,
  "priceUsd": 0.1,
  "taxUsd": 0.2
}
```

**Runtime Failure Trace in JS Client:**
```js
JSON.parse('{"id":9999999999999999999999999}').id === JSON.parse('{"id":9999999999999999999999998}').id
// -> true  (SILENT ACCOUNT COLLISION!)
0.1 + 0.2
// -> 0.30000000000000004 (FINANCIAL RECONCILIATION DRIFT!)

// Decomposed vs. precomposed Unicode map keys:
// "caf\u0065\u0301" !== "caf\u00e9" -> duplicate visually identical map keys!
```

### AFTER (String-Encoded Exact Numbers, String IDs & Strict UTF-8 NFC)
```json
{
  "accountId": "accounts/AHM6A83HENMP~",
  "priceUsd": "0.10",
  "taxUsd": "0.20"
}
```

**Automated Test Assertion:**
```ts
test("rejects non-NFC map key and preserves exact decimal arithmetic", async () => {
  const badRes = await api.patch("/items/i1", {
    ingredientAmounts: { ["cafe\u0301"]: "5 g" }, // NFD decomposed!
  });
  expect(badRes.status).toBe(400);
  expect(badRes.body.code).toBe("NON_NFC_STRING");

  const invoice = await api.post("/invoices", { priceUsd: "0.10", taxUsd: "0.20" });
  expect(invoice.status).toBe(201);
  expect(invoice.body.totalUsd).toBe("0.30"); // Exact string, never 0.30000000000000004!
});
```

**Same contract — Python (pytest + httpx):**
```python
def test_rejects_non_nfc_key_and_preserves_exact_decimals(client):
    bad = client.patch("/items/i1", json={"ingredientAmounts": {"café": "5 g"}})  # NFD key!
    assert bad.status_code == 400
    assert bad.json()["code"] == "NON_NFC_STRING"

    inv = client.post("/invoices", json={"priceUsd": "0.10", "taxUsd": "0.20"})
    assert inv.status_code == 201
    assert inv.json()["totalUsd"] == "0.30"  # exact decimal string — float would drift!
```

**Same contract — Go (`net/http/httptest`):**
```go
func TestRejectsNonNFCKeyAndPreservesDecimals(t *testing.T) {
	bad := doJSON(t, "PATCH", "/items/i1",
		"{\"ingredientAmounts\":{\"café\":\"5 g\"}}") // "cafe" + U+0301 (NFD)
	assertStatus(t, bad, 400)
	assertCode(t, bad, "NON_NFC_STRING")

	inv := doJSON(t, "POST", "/invoices", `{"priceUsd":"0.10","taxUsd":"0.20"}`)
	assertStatus(t, inv, 201)
	assertJSONField(t, inv, "totalUsd", "0.30") // decimal-as-string — never float64!
}
```

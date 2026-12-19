# Examples 02: IDs, Standard Methods & FieldMasks (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Sequential IDs vs. Crockford Base32 + Mod-37 Checksum (Ch 6)

### BEFORE (Sequential Auto-Increment + Existence Leak)
```http
GET /invoices/1001 HTTP/1.1  -> 403 Forbidden   (Attacker learns invoice 1001 EXISTS!)
GET /invoices/1002 HTTP/1.1  -> 404 Not Found   (Attacker maps exact business volume!)
GET /invoices/100l HTTP/1.1  -> 404 Not Found   (Cannot tell typo `l` from deleted record!)
```

### AFTER (Unpredictable Base32 + Mod-37 Checksum + Existence Masking)
```http
# 1-char typo fails Mod-37 checksum BEFORE touching database -> 400 Bad Request!
GET /invoices/AHM6A83HENMPX HTTP/1.1
-> 400 Bad Request
{
  "type": "https://api.example.com/errors/invalid-id-checksum",
  "title": "Invalid resource identifier",
  "status": 400,
  "code": "INVALID_ID_CHECKSUM",
  "detail": "Identifier 'AHM6A83HENMPX' failed checksum validation; check for typos."
}

# Valid checksum, but nonexistent OR unauthorized -> uniform 404 (ZERO existence leak!)
GET /invoices/AHM6A83HENMP~ HTTP/1.1
-> 404 Not Found
```

---

## Contrast 2: Hidden Side Effects & `PUT` Clobbering vs. Pure CRUD + `PATCH` `FieldMask` (Ch 7 & Ch 8)

### BEFORE (Standard `Create` Sends Email + `PUT` Erases New Fields)
```http
# 1. CreateEmail secretly opens SMTP connection -> 8s timeout + partial DB commit!
POST /users/u1/emails { "subject": "Hi", "body": "..." }

# 2. Old client (unaware of new `description` field) runs PUT -> WIPES description!
PUT /chatRooms/r1 { "id": "chatRooms/r1", "title": "Renamed" }
-> { "id": "chatRooms/r1", "title": "Renamed", "description": null }  # DATA LOSS!
```

### AFTER (Pure `Create` + Custom `:send` + Dynamic Map Key Removal via `FieldMask`)
```http
# 1. Pure Create persists draft immediately (read-your-writes, zero side effects)
POST /users/u1/emails { "subject": "Hi", "body": "..." }
-> 201 Created { "id": "users/u1/emails/e1", "state": "draft", ... }

# 2. Explicit custom method owns SMTP side effect
POST /users/u1/emails/e1:send
-> 200 OK { "id": "users/u1/emails/e1", "state": "sent", ... }

# 3. Partial PATCH updates ONLY title (leaves description untouched!)
PATCH /chatRooms/r1 HTTP/1.1
Content-Type: application/json

{ "title": "Renamed" }

# 4. Set dynamic map key to explicit null (key STAYS present with value null)
PATCH /chatRooms/r1 HTTP/1.1
Content-Type: application/json

{ "settings": { "betaFlag": null } }

# 5. REMOVE dynamic map key completely (Explicit FieldMask + omitted key in body!)
PATCH /chatRooms/r1?fieldMask=settings.betaFlag HTTP/1.1
Content-Type: application/json

{}
```

**Automated Test Assertion:**
```ts
test("distinguishes null assignment from dynamic map key deletion", async () => {
  await api.patch("/chatRooms/r1", { settings: { betaFlag: "on", theme: "dark" } });

  const nulled = await api.patch("/chatRooms/r1", { settings: { betaFlag: null } });
  expect("betaFlag" in nulled.body.settings).toBe(true);
  expect(nulled.body.settings.betaFlag).toBeNull();
  expect(nulled.body.settings.theme).toBe("dark");

  const removed = await api.patch("/chatRooms/r1?fieldMask=settings.betaFlag", {});
  expect("betaFlag" in removed.body.settings).toBe(false);
  expect(removed.body.settings.theme).toBe("dark");
});
```

**Same contract — Python (pytest + httpx):**
```python
def test_null_assignment_vs_map_key_deletion(client):
    client.patch("/chatRooms/r1", json={"settings": {"betaFlag": "on", "theme": "dark"}})

    nulled = client.patch("/chatRooms/r1", json={"settings": {"betaFlag": None}})
    assert nulled.json()["settings"]["betaFlag"] is None      # explicit null survives
    assert nulled.json()["settings"]["theme"] == "dark"

    removed = client.patch("/chatRooms/r1?fieldMask=settings.betaFlag", json={})
    assert "betaFlag" not in removed.json()["settings"]        # mask deletes the key
    assert removed.json()["settings"]["theme"] == "dark"
```

**Same contract — Go:**
```go
func TestNullAssignmentVsMapKeyDeletion(t *testing.T) {
	doJSON(t, "PATCH", "/chatRooms/r1", `{"settings":{"betaFlag":"on","theme":"dark"}}`)

	nulled := doJSON(t, "PATCH", "/chatRooms/r1", `{"settings":{"betaFlag":null}}`)
	settings := decodeJSONField(t, nulled, "settings").(map[string]any)
	if v, ok := settings["betaFlag"]; !ok || v != nil {
		t.Fatalf("betaFlag must be present as JSON null, got %v (ok=%v)", v, ok)
	}

	removed := doJSON(t, "PATCH", "/chatRooms/r1?fieldMask=settings.betaFlag", `{}`)
	if _, ok := decodeJSONField(t, removed, "settings").(map[string]any)["betaFlag"]; ok {
		t.Fatal("fieldMask must delete the dynamic map key")
	}
}
```

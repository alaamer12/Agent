# Examples 05: Soft Delete, Deduplication, Validation & Revisions (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Overloaded `state="deleted"` vs. Orthogonal Output-Only `deleted` + `expireTime` (Ch 25)

### BEFORE (Lost Pre-Deletion State + Unsafe Query Flag)
```http
PATCH /chatRooms/r1 { "state": "deleted" }       # Anyone can fake delete via PATCH!
POST  /chatRooms/r1:undelete                      # Was it "active" or "suspended" before?!
DELETE /chatRooms/r1?expunge=true                 # Query param flips soft delete into wipe!
```

### AFTER (Output-Only `deleted`, `412` Preconditions, Dedicated `:expunge`)
```http
DELETE /chatRooms/r1
-> 200 OK { "id": "chatRooms/r1", "state": "suspended", "deleted": true, "expireTime": "2027-01-18T21:00:00Z" }

DELETE /chatRooms/r1                             # Repeat soft-delete -> 412!
-> 412 Precondition Failed { "code": "ALREADY_DELETED" }

GET /chatRooms/r1                                # Direct Get STILL returns resource!
-> 200 OK { "id": "chatRooms/r1", "state": "suspended", "deleted": true, ... }

GET /chatRooms?includeDeleted=true&filter=deleted%3Dtrue   # List ONLY soft-deleted!

POST /chatRooms/r1:undelete                      # Restores exact prior state + clears expireTime!
-> 200 OK { "id": "chatRooms/r1", "state": "suspended", "deleted": false, "expireTime": null }

POST /chatRooms/r1:expunge                       # Works directly on active OR soft-deleted!
-> 204 No Content
```

---

## Contrast 2: Unprotected Retry vs. `requestId` / `Idempotency-Key` + SHA-256 Fingerprint (Ch 26)

### BEFORE (Double Charge on Dropped Response + Key Collision Leak)
```http
# Attempt 1 succeeds on server, response drops in transit:
POST /payments { "amountUsd": "50.00", "to": "acct_2" } -> (TCP reset)
# Attempt 2 charges customer $50 a SECOND time ($100 total)!
POST /payments { "amountUsd": "50.00", "to": "acct_2" } -> 201 Created { "id": "payments/p2" }
```

### AFTER (Atomic Dedup + SHA-256 Mismatch `409` + Deliberately Stale Replay)
```http
# Attempt 1 (commits + caches { response, sha256 }):
POST /payments
Idempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d
{ "amountUsd": "50.00", "recipientId": "accounts/a2" }
-> (network drop)

# Attempt 2 (exact retry -> returns ORIGINAL cached response; zero duplicate charge!):
POST /payments
Idempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d
{ "amountUsd": "50.00", "recipientId": "accounts/a2" }
-> 201 Created { "id": "payments/p1", "amountUsd": "50.00", ... }

# Accidental key reuse with DIFFERENT payload -> 409 Conflict!
POST /payments
Idempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d
{ "amountUsd": "99.00", "recipientId": "accounts/a2" }
-> 409 Conflict { "code": "IDEMPOTENCY_KEY_MISMATCH" }
```

---

## Contrast 3: Overloaded Revision Delete vs. Append-Only Restore & Safe `:deleteRevision` (Ch 28)

### BEFORE (Sequential Revisions + Lethal Standard `DELETE` Overload)
```http
# Buggy client passes empty revision var -> deletes ENTIRE document & all history!
DELETE /docs/d1${rev ? "@" + rev : ""}   # rev="" -> DELETE /docs/d1 -> WIPED EVERYTHING!
```

### AFTER (60-Bit Random `revisionId`, `id@rev` Echo, Append-Only Restore, Guarded `:deleteRevision`)
```http
GET /docs/d1
-> 200 OK { "id": "docs/d1", "revisionId": "7K9M2P4Q8R1S~", "content": "v2" }

GET /docs/d1@3A4B5C6D7E8F*
-> 200 OK { "id": "docs/d1@3A4B5C6D7E8F*", "revisionId": "3A4B5C6D7E8F*", "content": "v1" }

# Restore creates BRAND-NEW latest revision (never rewrites old timestamp!)
POST /docs/d1:restoreRevision { "revisionId": "3A4B5C6D7E8F*" }
-> 200 OK { "id": "docs/d1", "revisionId": "9X8W7V6T5R4Q$", "content": "v1" }

# Deleting CURRENT revision -> 412; deleting old revision -> hard delete 204!
DELETE /docs/d1@9X8W7V6T5R4Q$:deleteRevision -> 412 Precondition Failed
DELETE /docs/d1@7K9M2P4Q8R1S~:deleteRevision -> 204 No Content
```

**Automated Test Assertion:**
```ts
test("validateOnly does not poison Idempotency-Key and deleteRevision blocks current rev", async () => {
  const key = crypto.randomUUID();
  const dry = await api.post("/docs", { content: "hi", validateOnly: true }, { headers: { "Idempotency-Key": key } });
  expect(dry.status).toBe(200);

  const live = await api.post("/docs", { content: "hi" }, { headers: { "Idempotency-Key": key } });
  expect(live.status).toBe(201); // Must NOT return fake dry-run response!
  expect(live.body.revisionId).toBeTruthy();

  const delCur = await api.delete(`/${live.body.id}@${live.body.revisionId}:deleteRevision`);
  expect(delCur.status).toBe(412);
});
```

**Same contract — Python:**
```python
def test_validate_only_keeps_idempotency_key_clean_and_delete_revision_blocks_current(client):
    key = str(uuid.uuid4())
    dry = client.post("/docs", json={"content": "hi", "validateOnly": True},
                      headers={"Idempotency-Key": key})
    assert dry.status_code == 200

    live = client.post("/docs", json={"content": "hi"},
                       headers={"Idempotency-Key": key})  # must NOT replay the dry-run!
    assert live.status_code == 201
    assert live.json()["revisionId"]

    del_cur = client.delete(f"/{live.json()['id']}@{live.json()['revisionId']}:deleteRevision")
    assert del_cur.status_code == 412
```

**Same contract — Go:**
```go
func TestValidateOnlyKeepsKeyCleanAndDeleteRevisionBlocksCurrent(t *testing.T) {
	key := uuid.NewString()
	dry := doJSON(t, "POST", "/docs", `{"content":"hi","validateOnly":true}`, key)
	assertStatus(t, dry, 200)

	live := doJSON(t, "POST", "/docs", `{"content":"hi"}`, key) // must NOT replay the dry-run!
	assertStatus(t, live, 201)
	body := decodeBody(t, live)
	if body["revisionId"] == nil {
		t.Fatal("expected revisionId on created resource")
	}

	del := do(t, "DELETE",
		fmt.Sprintf("/%s@%v:deleteRevision", body["id"], body["revisionId"]), "")
	assertStatus(t, del, 412)
}
```

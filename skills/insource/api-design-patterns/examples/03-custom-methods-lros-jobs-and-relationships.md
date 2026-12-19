# Examples 03: Custom Methods, LROs, Jobs & Relationships (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Hanging Sync Endpoint + `?wait=true` vs. Top-Level LRO + `:wait` (Ch 10)

### BEFORE (60s Timeout + Broken Error Signaling + Polluted SLO)
```http
POST /chatRooms/r1/messages:analyze  # Blocks 90s -> 504 Gateway Timeout!
GET /chatRooms/r1/operations/op1?wait=true  # Mixes 20ms & 30s SLOs on 1 route!
# When background job crashes:
GET /chatRooms/r1/operations/op1 -> 500 Internal Server Error  # Did GetOperation crash or job fail?!
```

### AFTER (Top-Level `/operations/*`, Separate `:wait`, `OperationError` Inside `200 OK`)
```http
POST /chatRooms/r1/messages:analyze
-> 202 Accepted
Location: /operations/op9k2m
{
  "id": "operations/op9k2m",
  "done": false,
  "metadata": { "chatRoom": "chatRooms/r1", "paused": false, "messagesProcessed": 0, "messagesCounted": 50000 }
}

# Dedicated blocking wait route (clean separate SLO!)
GET /operations/op9k2m:wait
-> 200 OK
{
  "id": "operations/op9k2m",
  "done": true,
  "expireTime": "2027-01-18T21:00:00Z",
  "result": {
    "code": "SOURCE_CORRUPTED",
    "message": "Message stream contained invalid UTF-8 at offset 4120.",
    "details": { "offset": 4120 }
  }
}
```

---

## Contrast 2: Parameter-Passing Cron vs. Rerunnable `Job` + `Execution` Snapshot (Ch 11)

### BEFORE (Ops Can Rewrite Encryption Keys; LRO Expires After 30 Days)
```http
POST /chatRooms/r1:backup { "destination": "s3://hacker-bucket", "encryptionKey": "none" }
```

### AFTER (Split IAM: Admin Configures Job, Ops Calls Parameterless `:run`, Durable `Execution`)
```http
# 1. Admin role creates Job once (synchronous!)
POST /analyzeChatRoomJobs { "chatRoom": "chatRooms/r1", "destination": "s3://corp-vault" }
-> 201 Created { "id": "analyzeChatRoomJobs/j1", ... }

# 2. Ops / Scheduler role triggers run with ZERO parameters
POST /analyzeChatRoomJobs/j1:run {}
-> 202 Accepted { "id": "operations/op44", "done": false }

# 3. Durable read-only Execution persists forever with embedded Job config snapshot
GET /analyzeChatRoomJobs/j1/executions/ex7
-> 200 OK { "id": "analyzeChatRoomJobs/j1/executions/ex7", "job": { "id": "analyzeChatRoomJobs/j1", ... }, "sentiment": 0.82 }
```

---

## Contrast 3: Singleton Sub-Resource & Polymorphic Resource vs. Polymorphic Method (Ch 12 & Ch 16)

### BEFORE (Volatile GPS Inline + Polymorphic Method Anti-Pattern)
```http
# GPS updates every second overwrite concurrent licensePlate edits!
PATCH /drivers/d1 { "lat": 30.0444, "long": 31.2357 }

# BANNED polymorphic method handcuffs all resource lifecycles forever!
DELETE /chatRooms/r1  -> routed to generic DeleteResource(id: "*/*")
DELETE /users/u1      -> routed to same generic DeleteResource(id: "*/*")
```

### AFTER (Isolated Singleton + Per-Resource Methods on Polymorphic Resource)
```http
# Isolated high-volatility Singleton (POST/DELETE return 405 Method Not Allowed!)
PATCH /drivers/d1/location { "lat": 30.0444, "long": 31.2357 }
POST  /drivers/d1/location:reset -> { "id": "drivers/d1/location", "lat": null, "long": null }

# Polymorphic Message resource with immutable `type` + dedicated per-resource Delete
POST   /chatRooms/r1/messages { "type": "image", "content": { "uri": "https://...", "contentType": "image/webp" } }
DELETE /chatRooms/r1/messages/m1   # Evolves independently from DeleteUser!
DELETE /users/u1                   # Can enforce GDPR hard delete while Messages soft-delete!
```

**Automated Test Assertion:**
```ts
test("singleton rejects Create/Delete with 405 and polymorphic rejects type morphing", async () => {
  expect((await api.delete("/drivers/d1/location")).status).toBe(405);
  expect((await api.post("/drivers/d1/location", {})).status).toBe(405);

  const morph = await api.patch("/chatRooms/r1/messages/m1", { type: "text" });
  expect(morph.status).toBe(400);
  expect(morph.body.code).toBe("IMMUTABLE_FIELD");
});
```

**Same contract — Python:**
```python
def test_singleton_rejects_writes_and_polymorphic_rejects_morph(client):
    assert client.delete("/drivers/d1/location").status_code == 405
    assert client.post("/drivers/d1/location", json={}).status_code == 405

    morph = client.patch("/chatRooms/r1/messages/m1", json={"type": "text"})
    assert morph.status_code == 400
    assert morph.json()["code"] == "IMMUTABLE_FIELD"
```

**Same contract — Go:**
```go
func TestSingletonRejectsWritesAndPolymorphicRejectsMorph(t *testing.T) {
	assertStatus(t, do("DELETE", "/drivers/d1/location", ""), 405)
	assertStatus(t, doJSON(t, "POST", "/drivers/d1/location", `{}`), 405)

	morph := doJSON(t, "PATCH", "/chatRooms/r1/messages/m1", `{"type":"text"}`)
	assertStatus(t, morph, 400)
	assertCode(t, morph, "IMMUTABLE_FIELD")
}
```
